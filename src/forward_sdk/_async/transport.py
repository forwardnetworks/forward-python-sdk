"""HTTP transport: the only place in the SDK that performs I/O.

This module is the source of truth for both clients. ``scripts/unasync.py``
mechanically derives the synchronous twin in ``forward_sdk._sync`` from it, so
retry behaviour, pacing and error mapping cannot diverge between them.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Any

import httpx

from forward_sdk._async.throttle import AsyncRateLimiter, Throttle
from forward_sdk._ops import FileUpload, RequestSpec
from forward_sdk._ports import (
    RETRYABLE_STATUS,
    ClientConfig,
    Counters,
    ForwardConfigurationError,
    ForwardTransportError,
    Hooks,
    backoff_delay,
    parse_error_body,
    parse_retry_after,
    raise_for_response,
    tls_verify,
)

logger = logging.getLogger("forward_sdk")

__all__ = ["AsyncTransport"]


class _GuardedBody(httpx.AsyncByteStream):
    """A streamed response body whose transport failures are Forward errors.

    Only reading the body goes through here, so an ``httpx`` error raised by the
    caller's own code inside a stream block is left as it is, and so is a failure
    to close the body.

    ``on_failure`` is told of the first failure only: a response is counted once,
    however often it is read.
    """

    def __init__(
        self,
        body: httpx.AsyncByteStream,
        spec: RequestSpec,
        attempts: int,
        on_failure: Callable[[httpx.TransportError], None],
    ) -> None:
        self._body = body
        self._spec = spec
        self._attempts = attempts
        self._on_failure = on_failure
        self._failed = False

    async def __aiter__(self) -> AsyncIterator[bytes]:
        try:
            async for chunk in self._body:
                yield chunk
        except httpx.TransportError as exc:
            if not self._failed:
                self._failed = True
                self._on_failure(exc)
            raise ForwardTransportError(
                f"{self._spec.method} {self._spec.path} failed while reading the response: {exc}",
                attempts=self._attempts,
            ) from exc

    async def aclose(self) -> None:
        await self._body.aclose()


def _with_empty_body(response: httpx.Response) -> httpx.Response:
    """``response`` as if it had arrived with no body.

    Used for an error response whose body does not match its
    ``Content-Encoding``: the status still says what happened, so it is handled
    as that status with nothing to read.
    """
    headers = httpx.Headers(response.headers)
    headers.pop("content-encoding", None)
    headers.pop("content-length", None)
    stand_in = httpx.Response(
        response.status_code,
        headers=headers,
        content=b"",
        request=response.request,
        extensions=response.extensions,
    )
    stand_in.elapsed = response.elapsed  # Set once ``response`` is closed.
    return stand_in


def _guard_decoding(response: httpx.Response) -> None:
    """Make a failure to decode ``response``'s body a Forward error.

    ``httpx`` decodes above the byte stream, and every decoding read of a
    response goes through its ``aiter_bytes``. Only this response is changed, so
    the same error from anything else inside a stream block passes through.

    The failure is remembered: a hook may have read the body first and had its
    error ignored, and the caller's read must then fail the same way, not with
    ``httpx``'s complaint that the stream is already consumed.
    """
    decoded = response.aiter_bytes
    failures: list[httpx.DecodingError] = []

    async def aiter_bytes(chunk_size: int | None = None) -> AsyncIterator[bytes]:
        if failures:
            raise_for_response(response, undecodable=failures[0])
        try:
            async for chunk in decoded(chunk_size):
                yield chunk
        except httpx.DecodingError as exc:
            failures.append(exc)
            raise_for_response(response, undecodable=exc)
            raise  # Only a success is guarded, and that always raises above.

    response.aiter_bytes = aiter_bytes  # type: ignore[method-assign]


class AsyncTransport:
    """Sends requests, with retries, pacing, and error mapping.

    One transport owns one ``httpx`` client for its lifetime, so connections are
    reused across calls. This matters: a sync run issues thousands of requests,
    and reconnecting for each one wastes a TLS handshake every time.
    """

    def __init__(
        self,
        config: ClientConfig,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        throttle: Throttle | None = None,
        hooks: Hooks | None = None,
        counters: Counters | None = None,
        open_upload: Callable[[FileUpload], Any] | None = None,
    ) -> None:
        self.config = config
        # Opens an upload's file when a request is sent; the client passes the
        # SDK's own opener (forward_sdk._files.open_upload).
        self._open_upload = open_upload
        self.counters = counters or Counters()
        self.hooks = hooks
        self._throttle = throttle or self._default_throttle(config)
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            auth=config.auth,
            verify=tls_verify(config.verify),
            timeout=config.timeout,
            transport=transport,
            trust_env=config.trust_env,
            proxy=config.proxy,
            follow_redirects=False,
            headers={"User-Agent": config.full_user_agent()},
        )

    @staticmethod
    def _default_throttle(config: ClientConfig) -> Throttle | None:
        if config.rate_limit_rpm:
            return AsyncRateLimiter(config.rate_limit_rpm)
        return None

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncTransport:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    def _open_files(self, spec: RequestSpec, opened: list[Any]) -> Sequence[tuple[str, Any]] | None:
        """Open the upload files named in ``spec``, appending each handle to ``opened``.

        The caller closes them. They are opened once per call and reused across
        retries: httpx rewinds a file part before it sends, and a request is only
        retried before its body has gone out.
        """
        if not spec.files:
            return spec.files
        parts: list[tuple[str, Any]] = []
        for field_name, value in spec.files:
            if isinstance(value, FileUpload):
                if self._open_upload is None:
                    raise ForwardConfigurationError(
                        "this transport was built without an upload opener; "
                        "build it through the client to send files"
                    )
                handle = self._open_upload(value)
                opened.append(handle)
                parts.append((field_name, (value.filename, handle, value.content_type)))
            else:
                parts.append((field_name, value))
        return parts

    def _build(
        self, spec: RequestSpec, files: Sequence[tuple[str, Any]] | None = None
    ) -> httpx.Request:
        headers = {"Accept": spec.accept, **dict(spec.headers)}
        return self._client.build_request(
            spec.method,
            spec.path,
            params=list(spec.params) or None,
            json=spec.json,
            content=spec.content,
            files=spec.files if files is None else files,
            data=spec.data,
            headers=headers,
            timeout=spec.timeout if spec.timeout is not None else self._timeout_for(spec),
        )

    def _timeout_for(self, spec: RequestSpec) -> httpx.Timeout:
        """The client's timeout, with the read limit raised for a slow operation.

        Only ever lengthened: a client configured with a longer read timeout, or
        none at all, keeps it.
        """
        timeout = self.config.timeout
        floor = spec.operation.min_read_timeout
        if floor is None or timeout.read is None or timeout.read >= floor:
            return timeout
        return httpx.Timeout(
            connect=timeout.connect, read=floor, write=timeout.write, pool=timeout.pool
        )

    async def _pace(self) -> None:
        if self._throttle is None:
            return
        slept = await self._throttle.acquire()
        if slept:
            self.counters.increment("throttle_sleep_seconds", slept)
            self._notify("on_sleep", slept, "rate-limit")

    def _notify(self, hook: str, *args: Any) -> None:
        """Invoke a hook if the caller supplied one.

        Hooks are observability, so a broken hook must never fail the request
        that triggered it.
        """
        if self.hooks is None:
            return
        callback = getattr(self.hooks, hook, None)
        if callback is None:
            return
        try:
            callback(*args)
        except Exception:
            logger.warning("forward_sdk hook %s raised; ignoring", hook, exc_info=True)

    async def _sleep_before_retry(
        self, spec: RequestSpec, attempt: int, delay: float, reason: str
    ) -> None:
        self.counters.increment("http_retries")
        self.counters.increment("retry_sleep_seconds", delay)
        self._notify("on_retry", spec.operation, attempt, delay, reason)
        logger.debug("retrying %s after %.2fs (attempt %d, %s)", spec, delay, attempt + 1, reason)
        await asyncio.sleep(delay)

    def _retry_delay(self, attempt: int, retry_after: float | None) -> float:
        policy = self.config.retries
        return backoff_delay(
            attempt,
            base=policy.backoff_base,
            cap=policy.backoff_cap,
            retry_after=retry_after,
            max_retry_after=policy.max_retry_after,
        )

    async def send(self, spec: RequestSpec) -> httpx.Response:
        """Send a request and return a successful response, or raise.

        Retries transient failures. A request whose body is not safe to repeat
        is retried only on a connection error, where the server demonstrably
        never received it.
        """
        opened: list[Any] = []
        try:
            return await self._send(spec, self._open_files(spec, opened))
        finally:
            for handle in opened:
                handle.close()

    async def _send(
        self, spec: RequestSpec, files: Sequence[tuple[str, Any]] | None
    ) -> httpx.Response:
        policy = self.config.retries
        last_error: Exception | None = None

        for attempt in range(policy.max_attempts):
            final = attempt == policy.max_attempts - 1
            await self._pace()
            request = self._build(spec, files)
            self._notify("on_request", spec.operation, request)
            self.counters.mark_attempt(time.time())
            started = time.monotonic()

            undecodable: httpx.DecodingError | None = None
            try:
                # Streamed and then read here, so that a body that cannot be
                # decoded still leaves the status to act on.
                response = await self._client.send(request, stream=True)
                try:
                    await response.aread()
                except httpx.DecodingError as exc:
                    undecodable = exc
                finally:
                    await response.aclose()
                if undecodable is not None:
                    response = _with_empty_body(response)
            except httpx.TransportError as exc:
                self._count_transport_failure(exc)
                last_error = exc
                if (
                    final
                    or _slow_and_started(spec, exc)
                    or not _retry_on_transport_error(spec, exc)
                ):
                    raise ForwardTransportError(
                        f"{spec.method} {spec.path} failed: {exc}", attempts=attempt + 1
                    ) from exc
                await self._sleep_before_retry(
                    spec, attempt, self._retry_delay(attempt, None), type(exc).__name__
                )
                continue

            self._notify("on_response", spec.operation, response, time.monotonic() - started)
            self.counters.record_status(response.status_code)
            if undecodable is not None and response.status_code < 400:
                raise_for_response(response, undecodable=undecodable)

            # Forward's rate limiter is a filter in front of the handler, so its
            # 429 cannot follow a processed request and a create may be repeated.
            # Every other retryable status, and any other 429 (the one-active-chat
            # refusal is one, and callers handle that themselves), may not be.
            if (
                response.status_code in RETRYABLE_STATUS
                and not final
                and not _slow_and_failed(spec, response.status_code)
                and (spec.idempotent or await _is_rate_limit_refusal(response))
            ):
                self._count_retried(response.status_code)
                await response.aread()
                delay = self._retry_delay(
                    attempt, parse_retry_after(response.headers.get("retry-after"))
                )
                await self._sleep_before_retry(spec, attempt, delay, f"HTTP {response.status_code}")
                continue

            if response.status_code >= 400:
                self._count_refused(response.status_code)
                await response.aread()
                raise_for_response(
                    response,
                    operation=spec.operation,
                    attempts=attempt + 1,
                    error_info=parse_error_body(response),
                )

            return response

        # Only reachable if the loop exhausted attempts without returning or
        # raising, which the retry branches above make impossible.
        raise ForwardTransportError(
            f"{spec.method} {spec.path} exhausted {policy.max_attempts} attempts",
            attempts=policy.max_attempts,
        ) from last_error

    def _count_transport_failure(self, exc: httpx.TransportError) -> None:
        self.counters.increment("transport_errors")
        if isinstance(exc, httpx.TimeoutException):
            self.counters.increment("http_timeouts")

    def _count_retried(self, status: int) -> None:
        if status == 429:
            self.counters.increment("http_429")
        self.counters.increment("http_transient")

    def _count_refused(self, status: int) -> None:
        self.counters.increment("http_errors")
        if status == 429:
            self.counters.increment("http_429")
        if status in RETRYABLE_STATUS:
            self.counters.increment("http_transient")
        else:
            self.counters.increment("http_rejected")

    @asynccontextmanager
    async def stream(self, spec: RequestSpec) -> AsyncIterator[httpx.Response]:
        """Open a streaming response.

        Retries cover connecting and receiving the response head. Once the body
        has started arriving a failure is surfaced, because rewinding a partly
        consumed stream would silently drop or duplicate rows; callers who need
        resumability should page instead.

        A request that is not safe to repeat is retried only when Forward cannot
        have run it, by the same rule as :meth:`send`.

        A transport failure while the body is read, by the caller or here for an
        error response, raises :class:`~forward_sdk.errors.ForwardTransportError`.
        A body that does not match its ``Content-Encoding`` raises
        :class:`~forward_sdk.errors.ForwardResponseError`, or, with an error
        status, is treated as empty.

        ``on_response`` is called when each response's head arrives, before its
        body is read, and the elapsed time it is given ends there.
        """
        policy = self.config.retries
        stream_read: float | None = self.config.stream_read_timeout
        floor = spec.operation.min_read_timeout
        if floor is not None and stream_read is not None and stream_read < floor:
            stream_read = floor
        timeout = httpx.Timeout(
            connect=self.config.timeout.connect,
            read=stream_read,
            write=self.config.timeout.write,
            pool=self.config.timeout.pool,
        )

        for attempt in range(policy.max_attempts):
            final = attempt == policy.max_attempts - 1
            await self._pace()
            request = self._build(spec)
            request.extensions["timeout"] = timeout.as_dict()
            self._notify("on_request", spec.operation, request)
            self.counters.mark_attempt(time.time())
            started = time.monotonic()

            response: httpx.Response | None = None
            try:
                response = await self._client.send(request, stream=True)
            except httpx.TransportError as exc:
                self._count_transport_failure(exc)
                if (
                    final
                    or _slow_and_started(spec, exc)
                    or not _retry_on_transport_error(spec, exc)
                ):
                    raise ForwardTransportError(
                        f"{spec.method} {spec.path} failed: {exc}", attempts=attempt + 1
                    ) from exc
                await self._sleep_before_retry(
                    spec, attempt, self._retry_delay(attempt, None), type(exc).__name__
                )
                continue

            assert isinstance(response.stream, httpx.AsyncByteStream)
            response.stream = _GuardedBody(
                response.stream, spec, attempt + 1, self._count_transport_failure
            )
            if response.status_code < 400:
                _guard_decoding(response)

            try:
                self._notify("on_response", spec.operation, response, time.monotonic() - started)
                self.counters.record_status(response.status_code)
                retry = (
                    response.status_code in RETRYABLE_STATUS
                    and not final
                    and not _slow_and_failed(spec, response.status_code)
                    and (spec.idempotent or await _is_rate_limit_refusal(response))
                )
            except BaseException:
                await response.aclose()
                raise
            if retry:
                self._count_retried(response.status_code)
                retry_after = parse_retry_after(response.headers.get("retry-after"))
                await response.aclose()
                await self._sleep_before_retry(
                    spec,
                    attempt,
                    self._retry_delay(attempt, retry_after),
                    f"HTTP {response.status_code}",
                )
                continue

            if response.status_code >= 400:
                self._count_refused(response.status_code)
                unreadable = False
                try:
                    await response.aread()
                except (httpx.DecodingError, httpx.StreamConsumed):
                    # Consumed: an earlier read here or in a hook already failed.
                    unreadable = True
                finally:
                    await response.aclose()
                if unreadable:
                    response = _with_empty_body(response)
                raise_for_response(
                    response,
                    operation=spec.operation,
                    attempts=attempt + 1,
                    error_info=parse_error_body(response),
                )

            try:
                yield response
            finally:
                await response.aclose()
            return

        raise ForwardTransportError(  # pragma: no cover - unreachable, see send()
            f"{spec.method} {spec.path} exhausted {policy.max_attempts} attempts",
            attempts=policy.max_attempts,
        )


def _slow_and_started(spec: RequestSpec, exc: httpx.TransportError) -> bool:
    """A slow operation's request may have reached Forward, so it is not repeated.

    An operation with ``min_read_timeout`` starts work on Forward that can run
    for many minutes (a queued search task). Repeating it after a read timeout
    or a dropped connection waits that long again and queues a second task
    beside the first. Only a failure to connect, where Forward never saw the
    request, or a wait for a free pooled connection, is retried.
    """
    if spec.operation.min_read_timeout is None:
        return False
    return not isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout))


def _slow_and_failed(spec: RequestSpec, status: int) -> bool:
    """A slow operation's 5xx is final; see :func:`_slow_and_started`. A 429 is
    Forward's rate limiter refusing before any work began, so it is retried."""
    return spec.operation.min_read_timeout is not None and status >= 500


def _retry_on_transport_error(spec: RequestSpec, exc: httpx.TransportError) -> bool:
    """Whether a transport failure may be retried for this request.

    A connect error means the server never saw the request, so even a create is
    safe to repeat. Anything later (a read timeout, a dropped connection
    mid-flight) may have been processed, so only idempotent requests repeat.
    """
    if isinstance(exc, httpx.ConnectError | httpx.ConnectTimeout):
        return True
    return spec.idempotent


async def _is_rate_limit_refusal(response: httpx.Response) -> bool:
    """Whether this is Forward's per-user rate-limit lockout (a 429 before any handler)."""
    if response.status_code != 429:
        return False
    try:
        await response.aread()
    except (httpx.DecodingError, httpx.StreamConsumed):
        return False  # No readable body, so nothing says it is the rate limiter.
    return "rate limit exceeded" in response.text.lower()
