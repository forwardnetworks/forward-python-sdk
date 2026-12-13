"""``NqeRunResult.truncated``: a page with fewer rows than Forward says matched."""

from __future__ import annotations

import pytest

from forward_sdk.errors import ForwardResponseError
from forward_sdk.models import NqeRunResult


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"items": [{"a": 1}], "totalNumItems": 3}, True),
        ({"items": [{"a": 1}, {"a": 2}], "totalNumItems": 2}, False),
        ({"items": [], "totalNumItems": 0}, False),
    ],
)
def test_truncated(payload: dict[str, object], expected: bool) -> None:
    result = NqeRunResult.model_validate({"snapshotId": "9", **payload})
    assert result.truncated is expected


@pytest.mark.parametrize("payload", [{"items": [{"a": 1}]}, {"totalNumItems": 5}])
def test_a_page_without_rows_or_a_total_is_refused(payload: dict[str, object]) -> None:
    """Forward 26.12 always sends both."""
    with pytest.raises(ForwardResponseError):
        NqeRunResult.model_validate({"snapshotId": "9", **payload})


def test_truncated_is_not_sent_back() -> None:
    result = NqeRunResult.model_validate({"snapshotId": "9", "items": [], "totalNumItems": 1})
    assert "truncated" not in result.to_api()
