"""Keep the names of generated models meaning what they meant.

The model generator tells apart classes that would share a name (``Type``,
``Type1``, ``Type2``) by the order it meets them, names the one class it makes
for identical schemas after whichever it met first, and writes the others as
subclasses of that one which add nothing. So a schema added anywhere can rename types a
caller imports. ``spec/model-names.json`` records for each name its shape (the
names of its bases and members), the class it copies, and where
it is used (owning class and field). Generated output is brought back to the
record, and a class the record does not know takes a number no recorded name has
had.
"""

from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

RECORD = Path("spec/model-names.json")

#: A use of a class: owning class, field, position among the classes that
#: annotation names.
Site = tuple[str, str, int]


class Entry(NamedTuple):
    shape: str
    parent: str
    sites: tuple[Site, ...]


def stem(name: str) -> str:
    return re.sub(r"\d+$", "", name)


def _classes(tree: ast.Module) -> dict[str, ast.ClassDef]:
    return {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}


def _named(node: ast.AST, classes: dict[str, ast.ClassDef]) -> list[str]:
    """The classes an expression names, in the order they are written."""
    found = [n for n in ast.walk(node) if isinstance(n, ast.Name) and n.id in classes]
    return [n.id for n in sorted(found, key=lambda n: (n.lineno, n.col_offset))]


def _members(node: ast.ClassDef) -> list[str]:
    return [
        target.id
        for item in node.body
        if isinstance(item, (ast.Assign, ast.AnnAssign))
        for target in (item.targets if isinstance(item, ast.Assign) else [item.target])
        if isinstance(target, ast.Name) and target.id != "model_config"
    ]


def _fields(node: ast.ClassDef) -> set[str]:
    """The member statements of a class, apart from its configuration."""
    return {
        ast.dump(item)
        for item in node.body
        if isinstance(item, (ast.Assign, ast.AnnAssign)) and "model_config" not in ast.dump(item)
    }


def _parent(node: ast.ClassDef, classes: dict[str, ast.ClassDef]) -> str:
    """The class this one copies: its only base, to which it adds nothing. Or ""."""
    bases = [base.id for base in node.bases if isinstance(base, ast.Name)]
    if len(bases) == 1 and bases[0] in classes and _fields(node) <= _fields(classes[bases[0]]):
        return bases[0]
    return ""


def _shape(name: str, classes: dict[str, ast.ClassDef]) -> str:
    """Base and member names; an empty subclass has the shape of what it copies."""
    node = classes[name]
    while parent := _parent(node, classes):
        node = classes[parent]
    bases = [stem(base.id) for base in node.bases if isinstance(base, ast.Name)]
    return " ".join([*bases, ":", *_members(node)])


def sites(classes: dict[str, ast.ClassDef]) -> dict[str, list[Site]]:
    found: dict[str, list[Site]] = defaultdict(list)
    for owner, node in classes.items():
        # Which of two identical classes copies the other turns with the order
        # of the description, so that link is not a use.
        uses = [] if _parent(node, classes) else [("(base)", base) for base in node.bases]
        uses += [
            (item.target.id, item.annotation)
            for item in node.body
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
        ]
        seen: dict[str, int] = defaultdict(int)
        for field, expression in uses:
            for name in _named(expression, classes):
                found[name].append((owner, field, seen[field]))
                seen[field] += 1
    return found


def _root(name: str, classes: dict[str, ast.ClassDef]) -> str:
    while parent := _parent(classes[name], classes):
        name = parent
    return name


def _arranged(
    group: list[str], record: dict[str, Entry], now: dict[str, str]
) -> dict[str, str] | None:
    """Each class of a copy group to its recorded base, definition first.

    ``None`` when the record does not describe this group as one definition
    and its copies, or already agrees with ``now``.
    """
    if any(name not in record for name in group):
        return None
    wanted = {n: record[n].parent if record[n].parent in group else "" for n in group}
    placed = [name for name, parent in wanted.items() if not parent]
    if len(placed) != 1:
        return None
    for name in placed:  # grows as it is read
        placed += [n for n in group if wanted[n] == name and n not in placed]
    if len(placed) != len(group) or all(now[n] == wanted[n] for n in group):
        return None
    return {name: wanted[name] for name in placed}


def restore_definitions(source: str, record: dict[str, Entry]) -> str:
    """Give each of a set of identical classes the base the record gives it.

    Which of them the generator writes in full, and which as copies of which,
    follows the order of the description.
    """
    classes = _classes(ast.parse(source))
    groups: dict[str, list[str]] = defaultdict(list)
    for name in classes:
        groups[_root(name, classes)].append(name)
    now = {name: _parent(node, classes) for name, node in classes.items()}
    lines = source.split("\n")

    def segment(name: str) -> list[str]:
        node = classes[name]
        return lines[node.lineno - 1 : node.end_lineno]

    replaced: list[tuple[int, int, list[str]]] = []
    for root, group in groups.items():
        wanted = _arranged(group, record, now) if len(group) > 1 else None
        if wanted is None:
            continue
        definition = next(iter(wanted))
        block: list[str] = []
        for name, parent in wanted.items():
            if name == definition:
                text = segment(root)
                text = [re.sub(rf"^class {root}\b", f"class {name}", text[0]), *text[1:]]
            else:
                # The definition's old name takes the body of the copy it trades with.
                body = segment(definition if name == root else name)[1:]
                text = [f"class {name}({parent}):", *(body or ["    pass"])]
            block += [*text, "", ""]
        for name in group:
            node = classes[name]
            assert node.end_lineno is not None
            replaced.append((node.lineno - 1, node.end_lineno, block[:-2] if name == root else []))
    for first, last, text in sorted(replaced, reverse=True):
        lines[first:last] = text
    return "\n".join(lines)


def families(names: set[str]) -> set[str]:
    """Stems under which the generator had to number at least one class."""
    return {stem(name) for name in names if stem(name) != name}


def assign(classes: dict[str, ast.ClassDef], record: dict[str, Entry]) -> dict[str, str]:
    """Generated name to the name it takes, for every class."""
    numbered = families(set(record)) | families(set(classes))
    used = sites(classes)
    shapes = {name: _shape(name, classes) for name in classes}
    # A name and shape that agree with the record need no further evidence,
    # unless the generator numbers that stem, where a number says nothing.
    final = {
        name: name
        for name in classes
        if name in record and stem(name) not in numbered and shapes[name] == record[name].shape
    }
    pending = set(record) - set(final)

    def by_use(same_shape: bool, same_stem: bool) -> bool:
        progress = False
        for pinned in sorted(pending):
            entry = record[pinned]
            wanted = set(entry.sites)
            scores = {
                name: sum((final.get(o, o), f, i) in wanted for o, f, i in used[name])
                for name in classes
                if name not in final
                and (not same_shape or shapes[name] == entry.shape)
                and (not same_stem or stem(name) == stem(pinned))
            }
            # A class nothing uses is known by its shape alone.
            if same_shape and not wanted:
                scores = {name: 1 for name in scores if not used[name]}
            best = max(scores.values(), default=0)
            matches = [name for name, score in scores.items() if score == best]
            if len(matches) > 1:
                matches = [name for name in matches if name == pinned] or matches
            if best and len(matches) == 1:
                final[matches[0]] = pinned
                pending.discard(pinned)
                progress = True
        return progress

    # Strongest evidence first, going back to it after every step forward.
    passes = ((True, True), (True, False), (False, True), (False, False))
    while any(by_use(*rule) for rule in passes):
        pass
    # What is left under its own name is that name, changed.
    for name in classes:
        if name not in final and name in pending:
            final[name] = name
            pending.discard(name)

    taken = set(record) | set(final.values())
    while len(final) < len(classes):
        waiting = [name for name in classes if name not in final]
        ready = [n for n in waiting if all(o in final for o, *_ in used[n])] or waiting
        name = min(
            ready,
            key=lambda n: (
                sorted((final.get(o, o), f, i) for o, f, i in used[n]),
                ast.dump(classes[n]),
            ),
        )
        candidate, number = stem(name), 0
        while candidate in taken:
            number += 1
            candidate = f"{stem(name)}{number}"
        final[name] = candidate
        taken.add(candidate)
    return final


def rename(source: str, final: dict[str, str]) -> str:
    """Rename classes at once, so two names can trade places."""
    changed = {old: new for old, new in final.items() if old != new}
    tree = ast.parse(source)
    spots: list[tuple[int, int, str]] = []
    targets = {
        id(item.target)
        for item in ast.walk(tree)
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in changed and id(node) not in targets:
            spots.append((node.lineno, node.col_offset, node.id))
    lines = source.split("\n")
    for statement in tree.body:
        if isinstance(statement, ast.ClassDef) and statement.name in changed:
            column = lines[statement.lineno - 1].index(f"class {statement.name}") + len("class ")
            spots.append((statement.lineno, column, statement.name))
    for row, column, name in sorted(spots, reverse=True):
        # ast counts columns in UTF-8 bytes.
        raw = lines[row - 1].encode()
        raw = raw[:column] + changed[name].encode() + raw[column + len(name.encode()) :]
        lines[row - 1] = raw.decode()
    return "\n".join(lines)


def load(path: Path) -> dict[str, Entry]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        name: Entry(shape, parent, tuple((o, f, i) for o, f, i in found))
        for name, (shape, parent, found) in data.items()
    }


def record_of(source: str, previous: dict[str, Entry]) -> dict[str, Entry]:
    """The record for finished output. A name that has gone stays, so it is not reused."""
    classes = _classes(ast.parse(source))
    used = sites(classes)
    now = {
        name: Entry(
            _shape(name, classes), _parent(classes[name], classes), tuple(sorted(used[name]))
        )
        for name in classes
    }
    return {**previous, **now}


def dump(record: dict[str, Entry]) -> str:
    lines = [
        f"{json.dumps(name)}: {json.dumps([entry.shape, entry.parent, entry.sites])}"
        for name, entry in sorted(record.items())
    ]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def pin(path: Path, record_path: Path = RECORD) -> int:
    """Rename the generated models at ``path`` to the record, and update the record."""
    record = load(record_path)
    source = path.read_text(encoding="utf-8")
    final = assign(_classes(ast.parse(source)), record)
    source = restore_definitions(rename(source, final), record)
    # A class given another stem's name keeps the generator's name as an alias.
    aliases = [
        f"{old} = {new}"
        for old, new in sorted(final.items())
        if stem(old) != stem(new) and old not in final.values()
    ]
    if aliases:
        source = source.rstrip("\n") + "\n\n\n" + "\n".join(aliases) + "\n"
    path.write_text(source, encoding="utf-8")
    record_path.write_text(dump(record_of(source, record)), encoding="utf-8")
    return sum(old != new for old, new in final.items())
