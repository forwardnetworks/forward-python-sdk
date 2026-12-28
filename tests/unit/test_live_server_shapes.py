"""Shapes a Forward 26.12.0-12 server answers with that the models once refused."""

import pytest

from forward_sdk import models

STAMP = "2026-01-02T03:04:05.678Z"


@pytest.mark.parametrize("stamp", [STAMP, 1767323045678])
def test_collector_created_at_is_a_timestamp(stamp: object) -> None:
    collector = models.CollectorWithStatus.model_validate({"id": "C1", "createdAt": stamp})
    assert collector.created_at is not None and collector.created_at.year == 2026


@pytest.mark.parametrize("stamp", [STAMP, 1767323045678])
def test_security_matrix_filter_times_are_timestamps(stamp: object) -> None:
    item = models.SecurityMatrixFilter.model_validate({"createdAt": stamp, "lastEditedAt": stamp})
    assert item.created_at is not None and item.created_at.year == 2026
    assert item.last_edited_at is not None and item.last_edited_at.year == 2026


def test_default_thresholds_may_state_no_medium_level() -> None:
    body: dict[str, object] = {
        name: 0.9
        for name in (
            "minimumHighThreshold",
            "highCpuUsage",
            "highMemoryUsage",
            "highInputUtilization",
            "highOutputUtilization",
            "minimumMediumThreshold",
        )
    }
    body |= dict.fromkeys(
        ("mediumCpuUsage", "mediumMemoryUsage", "mediumInputUtilization", "mediumOutputUtilization")
    )
    assert models.PerfDefaultUtilizationThresholds.model_validate(body).medium_cpu_usage is None


def test_a_new_collector_keeps_its_key() -> None:
    created = models.CollectorWithAuthKey.model_validate(
        {"id": "C1", "authorizationKey": "k", "createdAt": STAMP}
    )
    assert created.created_at is not None and created.created_at.year == 2026
