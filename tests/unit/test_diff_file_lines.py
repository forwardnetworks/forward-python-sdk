"""A device diff reports ``fileLines`` as stored file name to line ranges.

The published ``FileLines`` (one file and its lines, on device interfaces) has the
same name and a different shape; the diff entries must not take it.
"""

from __future__ import annotations

from typing import Any

import pytest

from forward_sdk import models

FILE_LINES = {"edge-rtr-1,configuration.txt": [{"start": 10, "end": 12}]}


@pytest.mark.parametrize(
    "name",
    [
        "DeviceAclDiff",
        "DeviceArpDiff",
        "DeviceInterfaceDiff",
        "DeviceMacDiff",
        "DeviceNatDiff",
    ],
)
def test_diff_entry_file_lines_are_a_map_of_file_to_ranges(name: str) -> None:
    body: dict[str, Any] = {
        "diffs": [{"diffType": "ADDED", "b": {"fileLines": FILE_LINES}}],
    }

    diff = getattr(models, name).model_validate(body)

    dumped = diff.model_dump(by_alias=True, exclude_unset=True)
    assert dumped["diffs"][0]["b"]["fileLines"] == FILE_LINES
