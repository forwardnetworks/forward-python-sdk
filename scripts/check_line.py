"""Checks that a line is exactly one Forward release's API.

Each function takes what it checks and returns what is wrong with it; an empty list
means nothing is. The tests call them on the tree.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

#: line -> (release, fwd commit, sha256 of that release's joined description)
PINS = {
    "26.11": (
        "26.11.4-01",
        "57aab2ee793175852adb0273e118157982fb7e16",
        "45bfc729ad839ce8ddc460dd12e44fc9fa79f278c853df93a5758d2a327a6de2",
    ),
    "26.12": (
        "26.12.0-02",
        "f67e25753267405408e69b2c66a57a87c523982d",
        "4845218e84a5819b78a5d5f38c1cb448c545df76b52c781989aaea9022e6d83b",
    ),
}
#: The query parameter that selects backdate, by line.
BACKDATE_SELECTOR = {"26.11": "op", "26.12": "action"}
MIN_BACKDATE_OPERATIONS = 8
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")

# The names of a compatibility layer are assembled so that this file does not match itself.
LAYER_FILE = "compat" + ".yaml"
LAYER_KEY = re.compile("x-" + "compat-")
LAYER_PHRASES = ("Not published " + "since", "is deprecated in the " + "Forward API")
ALIAS_PREFIX = "Publi" + "shed"

_VERSION = re.compile(r"(\d{2}\.\d{1,2})\.(0|[1-9]\d*)")


def _line_of(version: str) -> str:
    return ".".join(version.split(".")[:2])


def _count_operations(path: Path) -> int:
    document = yaml.load(path.read_bytes(), Loader=yaml.CSafeLoader)
    return sum(
        1
        for item in (document.get("paths") or {}).values()
        for method, operation in item.items()
        if method in HTTP_METHODS and isinstance(operation, dict) and "operationId" in operation
    )


def check_spec_source(record: Mapping[str, Any], version: str, description_path: Path) -> list[str]:
    """The fields of the source record that do not name this line's release and vendored file."""
    release, commit, joined = PINS.get(_line_of(version), (None, None, None))
    expected: dict[str, Any] = {
        "release": release,
        "fwd_commit": commit,
        "source_sha256": joined,
        "sha256": hashlib.sha256(description_path.read_bytes()).hexdigest(),
        "operations": _count_operations(description_path),
    }
    return [
        field for field, value in expected.items() if value is None or record.get(field) != value
    ]


def check_version(version: str, record: Mapping[str, Any]) -> list[str]:
    """What is wrong with ``version`` for the release the record names."""
    match = _VERSION.fullmatch(version)
    if not match:
        return [f"{version}: not YY.M.N"]
    release = str(record.get("release") or "")
    if match.group(1) != _line_of(release):
        return [f"{version}: not the line of release {release or '(none)'}"]
    return []


def _docstrings(tree: ast.Module) -> set[int]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def _python_findings(text: str, is_script: bool) -> list[str]:
    tree = ast.parse(text)
    found = [
        f"class {node.name}"
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and node.name.startswith(ALIAS_PREFIX)
    ]
    if is_script:
        docstrings = _docstrings(tree)
        if any(
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and LAYER_FILE in node.value
            and id(node) not in docstrings
            for node in ast.walk(tree)
        ):
            found.append(f"reads {LAYER_FILE}")
    return found


def _schema_aliases(path: Path, text: str) -> list[str]:
    if path.suffix not in (".yaml", ".yml", ".json"):
        return []
    load = json.loads if path.suffix == ".json" else lambda t: yaml.load(t, Loader=yaml.CSafeLoader)
    document = load(text)
    if not isinstance(document, dict):
        return []
    components = document.get("components")
    schemas = components.get("schemas") if isinstance(components, dict) else None
    return [f"schema {name}" for name in schemas or {} if name.startswith(ALIAS_PREFIX)]


def find_compat_layer(root: Path) -> list[str]:
    """Every trace of a compatibility layer between lines, as ``path: what``.

    The design records kept under ``docs`` are history and may name one.
    """
    records = (root / "docs" / "adrs", root / "docs" / "specs")
    files = [root / "README.md"]
    for folder in ("spec", "scripts", "src", "docs"):
        files.extend(sorted((root / folder).rglob("*")))
    findings = []
    for path in files:
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if any(path.is_relative_to(record) for record in records):
            continue
        name = path.relative_to(root).as_posix()
        if name.startswith("spec/") and path.name == LAYER_FILE:
            findings.append(f"{name}: compatibility file")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found = [f"text {phrase!r}" for phrase in LAYER_PHRASES if phrase in " ".join(text.split())]
        if name.startswith(("spec/", "scripts/", "src/")) and LAYER_KEY.search(text):
            found.append("x-" + "compat key")
        if name.startswith("spec/"):
            found.extend(_schema_aliases(path, text))
        if path.suffix == ".py":
            found.extend(_python_findings(text, is_script=name.startswith("scripts/")))
        findings.extend(f"{name}: {what}" for what in found)
    return findings


Routes = Mapping[str, tuple[str, str]]


def check_operation_set(table: Routes, described: Routes, unpublished: Routes) -> list[str]:
    """The operation ids at which the table is not the description plus the unpublished routes.

    A path carries its query selector, which is what tells two routes on one path apart.
    """
    expected = {**unpublished, **described}
    wrong = set(table) ^ set(expected)
    wrong |= {key for key in set(table) & set(expected) if table[key] != expected[key]}
    published = set(described.values())
    wrong |= {key for key, route in unpublished.items() if key in described or route in published}
    return sorted(wrong)


def check_backdate(requests: Mapping[str, Sequence[tuple[str, str]]], version: str) -> list[str]:
    """The backdate operations that do not send exactly this line's selector."""
    own = BACKDATE_SELECTOR[_line_of(version)]
    others = set(BACKDATE_SELECTOR.values()) - {own}
    wrong = [
        key
        for key, query in requests.items()
        if (own, "backdate") not in query or any((other, "backdate") in query for other in others)
    ]
    if len(requests) < MIN_BACKDATE_OPERATIONS:
        wrong.append(f"only {len(requests)} backdate operations")
    return wrong


def _properties(schema: Mapping[str, Any], schemas: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    """A schema's property names and required names, through ``allOf`` and ``$ref``."""
    if "$ref" in schema:
        return _properties(schemas[schema["$ref"].rsplit("/", 1)[-1]], schemas)
    names = set(schema.get("properties") or {})
    required = set(schema.get("required") or [])
    for part in schema.get("allOf") or []:
        part_names, part_required = _properties(part, schemas)
        names |= part_names
        required |= part_required
    return names, required


def compare_with_description(
    description: Mapping[str, Any],
    table: Mapping[str, Any],
    models: Mapping[str, type[BaseModel]],
) -> list[str]:
    """Where tags, deprecation flags and model fields differ from the description."""
    findings = []
    for item in description["paths"].values():
        for method, operation in item.items():
            if method not in HTTP_METHODS or "operationId" not in operation:
                continue
            key = operation["operationId"]
            if key not in table:
                findings.append(f"{key}: not in the table")
                continue
            tags = operation.get("tags") or [None]
            wrong = []
            if table[key].tag != tags[0]:
                wrong.append(f"tag {table[key].tag!r}, not {tags[0]!r}")
            if table[key].deprecated != bool(operation.get("deprecated")):
                wrong.append(f"deprecated is {table[key].deprecated}")
            if wrong:
                findings.append(f"{key}: {'; '.join(wrong)}")
    schemas = description["components"]["schemas"]
    for name, model in models.items():
        names, required = _properties(schemas.get(name, {}), schemas)
        fields = {field.alias or attr: field for attr, field in model.model_fields.items()}
        has_required = {alias for alias, field in fields.items() if field.is_required()}
        wrong = []
        if has_required != required:
            wrong.append(f"required {sorted(has_required)}, not {sorted(required)}")
        if "password" in fields and "password" not in names:
            wrong.append("has a password the description lacks")
        if wrong:
            findings.append(f"{name}: {'; '.join(wrong)}")
    return findings
