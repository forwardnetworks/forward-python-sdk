"""A caller can learn from the docs which values the pre-save controller test takes."""

from __future__ import annotations

from pathlib import Path

import pytest

from forward_sdk._async.services._generated.controller_managed_setups import (
    AsyncControllerManagedSetupsService as AsyncService,
)
from forward_sdk._generated.operations import OPERATIONS
from forward_sdk._sync.services._generated.controller_managed_setups import (
    ControllerManagedSetupsService as SyncService,
)

#: ``ControllerDeviceType`` as Forward 26.11.2 publishes it.
PUBLISHED_TYPES = (
    "cisco_apic_api",
    "128t_conductor",
    "silver_peak_orchestrator_api",
    "prisma_sdwan_unified_api",
    "cisco_sdwan_vsmart_ssh",
    "versa_director_api",
)


@pytest.mark.parametrize("service", [AsyncService, SyncService])
def test_the_docstring_lists_the_types_and_the_pass_rule(
    service: type[AsyncService] | type[SyncService],
) -> None:
    doc = " ".join((service.test_controller_managed_setup.__doc__ or "").split())

    for value in PUBLISHED_TYPES:
        assert f"``{value}``" in doc
    assert "``CISCO_ACI``" in doc
    floor = OPERATIONS["testControllerManagedSetup"].min_read_timeout
    assert floor is not None
    assert f"at least {floor:g} seconds" in doc
    assert 'except after a 429 whose body says "rate limit exceeded"' in doc
    assert "passed only if the result has ``end_time`` and no ``error``" in doc


def test_the_guide_lists_the_types() -> None:
    guide = (Path(__file__).parents[2] / "docs" / "unpublished.md").read_text(encoding="utf-8")

    for value in PUBLISHED_TYPES:
        assert f"| `{value}` |" in guide
