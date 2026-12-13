"""What the 26.12 line drops and adds, for the guards of the public surface.

A guard compares today's surface with one recorded earlier. A new line may
remove what its Forward release does not describe, so each removal is
named in ``fixtures/line_26_12_removals.json``. A name missing from the package
and from that list still fails the guard.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

_FIXTURES = Path(__file__).resolve().parent / "fixtures"

ADDED_FOR_26_12: dict[str, Any] = json.loads(
    (_FIXTURES / "line_26_12_additions.json").read_text(encoding="utf-8")
)
REMOVED_FOR_26_12: dict[str, Any] = json.loads(
    (_FIXTURES / "line_26_12_removals.json").read_text(encoding="utf-8")
)

# A name on both lists would be cancelled without a trace.
for _group, _gone in REMOVED_FOR_26_12.items():
    if isinstance(_gone, list):
        assert not set(_gone) & set(ADDED_FOR_26_12.get(_group, [])), _group

REMOVED_MODULES: frozenset[str] = frozenset(REMOVED_FOR_26_12["modules"])
REMOVED_OPERATIONS: frozenset[str] = frozenset(REMOVED_FOR_26_12["operations"])


def removed_names(module: str) -> frozenset[str]:
    """The names ``module`` no longer has, by the list."""
    if module == "forward_sdk.models":
        return frozenset(REMOVED_FOR_26_12["models"])
    return frozenset(REMOVED_FOR_26_12["exports"].get(module, []))


def kept(module: str, names: Iterable[str]) -> list[str]:
    """``names`` without those the list removes from ``module``."""
    if module in REMOVED_MODULES:
        return []
    gone = removed_names(module)
    return [name for name in names if name not in gone]
