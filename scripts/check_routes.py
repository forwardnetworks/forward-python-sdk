"""Checks that a Forward release's controllers map every unpublished route.

Usage::

    FWD_CONTROLLERS_DIR=<dir> python scripts/check_routes.py [unpublished.yaml] [--record r.json]

The directory holds the release's controller sources (``web/src/main/java``) and a
file ``RELEASE_COMMIT`` naming the fwd commit they were taken from, which must be the
record's ``fwd_commit``. A route is mapped when a ``@*Mapping`` annotation serves its
method, path and ``params`` selector; variable names are ignored. A query key in a route's
path must be named by that ``params`` or, unless it is ``action``, ``view`` or ``op``, be
bound by the handler's arguments. A mapping built from a constant that cannot be
resolved maps nothing.

The extractor is a regex pass over the annotations, after the Go SDK's
``cmd/routecheck``. It proves that a release maps a route, not how the route behaves.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

import yaml

#: ``(method, path, selector)``: lower-case method, path without query, ``k=v&k2`` or None.
#: A ``+k`` part is a required query parameter: it is sent but is not part of the path.
Route = tuple[str, str, "str | None"]
#: ``(file, line)`` of a mapping annotation.
Source = tuple[str, int]

HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")
MAPPINGS = {
    "GetMapping": "get",
    "PostMapping": "post",
    "PutMapping": "put",
    "PatchMapping": "patch",
    "DeleteMapping": "delete",
}

_COMMENT_OR_STRING = re.compile(
    r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/', re.S
)
_ANNOTATION = re.compile(
    r"@(GetMapping|PostMapping|PutMapping|PatchMapping|DeleteMapping|RequestMapping)\b"
)
_CONTROLLER = re.compile(r"@(Rest)?Controller\b")
_CLASS = re.compile(r"^(?:public\s+|final\s+|abstract\s+)*(?:class|interface)\s+\w+", re.M)
_CONSTANT = re.compile(r"(?:static\s+final|final\s+static)\s+String\s+(\w+)\s*=\s*([^;]+);")
_PART = re.compile(r'"((?:[^"\\]|\\.)*)"|([A-Za-z_][\w.]*)')
_NAMED = re.compile(r"^\s*(\w+)\s*=(.*)$", re.S)
_METHOD = re.compile(r"RequestMethod\.(\w+)")
_VARIABLE = re.compile(r"\{(?:[^{}]|\{[^{}]*\})*\}")


def _strip_comments(text: str) -> str:
    """The source without comments, with every line break kept."""

    def blank(match: re.Match[str]) -> str:
        found = match.group(0)
        return found if found[0] in "\"'" else "\n" * found.count("\n")

    return _COMMENT_OR_STRING.sub(blank, text)


def _split(text: str) -> list[str]:
    """Split at the commas that are not inside a string, brackets or braces."""
    parts, depth, start, quoted, index = [], 0, 0, False, 0
    while index < len(text):
        char = text[index]
        if quoted:
            if char == "\\":
                index += 1
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "({":
            depth += 1
        elif char in ")}":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(text[start:index])
            start = index + 1
        index += 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def _arguments(text: str, start: int) -> tuple[dict[str, str], int]:
    """The arguments of the annotation whose name ends at ``start``, and where they end.

    An unnamed argument is ``value``.
    """
    opening = re.compile(r"\s*\(").match(text, start)
    if not opening:
        return {}, start
    depth, quoted, index = 1, False, opening.end()
    while index < len(text) and depth:
        char = text[index]
        if quoted:
            if char == "\\":
                index += 1
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        index += 1
    arguments = {}
    for part in _split(text[opening.end() : index - 1]):
        named = _NAMED.match(part)
        if named:
            arguments[named.group(1)] = named.group(2).strip()
        else:
            arguments["value"] = part
    return arguments, index


def _items(value: str) -> list[str]:
    value = value.strip()
    return _split(value[1:-1]) if value.startswith("{") else [value]


#: ``Class.NAME`` -> the constant's expression and the constants of the file declaring it.
Shared = dict[str, tuple[str, dict[str, str]]]


def _evaluate(expression: str, local: dict[str, str], shared: Shared, depth: int = 0) -> str:
    """A concatenation of literals and constants; an unknown constant stays visible."""
    out = []
    for literal, name in _PART.findall(expression):
        if not name:
            out.append(literal)
            continue
        qualifier, _, short = name.rpartition(".")
        found = shared.get(f"{qualifier.rsplit('.', 1)[-1]}.{short}") if qualifier else None
        if found is None and short in local:
            found = (local[short], local)
        if found and depth < 5:
            out.append(_evaluate(found[0], found[1], shared, depth + 1))
        else:
            out.append("{?" + name + "}")
    return "".join(out)


def _normal(path: str) -> str:
    return _VARIABLE.sub("{}", re.sub(r"//+", "/", "/" + path)).rstrip("/") or "/"


def _paths(arguments: dict[str, str], local: dict[str, str], shared: Shared) -> list[str]:
    value = arguments.get("value") or arguments.get("path")
    if not value:
        return [""]
    return [_evaluate(item, local, shared) for item in _items(value)] or [""]


def _conditions(arguments: dict[str, str], local: dict[str, str], shared: Shared) -> frozenset[str]:
    """Every condition of a mapping's ``params``, negated ones included."""
    value = arguments.get("params")
    return frozenset(_evaluate(i, local, shared) for i in _items(value)) if value else frozenset()


def _parameters(signature: str) -> list[str]:
    """The declarations between the parentheses of a method: its last top-level group."""
    while _GENERIC.search(signature):
        signature = _GENERIC.sub("", signature)
    depth, opened, group = 0, 0, ""
    for index, char in enumerate(signature):
        if char == "(":
            if depth == 0:
                opened = index
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                group = signature[opened + 1 : index]
    return _split(group)


def _handler_params(text: str, start: int, local: dict[str, str], shared: Shared) -> frozenset[str]:
    """The query parameters the method after ``start`` binds.

    Spring binds ``@RequestParam`` arguments and unannotated ones (``SnapshotId snapshotId``).
    """
    depth, index, quoted = 0, start, False
    while index < len(text):
        char = text[index]
        if quoted:
            if char == "\\":
                index += 1
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char in "{;" and depth == 0:
            break
        index += 1
    names = set()
    for declaration in _parameters(text[start:index]):
        if _NOT_QUERY.search(declaration):
            continue
        request = _REQUEST_PARAM.search(declaration)
        if request:
            arguments, _ = _arguments(declaration, request.end())
            named = arguments.get("value") or arguments.get("name")
            if named:
                names.add(_evaluate(named, local, shared))
                continue
        words = re.findall(r"\w+", _ANY_ANNOTATION.sub(" ", declaration))
        if words:
            names.add(words[-1])
    return frozenset(names)


#: A handler Spring serves by URL rather than by annotation (the MCP endpoint).
_URL_MAP = re.compile(r"setUrlMap\(\s*Map\.of\(\s*([\w.]+|\"[^\"]*\")")
_REQUEST_PARAM = re.compile(r"@RequestParam\b")
_NOT_QUERY = re.compile(r"@(PathVariable|RequestBody|RequestPart|RequestHeader|CookieValue)\b")
_ANY_ANNOTATION = re.compile(r"@[\w.]+(?:\s*\([^()]*\))?")
_GENERIC = re.compile(r"<[^<>]*>")


class _Mapping(NamedTuple):
    method: str | None  # None serves every method
    path: str
    conditions: frozenset[str]
    handler_params: frozenset[str]
    source: Source


def _controller_mappings(file: Path, text: str, shared: Shared) -> list[_Mapping]:
    local = dict(_CONSTANT.findall(text))
    found = [
        _Mapping(
            None,
            _normal(_evaluate(match.group(1), local, shared)),
            frozenset(),
            frozenset(),
            (str(file), text.count("\n", 0, match.start()) + 1),
        )
        for match in _URL_MAP.finditer(text)
    ]
    declared = _CLASS.search(text)
    if not _CONTROLLER.search(text) or not declared:
        return found
    head = text[: declared.start()]
    prefixes, common = [""], frozenset[str]()
    for match in _ANNOTATION.finditer(head):
        if match.group(1) == "RequestMapping":
            arguments, _ = _arguments(head, match.end())
            prefixes = _paths(arguments, local, shared)
            common = _conditions(arguments, local, shared)
    for match in _ANNOTATION.finditer(text, declared.start()):
        kind = match.group(1)
        arguments, end = _arguments(text, match.end())
        methods: list[str | None] = [MAPPINGS.get(kind)]
        if kind == "RequestMapping":
            methods = [m.lower() for m in _METHOD.findall(arguments.get("method", ""))] or [None]
        conditions = common | _conditions(arguments, local, shared)
        handler = _handler_params(text, end, local, shared)
        source = (str(file), text.count("\n", 0, match.start()) + 1)
        for prefix in prefixes:
            for path in _paths(arguments, local, shared):
                full = f"{prefix}/{path}"
                if "{?" in full:  # an unresolved constant must never act as a wildcard
                    continue
                found.extend(
                    _Mapping(method, _normal(full), conditions, handler, source)
                    for method in methods
                )
    return [mapping for mapping in found if "?" not in mapping.path]


def _mappings(controllers_dir: Path) -> list[_Mapping]:
    sources = {
        file: _strip_comments(file.read_text(encoding="utf-8"))
        for file in sorted(controllers_dir.rglob("*.java"))
    }
    shared: Shared = {}
    for file, text in sources.items():
        local = dict(_CONSTANT.findall(text))
        shared.update({f"{file.stem}.{name}": (value, local) for name, value in local.items()})
    return [m for file, text in sources.items() for m in _controller_mappings(file, text, shared)]


#: Keys whose value picks the handler, so only a mapping's ``params`` can account for one.
DISPATCH = ("action", "view", "op")


def _serves(mapped: str, path: str) -> bool:
    """Whether the mapping's path serves the route's; a variable also serves a literal segment."""
    theirs, ours = mapped.split("/"), _normal(path).split("/")
    return len(theirs) == len(ours) and all(
        m in (o, "{}") for m, o in zip(theirs, ours, strict=False)
    )


def _selects(mapping: _Mapping, selector: str | None) -> bool:
    """Whether the mapping's conditions are met and every key of the route's path is accounted for.

    A bare key in the route is a value the caller chooses, so it meets any condition on it.
    """
    parts = [p for p in (selector or "").split("&") if p]
    sent = {p.lstrip("+") for p in parts}
    keys = {p.partition("=")[0] for p in sent}
    for condition in mapping.conditions:
        if condition.startswith("!"):
            met = condition[1:] not in keys
        elif "!=" in condition:
            met = condition.replace("!=", "=") not in sent
        elif "=" in condition:
            met = condition in sent or condition.partition("=")[0] in sent
        else:
            met = condition in keys
        if not met:
            return False
    positive = [c for c in mapping.conditions if not c.startswith("!") and "!=" not in c]
    for part in parts:
        if part.startswith("+"):
            continue
        key, valued, _ = part.partition("=")
        if valued and key in DISPATCH:
            named = part in positive
        else:
            named = any(c.partition("=")[0] == key for c in positive)
        if not named and (key in DISPATCH or key not in mapping.handler_params):
            return False
    return True


def _preference(mapping: _Mapping) -> tuple[int, int, int, Source]:
    """Spring's order: fewer variables, then more conditions, then ``k=v`` before ``k``."""
    conditions = mapping.conditions
    valued = sum("=" in c and "!=" not in c for c in conditions)
    return (mapping.path.count("{}"), -len(conditions), -valued, mapping.source)


def unmapped_routes(
    controllers_dir: Path, routes: Sequence[Route]
) -> tuple[list[Route], dict[Route, Source]]:
    """The routes no controller maps, and where each of the others is mapped."""
    mappings = _mappings(Path(controllers_dir))
    unmapped: list[Route] = []
    mapped: dict[Route, Source] = {}
    for route in routes:
        method, path, selector = route
        found = [
            mapping
            for mapping in mappings
            if mapping.method in (method, None)
            and _serves(mapping.path, path)
            and _selects(mapping, selector)
        ]
        if found:
            mapped[route] = min(found, key=_preference).source
        else:
            unmapped.append(route)
    return unmapped, mapped


def _expand(path: str, parameters: Sequence[dict[str, object]]) -> list[str]:
    """The paths of a route whose path variable the description limits to an ``enum``."""
    paths = [path]
    for parameter in parameters:
        schema = parameter.get("schema")
        values = schema.get("enum") if isinstance(schema, dict) else None
        if parameter.get("in") == "path" and values:
            variable = "{" + str(parameter["name"]) + "}"
            paths = [p.replace(variable, str(value)) for p in paths for value in values]
    return paths


def routes_of(description: Path) -> list[Route]:
    """The description's routes; a required query parameter counts as sent, like the path's."""
    document = yaml.load(description.read_bytes(), Loader=yaml.CSafeLoader)
    routes: list[Route] = []
    for key, item in (document.get("paths") or {}).items():
        path, _, query = key.partition("?")
        for method, operation in item.items():
            if method not in HTTP_METHODS:
                continue
            parts = query.split("&") if query else []
            declared = (operation or {}).get("parameters", []) + item.get("parameters", [])
            parts += [
                "+" + p["name"]
                for p in declared
                if p.get("in") == "query" and p.get("required") and p["name"] not in parts
            ]
            routes.extend(
                (method, expanded, "&".join(parts) or None) for expanded in _expand(path, declared)
            )
    return routes


def _shown(route: Route) -> str:
    method, path, selector = route
    query = "&".join(p.lstrip("+") for p in selector.split("&")) if selector else ""
    return f"{method.upper()} {path}" + (f"?{query}" if query else "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("unpublished", nargs="?", type=Path, default=Path("spec/unpublished.yaml"))
    parser.add_argument("--record", type=Path, default=Path("spec/SPEC_SOURCE.json"))
    args = parser.parse_args(argv)

    directory = os.environ.get("FWD_CONTROLLERS_DIR")
    if not directory:
        print("FWD_CONTROLLERS_DIR is not set", file=sys.stderr)
        return 2
    commit = json.loads(args.record.read_text(encoding="utf-8"))["fwd_commit"]
    stamp = Path(directory, "RELEASE_COMMIT")
    found = stamp.read_text(encoding="utf-8").strip() if stamp.is_file() else "(no RELEASE_COMMIT)"
    if found != commit:
        print(f"{directory} holds {found}, not the record's {commit}", file=sys.stderr)
        return 2

    routes = routes_of(args.unpublished)
    unmapped, mapped = unmapped_routes(Path(directory), routes)
    for route, (file, line) in mapped.items():
        print(f"{_shown(route)}  {os.path.relpath(file, directory)}:{line}")
    for route in unmapped:
        print(f"NOT MAPPED: {_shown(route)}", file=sys.stderr)
    print(f"{len(mapped)} mapped, {len(unmapped)} not mapped at {commit[:12]}")
    return 1 if unmapped or not routes else 0


if __name__ == "__main__":
    sys.exit(main())
