"""Reading and publishing NQE queries in the query library.

These endpoints are unpublished: absent from Forward's public API description,
so the SDK describes their shapes by hand. They are stable and safe to depend
on, and two Forward integrations already do. Shipping queries alongside the code
that consumes them has no published alternative.

Publishing is a staged workflow, mirroring version control: changes are staged
as drafts against the current user, optionally validated with a dry run, then
committed together.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from forward_sdk._async.services._base import AsyncService
from forward_sdk._generated.models import AnalysisNqeQuerySource
from forward_sdk._ops import nqe_repo as ops
from forward_sdk._ops import rest
from forward_sdk.errors import (
    ForwardConfigurationError,
    ForwardConflictError,
    ForwardNotFoundError,
    ForwardResponseError,
)
from forward_sdk.nqe.bundle import (
    FWD_IMPORT_PREFIX,
    NqeBundle,
    NqeBundleError,
    bundle_sources,
    import_paths,
    module_path,
)
from forward_sdk.nqe.export import MAX_EXPORT_BYTES, decode_export_zip
from forward_sdk.nqe.query_ref import sanitize_commit_id
from forward_sdk.nqe.repository import (
    INVALID_CHANGE_PATH,
    NO_CHANGES_PREFIX,
    CommitReport,
    Diagnostic,
    DraftChange,
    RepositoryQuery,
    diagnostics_of,
    message_of,
    optional_str,
    paths_without_changes,
    queries_from_payload,
)

__all__ = ["AsyncNqeRepository"]


class AsyncNqeRepository(AsyncService):
    """The NQE query library.

    Every method here uses unpublished endpoints; see the module docstring.
    """

    def __init__(self, transport: Any) -> None:
        super().__init__(transport)
        # One entry per repository: when it was fetched, and the index.
        self._index_cache: dict[str, tuple[float, dict[str, RepositoryQuery]]] = {}

    async def queries(
        self,
        *,
        repository: str = "org",
        commit_id: str = "head",
        path: str | None = None,
        with_source: bool = False,
    ) -> list[RepositoryQuery]:
        """List queries in a repository.

        Forward honours ``path`` and ``with_source`` only against a specific
        commit. Asked at ``head`` it ignores both and returns the whole library
        without source, so a caller filtering by path would think the filter had
        applied, and one auditing published source against what it ships would
        find every query source-unavailable and conclude nothing was wrong. So
        ``head`` is resolved to its commit first whenever either is requested.

        Source is per query: Forward rejects ``with_source`` without a ``path``,
        because it will not stream the whole library's text at once. That is
        raised here as a configuration error rather than sent, since the server's
        own message names the parameter combination and not the reason.

        Raises:
            ForwardConfigurationError: If ``with_source`` is set without a
                ``path``. Use :meth:`source` for one query's text. Also if
                ``commit_id`` names a commit and no ``path`` is given.
        """
        if with_source and path is None:
            raise ForwardConfigurationError(
                "with_source needs a path: Forward returns committed source one "
                "query at a time. Use source(path) for a single query's text, or "
                "list without source to enumerate the library."
            )
        # sanitize_commit_id maps "head" and the empty string to None, and
        # rejects an abbreviated hash rather than resolving past it.
        if (path is not None or with_source) and sanitize_commit_id(commit_id) is None:
            resolved = await self.head_commit_id()
            if resolved is None:
                raise ForwardNotFoundError(
                    f"the {repository} repository has no commit to read from",
                    status=404,
                )
            commit_id = resolved
        if path is None and sanitize_commit_id(commit_id) is not None:
            raise ForwardConfigurationError(
                "listing a commit other than head needs a path: Forward lists a whole "
                "repository only at its current commit"
            )
        payload = await self._send_json(
            ops.list_queries(
                repository=repository,
                commit_id=commit_id,
                path=path,
                with_source=with_source,
            )
        )
        found = queries_from_payload(payload, repository)
        if path is None:
            return found
        # A path-filtered lookup answers with the query on its own, and that
        # response type has no path field at all, so every entry came back
        # with its path empty. The caller named the path; put it back.
        return [entry if entry.path else replace(entry, path=path) for entry in found]

    async def index(
        self, *, repository: str = "org", refresh: bool = False
    ) -> dict[str, RepositoryQuery]:
        """Map every query path to its entry.

        Cached for the client's lifetime, because resolving a batch of query
        paths otherwise re-fetches the whole library for each one. Any write
        through this object clears the cache.
        """
        # Read once and return what was read: a write on another thread may clear
        # the cache at any point after this.
        cached = self._index_cache.get(repository)
        if cached is None or refresh or self._index_is_stale(cached[0]):
            entries = await self.queries(repository=repository)
            index = {e.path: e for e in entries if e.path}
            self._index_cache[repository] = (time.monotonic(), index)
            self._transport.counters.increment("cache_misses")
            return index
        self._transport.counters.increment("cache_hits")
        return cached[1]

    def _index_is_stale(self, fetched: float) -> bool:
        """Whether the cached index must be fetched again.

        The library changes when someone else publishes, so a long-lived client
        would otherwise resolve query paths against an index from hours ago.
        The client's ``cache_ttl`` bounds that; zero disables caching.
        """
        ttl: float = self._config.cache_ttl
        return ttl <= 0 or (time.monotonic() - fetched) >= ttl

    async def find(self, path: str, *, repository: str = "org") -> RepositoryQuery:
        """Look up one query by its library path.

        Raises:
            ForwardNotFoundError: If no query exists at that path.
        """
        index = await self.index(repository=repository)
        entry = index.get(path if path.startswith("/") else "/" + path)
        if entry is None:
            raise ForwardNotFoundError(
                f"no query at {path!r} in the {repository} repository",
                status=404,
            )
        return entry

    async def source(self, path: str, *, repository: str = "org") -> str:
        """The committed source of one query.

        Forward honours ``path`` and ``with=sourceCode`` only against a specific
        commit. Asking at ``head`` silently ignores both: it returns the whole
        library, without source, and a caller filtering by path would think the
        filter had applied. So this resolves the query's commit first and then
        fetches that version.

        A failure to ask is never reported as an absent query. A timeout or a
        server error propagates as itself, because it is not evidence about what
        is published: a consumer auditing a library against what it ships would
        otherwise read one gateway timeout as every query having disappeared.

        Raises:
            ForwardNotFoundError: If no query exists at that path, or the
                committed version carries no source.
            ForwardAPIError: If the lookup itself failed. Distinct from the
                above on purpose; see above.
        """
        normalized = path if path.startswith("/") else "/" + path
        entry = await self.find(normalized, repository=repository)
        if not entry.commit_id:
            raise ForwardNotFoundError(
                f"query {normalized!r} has no committed version to read source from",
                status=404,
            )

        found = await self.queries(
            repository=repository,
            commit_id=entry.commit_id,
            path=normalized,
            with_source=True,
        )
        for candidate in found:
            if candidate.source is not None:
                return candidate.source
        raise ForwardNotFoundError(
            f"query {normalized!r} exists at commit {entry.commit_id} but Forward "
            "returned no source for it",
            status=404,
        )

    async def bundle(
        self,
        entry: str,
        *,
        commit_id: str,
        overrides: Mapping[str, str] | None = None,
        repository: str = "org",
    ) -> NqeBundle:
        """One self-contained query: ``entry`` and its imports, some replaced.

        Every module is read at ``commit_id`` unless ``overrides`` supplies its
        source, so an edit to a deeply imported helper can be run -- and
        compared with the commit it came from -- before anything is committed.
        Pass the result's ``source`` to ``QueryRef.inline``. Forward resolves an
        inline query's imports against the library's head, or not at all, so a
        bundle imports nothing. See :mod:`forward_sdk.nqe.bundle`.

        ``"head"`` is accepted and resolved once, and the resolved commit is
        recorded on the bundle, so two bundles built minutes apart cannot
        silently read different versions of the same module.

        Args:
            entry: Library path of the query to run.
            commit_id: The library commit to read every other module at.
            overrides: Replacement source keyed by library path. A path that
                is not already imported may be added this way only if a
                replaced module imports it.

        Raises:
            NqeBundleError: If the modules cannot be merged safely, an override
                names a module the query never imports, or a module imports
                Forward's own library, whose commit this does not pin.
            ForwardNotFoundError: If a module is missing at that commit.
        """
        pinned = sanitize_commit_id(commit_id)
        if pinned is None:
            pinned = await self.head_commit_id()
            if pinned is None:
                raise ForwardNotFoundError(
                    f"the {repository} repository has no commit to read from", status=404
                )
        replaced = {module_path(path): text for path, text in (overrides or {}).items()}
        sources = dict(replaced)
        pending = [module_path(entry)]
        visited: set[str] = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            if path not in sources:
                if path.startswith(FWD_IMPORT_PREFIX):
                    raise NqeBundleError(
                        f"{path} is in Forward's library; bundling it needs that library's "
                        "commit as well, which is not supported yet"
                    )
                sources[path] = await self._source_at(path, pinned, repository)
            # An override's own imports still have to be read from the library.
            pending.extend(p for p in import_paths(sources[path]) if p not in visited)
        bundle = bundle_sources(entry, sources)
        unused = sorted(set(replaced) - set(bundle.modules))
        if unused:
            raise NqeBundleError(
                f"overrides for modules the query never imports: {', '.join(unused)}"
            )
        return replace(
            bundle,
            overridden=tuple(p for p in bundle.modules if p in replaced),
            commit_id=pinned,
        )

    async def _source_at(self, path: str, commit_id: str, repository: str) -> str:
        found = await self.queries(
            repository=repository, commit_id=commit_id, path=path, with_source=True
        )
        # Forward answers a path-filtered lookup with the path left empty, so an
        # entry is rejected only when it names a different query outright.
        for candidate in found:
            if candidate.path in (None, "", path) and candidate.source is not None:
                return candidate.source
        raise ForwardNotFoundError(
            f"query {path!r} has no source at commit {commit_id} in the {repository} repository",
            status=404,
        )

    async def source_by_id(self, query_id: str, commit_id: str) -> AnalysisNqeQuerySource:
        """A query's source at one commit, by its id. Both are required."""
        payload = await self._send_json(
            rest.BUILDERS["getNqeQuerySourceCode"](
                query_id=query_id, commit_id=sanitize_commit_id(commit_id)
            )
        )
        return AnalysisNqeQuerySource.model_validate(payload or {})

    async def head_commit_id(self) -> str | None:
        """The organization repository's current commit."""
        payload = await self._send_json(ops.head_commit())
        if isinstance(payload, str):
            return payload
        data = payload or {}
        return optional_str(data.get("id") or data.get("commitId"))

    async def history(self, query_id: str) -> list[dict[str, Any]]:
        """List the commits that touched a query."""
        payload = await self._send_json(ops.query_history(query_id=query_id))
        if isinstance(payload, list):
            return list(payload)
        return list((payload or {}).get("commits") or [])

    async def export_org_sources(self, paths: Sequence[str]) -> dict[str, str]:
        """The source of org library queries under ``paths``, by query path, in one request.

        A path ending in ``/`` is a directory (everything under it, so ``["/"]``
        is the whole library); any other is one query. It is the CALLING USER'S
        view of the library, the committed head with that user's drafts
        applied, not a fixed commit, and it also includes the non-Forward
        queries the requested ones import. A path that matches nothing is
        simply absent. Read from Forward's source; not run live.
        """
        return await self._export(ops.export_org, paths)

    async def export_forward_sources(self, paths: Sequence[str]) -> dict[str, str]:
        """:meth:`export_org_sources` for the Forward Library at its head.

        Queries the organization's license tier does not permit are left out.
        """
        return await self._export(ops.export_forward, paths)

    async def _export(self, build: Any, paths: Sequence[str]) -> dict[str, str]:
        if isinstance(paths, str):
            raise ForwardConfigurationError("paths takes a list of library paths")
        clean = [path.strip() for path in paths]
        bad = [path for path in clean if not path.startswith("/")]
        if bad:
            raise ForwardConfigurationError(
                f"NQE library path {bad[0]!r} must start with / (a directory ends with / too)"
            )
        if not clean:
            return {}
        too_big = ForwardResponseError(
            "the NQE export is larger than the SDK reads", model_name="ZIP"
        )
        chunks: list[bytes] = []
        size = 0
        async with self._transport.stream(build(paths=clean)) as response:
            declared = response.headers.get("content-length")
            if declared and declared.isdigit() and int(declared) > MAX_EXPORT_BYTES:
                raise too_big
            async for chunk in response.aiter_bytes():
                size += len(chunk)
                if size > MAX_EXPORT_BYTES:
                    raise too_big
                chunks.append(chunk)
        return decode_export_zip(b"".join(chunks))

    async def drafts(self) -> list[DraftChange]:
        """List the current user's staged, uncommitted changes."""
        payload = await self._send_json(ops.list_drafts())
        rows = payload if isinstance(payload, list) else (payload or {}).get("changes") or []
        return [DraftChange.from_payload(row) for row in rows if isinstance(row, Mapping)]

    async def stage_add(self, path: str, source: str) -> None:
        """Stage a new query."""
        await self._send_json(ops.stage_change(action="addQuery", path=path, source=source))
        self._invalidate()

    async def stage_edit(
        self, path: str, source: str, *, query_id: str, commit_id: str | None = None
    ) -> None:
        """Stage a change to an existing query.

        The basis identifies the version being edited, so Forward can reject an
        edit built on a version that has since moved on.
        """
        basis = {"queryId": query_id}
        if commit_id:
            basis["commitId"] = commit_id
        await self._send_json(
            ops.stage_change(action="editQuery", path=path, source=source, basis=basis)
        )
        self._invalidate()

    async def stage_directory(self, path: str) -> None:
        """Create a directory in the library.

        Forward expects a trailing slash here and rejects the path without one,
        so it is added if missing.
        """
        normalized = path if path.startswith("/") else "/" + path
        await self._send_json(ops.stage_change(action="addDir", path=normalized.rstrip("/") + "/"))
        self._invalidate()

    async def discard(self, path: str) -> None:
        """Discard one staged change, whether a query or a directory.

        A trailing slash is removed. Forward is asymmetric here: creating a
        directory requires the slash and discarding it requires its absence, and
        passing the path back exactly as the draft listing reports it fails with
        an unhelpful message about access settings. Left alone, that asymmetry
        strands every directory a failed publish created.
        """
        normalized = path if path.startswith("/") else "/" + path
        await self._send_json(ops.discard_change(path=normalized.rstrip("/") or "/"))
        self._invalidate()

    async def dry_run(
        self, paths: Sequence[str], *, snapshot_id: str | None = None
    ) -> dict[str, Any]:
        """Validate staged changes without committing them.

        Returns Forward's report, including any errors the changes would
        introduce and which existing queries depend on them.

        Paths with nothing staged are dropped and the dry run retried, exactly
        as :meth:`commit` does, because a dry run is the same request with a
        flag and Forward refuses it for the same reason. Without this, the
        documented recommendation to dry-run before publishing and the no-op
        case of publishing an unchanged corpus could not be used together:
        the dry run raised where the commit would have reported. When every
        path is unchanged there is nothing to validate, and an empty report is
        returned rather than an error.
        """
        requested = list(paths)
        try:
            payload = await self._send_json(
                ops.commit(paths=requested, title="", dry_run=True, snapshot_id=snapshot_id)
            )
        except ForwardConflictError as exc:
            unchanged = self._unchanged_paths(exc, requested)
            if unchanged is None:
                raise
            remaining = [p for p in requested if p not in unchanged]
            if not remaining:
                return {}
            try:
                payload = await self._send_json(
                    ops.commit(paths=remaining, title="", dry_run=True, snapshot_id=snapshot_id)
                )
            except ForwardConflictError as retry_exc:
                if self._unchanged_paths(retry_exc, remaining) is None:
                    raise
                return {}
        return dict(payload or {})

    async def commit(self, paths: Sequence[str], *, title: str, body: str = "") -> CommitReport:
        """Commit staged changes.

        Paths with nothing staged are dropped and the commit retried, because
        publishing a set of files where some are unchanged is the normal case,
        not an error.
        """
        requested = list(paths)
        try:
            await self._send_json(ops.commit(paths=requested, title=title, body=body))
        except ForwardConflictError as exc:
            unchanged = self._unchanged_paths(exc, requested)
            if unchanged is None:
                raise
            remaining = [p for p in requested if p not in unchanged]
            if not remaining:
                return CommitReport(skipped_paths=tuple(sorted(unchanged)))
            try:
                await self._send_json(ops.commit(paths=remaining, title=title, body=body))
            except ForwardConflictError as retry_exc:
                # Forward refused the stripped set for the same reason, so
                # nothing was staged after all and this is still a no-op. Only
                # a mis-parsed message gets here, and raising would report a
                # corpus with nothing to publish as a failure.
                if self._unchanged_paths(retry_exc, remaining) is None:
                    raise
                return CommitReport(skipped_paths=tuple(sorted(set(requested))))
            self._invalidate()
            return CommitReport(
                committed_paths=tuple(remaining),
                skipped_paths=tuple(sorted(unchanged)),
                commit_id=await self.head_commit_id(),
            )

        self._invalidate()
        return CommitReport(committed_paths=tuple(requested), commit_id=await self.head_commit_id())

    @staticmethod
    def _unchanged_paths(error: ForwardConflictError, requested: Sequence[str]) -> set[str] | None:
        """The paths Forward says have no staged change, if that is why it refused.

        The message comes from the parsed error body, or from the raw body
        re-read as JSON. Never from the exception's display string: that embeds
        the raw body inside formatting, so splitting it yields fragments like
        ``/a/b"}`` which match nothing, and the retry then strips only some of
        the named paths and fails again on a second 409 that looks like a
        different problem. This endpoint is unpublished, so its error envelope
        is the least guaranteed of any, and it is exactly where a parsed body
        cannot be relied on.

        Returns ``None`` when the paths cannot be identified, so the caller
        re-raises rather than retrying a partial strip.
        """
        message = message_of(error)
        if message is None:
            return None
        if error.reason != INVALID_CHANGE_PATH and NO_CHANGES_PREFIX not in message:
            return None
        named = paths_without_changes(message)
        if not named:
            return None
        matched = {path for path in requested if path in named}
        return matched or None

    async def publish(
        self,
        files: Mapping[str, str],
        *,
        title: str,
        body: str = "",
        repository: str = "org",
        dry_run_snapshot_id: str | None = None,
        discard_on_failure: bool = True,
        overwrite_drafts: bool = False,
        ensure_directories: bool = True,
    ) -> CommitReport:
        """Publish a set of queries to the library in one commit.

        Each path is staged as an addition or an edit depending on whether it
        already exists, optionally validated, then committed together.

        Args:
            files: Library path to query source. Paths gain a leading slash.
            dry_run_snapshot_id: Validate against this snapshot before
                committing. Recommended: it catches a query that no longer
                compiles before it reaches anyone else.
            discard_on_failure: Remove staged drafts if publishing fails, so a
                failed run does not leave half-staged changes behind.
            overwrite_drafts: Publish even when one of these paths already has
                an uncommitted draft. Off by default: a commit names paths, not
                changes, so someone's half-finished edit sitting on a path you
                are publishing would be committed along with yours, and neither
                of you would be told.
            ensure_directories: Create any enclosing directories that do not
                exist yet. Forward refuses to stage a query whose directory is
                missing, so a first publish into a new directory fails without
                this.

        Raises:
            ForwardConflictError: If a path already has a draft and
                ``overwrite_drafts`` is not set.
        """
        index = await self.index(repository=repository, refresh=True)
        normalized = {
            (path if path.startswith("/") else "/" + path): source for path, source in files.items()
        }

        if not overwrite_drafts:
            await self._refuse_existing_drafts(normalized)

        created = await self._ensure_directories(normalized, index) if ensure_directories else []

        staged: list[str] = []
        try:
            for path, source in normalized.items():
                existing = index.get(path)
                if existing is None:
                    await self.stage_add(path, source)
                else:
                    await self.stage_edit(
                        path,
                        source,
                        query_id=existing.query_id,
                        commit_id=existing.commit_id,
                    )
                staged.append(path)

            warnings: tuple[Diagnostic, ...] = ()
            if dry_run_snapshot_id is not None:
                report = await self.dry_run(staged, snapshot_id=dry_run_snapshot_id)
                found = diagnostics_of(report)
                errors = [d for d in found if d.is_error]
                warnings = tuple(d for d in found if not d.is_error)
                if errors:
                    # Forward's diagnostics are good and are what the caller
                    # needs to see, so they go in the message, not just on an
                    # attribute nobody reads from a log line.
                    detail = "; ".join(f"{d.path}: {d.message}" for d in errors[:5])
                    more = f", and {len(errors) - 5} more" if len(errors) > 5 else ""
                    raise ForwardConflictError(
                        f"publishing would introduce {len(errors)} error(s) in "
                        f"{len({d.path for d in errors})} quer(y/ies); nothing was "
                        f"committed. {detail}{more}",
                        status=409,
                    )

            result = await self.commit(staged, title=title, body=body)
            return replace(result, warnings=warnings) if warnings else result
        except Exception:
            if discard_on_failure:
                await self._discard_quietly([*staged, *created])
            raise

    async def _ensure_directories(
        self, paths: Mapping[str, str], index: Mapping[str, RepositoryQuery]
    ) -> list[str]:
        """Create the enclosing directories these paths need.

        Forward refuses to stage a query whose directory does not exist, with
        ENCLOSING_DIR_DOES_NOT_EXIST, so a first publish into a new directory
        fails unless the directory is made first. Which directories exist is
        inferred from where the library's queries already live.
        """
        existing: set[str] = set()
        for query_path in index:
            parts = query_path.strip("/").split("/")[:-1]
            for depth in range(1, len(parts) + 1):
                existing.add("/" + "/".join(parts[:depth]))

        needed: set[str] = set()
        for query_path in paths:
            parts = query_path.strip("/").split("/")[:-1]
            for depth in range(1, len(parts) + 1):
                needed.add("/" + "/".join(parts[:depth]))

        # Parents before children, so each is created inside one that exists.
        missing = sorted(needed - existing, key=lambda p: p.count("/"))
        for directory in missing:
            await self.stage_directory(directory)
        return missing

    async def _refuse_existing_drafts(self, paths: Mapping[str, str]) -> None:
        """Stop if any path already carries an uncommitted change.

        Committing publishes whatever is staged on the named paths, so an
        unrelated draft would be published as part of this commit with no
        signal to either party.
        """
        # An edit or deletion has no path of its own: DraftChange.touches checks
        # the path it leaves the query at and the committed path it started from.
        drafts = await self.drafts()
        clashes = sorted(path for path in paths if any(draft.touches(path) for draft in drafts))
        if clashes:
            raise ForwardConflictError(
                f"{len(clashes)} path(s) already have uncommitted changes: "
                f"{', '.join(clashes)}. Committing would publish those too. "
                "Discard them, or pass overwrite_drafts=True to publish anyway.",
                status=409,
            )

    async def _discard_quietly(self, paths: Sequence[str]) -> None:
        """Best-effort cleanup; never mask the failure that triggered it."""
        for path in paths:
            try:
                await self.discard(path)
            except Exception:
                # Cleanup is best effort; never mask the original failure.
                continue

    def _invalidate(self) -> None:
        self._index_cache.clear()
