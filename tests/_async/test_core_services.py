"""Networks, snapshots, devices and device tags."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest

from forward_sdk._async.client import AsyncForwardClient
from forward_sdk._ops import core as ops
from forward_sdk.errors import (
    ForwardError,
    ForwardExecutionError,
    ForwardNotFoundError,
    ForwardPermissionError,
    ForwardResponseError,
    ForwardServerError,
    ForwardTimeoutError,
)
from tests.conftest import Recorder, error_response, json_response

pytestmark = pytest.mark.anyio

SNAPSHOTS = "/api/networks/101/snapshots"
DEVICES = "/api/networks/101/devices"


def make_client(recorder: Recorder, **overrides: Any) -> AsyncForwardClient:
    settings: dict[str, Any] = {
        "username": "key",
        "password": "secret",
        "rate_limit_rpm": None,
        "network_id": "101",
        "transport": recorder.transport,
    }
    settings.update(overrides)
    return AsyncForwardClient("https://forward.test", **settings)


def snapshot(id_: str, state: str = "PROCESSED", **extra: Any) -> dict[str, Any]:
    payload = {
        "id": id_,
        "state": state,
        "createdAt": "2026-01-01T00:00:00.000Z",
        "isDraft": False,
        "processingTrigger": "COLLECTION",
        "advancedReachabilityState": "UNPROCESSED",
    }
    payload.setdefault("processedAt", "2026-01-01T00:00:00.000Z")
    payload.update(extra)
    return payload


def device_row(name: str, **extra: Any) -> dict[str, Any]:
    return {"name": name, "type": "SWITCH", "vendor": "CISCO", "platform": "unknown", **extra}


class TestNetworks:
    async def test_list_parses_networks(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/networks",
            json_response(
                [{"id": "101", "name": "Prod", "orgId": "7", "creator": "admin", "creatorId": "1"}]
            ),
        )
        async with make_client(recorder) as client:
            networks = await client.networks.list()

        assert networks[0].id == "101"
        assert networks[0].name == "Prod"
        assert networks[0].org_id == "7"

    async def test_get_reads_the_single_network_route(self, recorder: Recorder) -> None:
        """Forward after 26.10 has GET /networks/{id}; the list is not read."""
        recorder.add(
            "GET",
            "/api/networks/2",
            json_response(
                {"id": "2", "name": "b", "orgId": "7", "creator": "admin", "creatorId": "1"}
            ),
        )
        async with make_client(recorder) as client:
            assert (await client.networks.get("2")).name == "b"

        assert recorder.count("GET", "/api/networks") == 0

    async def test_get_falls_back_to_the_listing_on_older_forward(self, recorder: Recorder) -> None:
        """Forward 26.10 answers the single-network GET with a 405 HTML page."""
        recorder.add(
            "GET",
            "/api/networks/2",
            httpx.Response(405, text="<html><title>Error 405</title></html>"),
        )
        recorder.add(
            "GET",
            "/api/networks",
            json_response(
                [
                    {"id": "1", "name": "a", "orgId": "7", "creator": "admin", "creatorId": "1"},
                    {"id": "2", "name": "b", "orgId": "7", "creator": "admin", "creatorId": "1"},
                ]
            ),
        )
        async with make_client(recorder) as client:
            assert (await client.networks.get("2")).name == "b"

    async def test_get_missing_network_raises_on_older_forward(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/networks/999", httpx.Response(405, text="<html></html>"))
        recorder.add("GET", "/api/networks", json_response([]))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardNotFoundError, match="no network with id"):
                await client.networks.get("999")

    async def test_get_falls_back_when_the_route_is_not_served(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/networks/2",
            json_response({"message": "No endpoint GET /api/networks/2."}, 404),
        )
        recorder.add(
            "GET",
            "/api/networks",
            json_response(
                [{"id": "2", "name": "b", "orgId": "7", "creator": "admin", "creatorId": "1"}]
            ),
        )
        async with make_client(recorder) as client:
            assert (await client.networks.get("2")).name == "b"

    async def test_a_404_from_the_single_network_route_is_not_masked(
        self, recorder: Recorder
    ) -> None:
        recorder.add("GET", "/api/networks/999", json_response({"message": "not found"}, 404))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardNotFoundError):
                await client.networks.get("999")

        assert recorder.count("GET", "/api/networks") == 0

    async def test_create_sends_the_name_as_a_query_parameter(self, recorder: Recorder) -> None:
        """Forward's create endpoint takes a name in the query and no body."""
        recorder.add(
            "POST",
            "/api/networks",
            json_response(
                {"id": "5", "name": "New", "orgId": "7", "creator": "admin", "creatorId": "1"}
            ),
        )
        async with make_client(recorder) as client:
            network = await client.networks.create("New")

        assert network.id == "5"
        assert recorder.query_for()["name"] == ["New"]
        assert recorder.body_for() is None

    async def test_create_applies_a_note_as_a_follow_up_update(self, recorder: Recorder) -> None:
        """The create endpoint accepts no note, so it is set with a second call."""
        recorder.add(
            "POST",
            "/api/networks",
            json_response(
                {"id": "5", "name": "New", "orgId": "7", "creator": "admin", "creatorId": "1"}
            ),
        )
        recorder.add(
            "PATCH",
            "/api/networks/5",
            json_response(
                {
                    "id": "5",
                    "name": "New",
                    "orgId": "7",
                    "creator": "admin",
                    "creatorId": "1",
                    "note": "from the SDK",
                }
            ),
        )
        async with make_client(recorder) as client:
            network = await client.networks.create("New", note="from the SDK")

        assert network.note == "from the SDK"
        assert recorder.body_for() == {"note": "from the SDK"}

    async def test_create_workspace_scopes_to_the_given_devices(self, recorder: Recorder) -> None:
        """Without `devices`, a workspace forks every source in the parent network."""
        recorder.add(
            "POST",
            "/api/networks/101/workspaces",
            json_response(
                {
                    "id": "9",
                    "name": "Change window",
                    "orgId": "7",
                    "creator": "admin",
                    "creatorId": "1",
                    "parentId": "101",
                }
            ),
        )
        async with make_client(recorder) as client:
            workspace = await client.networks.create_workspace(
                "101",
                name="Change window",
                devices=["dc-core01"],
                omissions=["NQE_CHECKS"],
            )

        assert workspace.parent_id == "101"
        assert recorder.body_for() == {
            "name": "Change window",
            "devices": ["dc-core01"],
            "omissions": ["NQE_CHECKS"],
        }

    async def test_version(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/version", json_response({"version": "26.4.1", "build": "abc"}))
        async with make_client(recorder) as client:
            assert (await client.version())["version"] == "26.4.1"


class TestSnapshots:
    async def test_list_reads_the_snapshots_field(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"id": "101", "snapshots": [snapshot("9")]}))
        async with make_client(recorder) as client:
            snapshots = await client.snapshots.list()

        assert snapshots[0].id == "9"
        assert str(snapshots[0].state) == "PROCESSED"

    async def test_latest_processed_uses_the_listing(self, recorder: Recorder) -> None:
        """Forward's dedicated latestProcessed endpoint is deprecated."""
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "9"
        assert recorder.query_for()["state"] == ["PROCESSED"]
        assert recorder.paths == [SNAPSHOTS]

    async def test_latest_processed_does_not_trust_the_listing_order(
        self, recorder: Recorder
    ) -> None:
        """The listing's order is not documented, so the newest is chosen here.

        Taking the first row would pin a sync to an arbitrary processed
        snapshot, and nothing about the result would look wrong.
        """
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        snapshot("7", createdAt="2026-01-01T00:00:00.000Z"),
                        snapshot("9", createdAt="2026-03-01T00:00:00.000Z"),
                        snapshot("8", createdAt="2026-02-01T00:00:00.000Z"),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "9"

    async def test_latest_processed_is_newest_created_not_last_reprocessed(
        self, recorder: Recorder
    ) -> None:
        """Reprocessing moves ``processedAt`` of an old snapshot forward.

        Forward's own latest snapshot is the newest by creation, so a snapshot
        reprocessed after a newer one was created must not win.
        """
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        snapshot(
                            "1437282",
                            createdAt="2026-10-16T12:29:00.000Z",
                            processedAt="2026-10-16T12:40:00.000Z",
                        ),
                        snapshot(
                            "1436552",
                            createdAt="2026-10-15T19:08:00.000Z",
                            processedAt="2026-10-17T09:00:00.000Z",
                        ),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            assert await client.snapshots.latest_processed_id() == "1437282"

    async def test_latest_processed_skips_drafts_and_forks(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        snapshot("4", createdAt="2026-04-01T00:00:00.000Z", isDraft=True),
                        snapshot(
                            "3", createdAt="2026-03-01T00:00:00.000Z", processingTrigger="FORK"
                        ),
                        snapshot(
                            "5",
                            createdAt="2026-05-01T00:00:00.000Z",
                            processingTrigger="REPROCESS",
                            parentSnapshotId="2",
                        ),
                        snapshot(
                            "6",
                            createdAt="2026-06-01T00:00:00.000Z",
                            processingTrigger="COLLECTION",
                            parentSnapshotId="2",
                        ),
                        snapshot("2", createdAt="2026-02-01T00:00:00.000Z"),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            assert await client.snapshots.latest_processed_id() == "2"

    async def test_archived_flag_is_always_sent(self, recorder: Recorder) -> None:
        """The argument must reach the wire, not rely on a server default."""
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": []}))
        async with make_client(recorder) as client:
            await client.snapshots.list(include_archived=False)

        assert recorder.query_for()["includeArchived"] == ["false"]

    async def test_latest_processed_returns_none_when_empty(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": []}))
        async with make_client(recorder) as client:
            assert await client.snapshots.latest_processed() is None

    async def test_metrics_and_completeness(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/snapshots/9/metrics",
            json_response({"numCollectionFailureDevices": 0, "numProcessingFailureDevices": 0}),
        )
        async with make_client(recorder) as client:
            assert await client.snapshots.is_complete("9") is True

    async def test_completeness_detects_failures(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/snapshots/9/metrics",
            json_response({"numCollectionFailureDevices": 3}),
        )
        async with make_client(recorder) as client:
            assert await client.snapshots.is_complete("9") is False

    async def test_wait_until_processed_polls(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response({"snapshots": [snapshot("9", "PROCESSING")]}),
            json_response({"snapshots": [snapshot("9", "PROCESSED")]}),
        )
        async with make_client(recorder) as client:
            result = await client.snapshots.wait_until_processed("9")

        assert str(result.state) == "PROCESSED"
        assert recorder.count("GET", SNAPSHOTS) == 2

    async def test_wait_reports_a_failed_snapshot(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9", "FAILED")]}))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError, match="ended in state FAILED"):
                await client.snapshots.wait_until_processed("9")

    async def test_wait_times_out_without_cancelling_processing(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9", "PROCESSING")]}))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardTimeoutError, match="processing continues"):
                await client.snapshots.wait_until_processed("9", timeout=0)

    async def test_wait_on_unknown_snapshot_raises(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": []}))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardNotFoundError, match="not in network"):
                await client.snapshots.wait_until_processed("9")

    async def test_upload_sends_multipart_and_defaults_to_async(
        self, recorder: Recorder, tmp_path: Path
    ) -> None:
        archive = tmp_path / "snap.zip"
        archive.write_bytes(b"PK\x03\x04payload")
        recorder.add("POST", SNAPSHOTS, json_response(snapshot("12", "UNPROCESSED"), status=202))

        async with make_client(recorder) as client:
            info = await client.snapshots.upload(archive, note="nightly")

        assert info.id == "12"
        request = recorder.requests[0]
        assert request.headers["content-type"].startswith("multipart/form-data")
        body = request.content.decode("latin-1")
        assert "snap.zip" in body
        assert "nightly" in body
        # Forward calls this parameter "async"; true means it returns immediately.
        assert 'name="async"\r\n\r\ntrue' in body
        assert 'name="process"\r\n\r\ntrue' in body

    async def test_upload_reports_a_missing_file_before_sending(
        self, recorder: Recorder, tmp_path: Path
    ) -> None:
        async with make_client(recorder) as client:
            with pytest.raises(FileNotFoundError, match="not found"):
                await client.snapshots.upload(tmp_path / "absent.zip")

        assert recorder.requests == []

    async def test_latest_collected_skips_empty_snapshots(self, recorder: Recorder) -> None:
        """A processed snapshot can still hold no collected devices."""
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response({"snapshots": [snapshot("9"), snapshot("8")]}),
        )
        recorder.add(
            "POST",
            "/api/nqe",
            json_response({"snapshotId": "9", "items": [], "totalNumItems": 0}),
            json_response({"snapshotId": "9", "items": [{"name": "sw1"}], "totalNumItems": 1}),
        )
        async with make_client(recorder) as client:
            assert await client.snapshots.latest_collected_id() == "8"

        assert recorder.count("POST", "/api/nqe") == 2


class TestUpsertClassicDevices:
    async def test_upserts_then_reads_the_same_names_back(self, recorder: Recorder) -> None:
        """Forward's upsert answers with nothing worth reading, so this reads back."""
        recorder.add("POST", "/api/networks/101/classic-devices", httpx.Response(201))
        recorder.add(
            "POST",
            "/api/networks/101/classic-devices",
            json_response({"devices": [{"name": "sw1", "host": "10.0.0.1"}]}),
        )
        async with make_client(recorder) as client:
            devices = await client.devices.upsert_classic([{"name": "sw1", "host": "10.0.0.1"}])

        assert [d.name for d in devices] == ["sw1"]
        assert recorder.query_for(0)["action"] == ["putBatch"]
        assert recorder.body_for(0) == [{"name": "sw1", "host": "10.0.0.1"}]
        assert recorder.query_for(1)["action"] == ["getBatch"]
        assert recorder.body_for(1) == {"names": ["sw1"]}


class TestPredictedSnapshots:
    """Forward processes a snapshot for every Predict run, like any other.

    On a network using Predict the newest processed snapshot is very often a
    prediction rather than a state the network was ever in, so basing a change
    set on it predicts a change against a change.
    """

    def _snap(self, sid: str, trigger: str, minute: int) -> dict[str, Any]:
        return snapshot(
            sid,
            processingTrigger=trigger,
            createdAt=f"2026-01-01T00:{minute:02d}:00.000Z",
            processedAt=f"2026-01-01T00:{minute:02d}:00.000Z",
        )

    async def test_a_prediction_is_not_the_latest_processed(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        self._snap("predicted", "PREDICT", 20),
                        self._snap("real", "COLLECTION", 10),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "real"

    async def test_a_reprocessed_snapshot_still_counts(self, recorder: Recorder) -> None:
        """The reason the filter excludes PREDICT rather than requiring COLLECTION.

        Reprocessing is how a changed query or feature flag is picked up, and
        the result is real collected data. Requiring COLLECTION would skip it
        and select the previous collection, which during a rehearsal is the
        snapshot taken while the change was still applied.
        """
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        self._snap("reprocessed", "REPROCESS", 30),
                        self._snap("collected", "COLLECTION", 10),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "reprocessed"

    async def test_predictions_can_be_asked_for(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        {**self._snap("predicted", "PREDICT", 20), "parentSnapshotId": "real"},
                        self._snap("real", "COLLECTION", 10),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed(include_predicted=True)

        assert latest is not None and latest.id == "predicted"

    async def test_a_snapshot_with_an_unknown_trigger_is_kept(self, recorder: Recorder) -> None:
        """Forward 26.12 always names a trigger; one it cannot tell is not a prediction."""
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response({"snapshots": [snapshot("9", processingTrigger="UNKNOWN")]}),
        )
        async with make_client(recorder) as client:
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "9"

    async def test_list_can_exclude_triggers(self, recorder: Recorder) -> None:
        """The filter they asked for, and the limit interaction it forces.

        Forward does not filter by trigger, so the SDK does, and a server-side
        limit applied before the filter would return fewer than asked. The
        listing is therefore fetched unlimited and cut afterwards.
        """
        recorder.add(
            "GET",
            SNAPSHOTS,
            json_response(
                {
                    "snapshots": [
                        self._snap("p1", "PREDICT", 40),
                        self._snap("r1", "REPROCESS", 30),
                        self._snap("p2", "PREDICT", 20),
                        self._snap("c1", "COLLECTION", 10),
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            real = await client.snapshots.list(limit=1, exclude_triggers=["PREDICT"])

        assert [s.id for s in real] == ["r1"]
        assert "limit" not in recorder.query_for()

    async def test_the_two_answers_are_cached_apart(self, recorder: Recorder) -> None:
        for _ in range(2):
            recorder.add(
                "GET",
                SNAPSHOTS,
                json_response(
                    {
                        "snapshots": [
                            self._snap("predicted", "PREDICT", 20),
                            self._snap("real", "COLLECTION", 10),
                        ]
                    }
                ),
            )
        async with make_client(recorder, snapshot_cache_ttl="lifetime") as client:
            without = await client.snapshots.latest_processed()
            with_predicted = await client.snapshots.latest_processed(include_predicted=True)

        assert without is not None and without.id == "real"
        assert with_predicted is not None and with_predicted.id == "predicted"


class TestUnparseableResponses:
    async def test_a_bad_payload_raises_a_catchable_error(self, recorder: Recorder) -> None:
        """The path an integration actually hit, end to end through the client.

        A caller wrapping SDK calls in `except ForwardError` has to see this, or
        a sync dies with a pydantic traceback in a job log instead of a failure
        its own handling could classify.
        """
        recorder.add("GET", "/api/networks", json_response([{"id": "n1", "name": "Prod"}]))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardError) as caught:
                await client.networks.list()

        assert isinstance(caught.value, ForwardResponseError)
        assert caught.value.payload == {"id": "n1", "name": "Prod"}


class TestSnapshotResolutionCache:
    """Opt-in, because only the caller knows how long "latest" stays true.

    It exists for the rate limit rather than for latency: Forward's budget is
    per authenticated user, spent by every process holding those credentials,
    and exceeding it blocks the user rather than slowing them. A sync that
    resolves a snapshot once per slice across a thread pool spends a large share
    of that allowance on a question with one answer.

    Off by default because a stale snapshot is the worst kind of wrong. It does
    not fail, it returns real data from the wrong moment.
    """

    async def test_off_by_default(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        async with make_client(recorder) as client:
            await client.snapshots.latest_processed()
            await client.snapshots.latest_processed()

        assert recorder.count("GET", SNAPSHOTS) == 2

    async def test_reuses_a_resolution_within_the_ttl(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            first = await client.snapshots.latest_processed()
            second = await client.snapshots.latest_processed()
            counters = client.counters

        assert first is not None and second is not None
        assert first.id == second.id == "9"
        assert recorder.count("GET", SNAPSHOTS) == 1
        assert counters.cache_hits == 1

    async def test_a_network_with_no_snapshot_is_a_real_answer(self, recorder: Recorder) -> None:
        """Caching None matters: re-asking spends the budget the cache saves."""
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": []}))
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            assert await client.snapshots.latest_processed() is None
            assert await client.snapshots.latest_processed() is None

        assert recorder.count("GET", SNAPSHOTS) == 1

    async def test_different_networks_do_not_share_an_answer(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add(
            "GET",
            "/api/networks/202/snapshots",
            json_response({"snapshots": [snapshot("7")]}),
        )
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            first = await client.snapshots.latest_processed()
            second = await client.snapshots.latest_processed("202")

        assert first is not None and first.id == "9"
        assert second is not None and second.id == "7"

    async def test_a_different_scope_is_a_different_question(self, recorder: Recorder) -> None:
        """The collected probe depends on its scope, so the key must carry it."""
        for _ in range(2):
            recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
            recorder.add(
                "POST",
                "/api/nqe",
                json_response({"snapshotId": "9", "items": [{"n": "x"}], "totalNumItems": 1}),
            )
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            await client.snapshots.latest_collected_id(include_tags=["core"])
            await client.snapshots.latest_collected_id(include_tags=["edge"])

        assert recorder.count("POST", "/api/nqe") == 2

    async def test_expires_after_the_ttl(
        self, recorder: Recorder, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        now = [1000.0]
        monkeypatch.setattr("forward_sdk._async.services.snapshots.time.monotonic", lambda: now[0])
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        async with make_client(recorder, snapshot_cache_ttl=60) as client:
            await client.snapshots.latest_processed()
            now[0] += 61
            await client.snapshots.latest_processed()

        assert recorder.count("GET", SNAPSHOTS) == 2

    async def test_uploading_invalidates_it(self, recorder: Recorder, tmp_path: Path) -> None:
        """The upload is the event that makes a cached answer wrong."""
        archive = tmp_path / "snap.zip"
        archive.write_bytes(b"zip")
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add("POST", SNAPSHOTS, json_response(snapshot("10")))
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("10")]}))
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            before = await client.snapshots.latest_processed()
            await client.snapshots.upload([str(archive)])
            after = await client.snapshots.latest_processed()

        assert before is not None and before.id == "9"
        assert after is not None and after.id == "10"

    async def test_lifetime_never_expires(
        self, recorder: Recorder, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A run holding one point in time must not have it change underneath.

        A TTL is the wrong shape for that: expiring mid-run lets the next
        resolution return a newer snapshot, so the run straddles two moments
        with nothing raising and the data real on both sides. "lifetime" is the
        shape that matches the invariant a sync actually relies on, which is
        that it pinned one snapshot and snapshots are immutable.
        """
        now = [1000.0]
        monkeypatch.setattr("forward_sdk._async.services.snapshots.time.monotonic", lambda: now[0])
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        async with make_client(recorder, snapshot_cache_ttl="lifetime") as client:
            first = await client.snapshots.latest_processed()
            now[0] += 86_400
            second = await client.snapshots.latest_processed()

        assert first is not None and second is not None
        assert first.id == second.id == "9"
        assert recorder.count("GET", SNAPSHOTS) == 1

    async def test_lifetime_still_yields_to_an_upload(
        self, recorder: Recorder, tmp_path: Path
    ) -> None:
        """Never expiring is not the same as never being wrong.

        The client that uploaded a snapshot knows the answer changed, so
        "lifetime" means "until something makes it wrong", not "forever".
        """
        archive = tmp_path / "snap.zip"
        archive.write_bytes(b"zip")
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add("POST", SNAPSHOTS, json_response(snapshot("10")))
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("10")]}))
        async with make_client(recorder, snapshot_cache_ttl="lifetime") as client:
            await client.snapshots.latest_processed()
            await client.snapshots.upload([str(archive)])
            after = await client.snapshots.latest_processed()

        assert after is not None and after.id == "10"

    async def test_clear_cache_forces_a_fresh_resolution(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("11")]}))
        async with make_client(recorder, snapshot_cache_ttl=300) as client:
            await client.snapshots.latest_processed()
            client.snapshots.clear_cache()
            latest = await client.snapshots.latest_processed()

        assert latest is not None and latest.id == "11"


class TestSnapshotsContinued:
    async def test_latest_collected_applies_tag_scope(self, recorder: Recorder) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add(
            "POST",
            "/api/nqe",
            json_response({"snapshotId": "9", "items": [{"name": "x"}], "totalNumItems": 1}),
        )
        async with make_client(recorder) as client:
            await client.snapshots.latest_collected_id(include_tags=["core"])

        query = recorder.body_for()["query"]
        # NQE's membership operator is `in`, with the element on the left.
        assert '"core" in device.tagNames' in query

    async def test_latest_collected_reports_when_nothing_qualifies(
        self, recorder: Recorder
    ) -> None:
        recorder.add("GET", SNAPSHOTS, json_response({"snapshots": [snapshot("9")]}))
        recorder.add(
            "POST", "/api/nqe", json_response({"snapshotId": "9", "items": [], "totalNumItems": 0})
        )
        async with make_client(recorder) as client:
            with pytest.raises(ForwardNotFoundError, match="devices in scope"):
                await client.snapshots.latest_collected_id()

    async def test_export_streams_chunks(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/snapshots/9", httpx.Response(200, content=b"zipdata"))
        async with make_client(recorder) as client:
            chunks = [c async for c in client.snapshots.export("9", only="CONFIG")]

        assert b"".join(chunks) == b"zipdata"
        assert recorder.query_for()["only"] == ["CONFIG"]

    async def test_export_accepts_any_media_type(self, recorder: Recorder) -> None:
        """Forward answers 406 to `application/octet-stream` and `application/zip`
        on the export endpoint and serves `*/*`; the API description names no
        media type for it, so the SDK must not guess one."""
        recorder.add("GET", "/api/snapshots/9", httpx.Response(200, content=b"zipdata"))
        async with make_client(recorder) as client:
            _ = [c async for c in client.snapshots.export("9")]

        assert recorder.requests[0].headers["accept"] == "*/*"

    def test_export_subset_builder_accepts_any_media_type(self) -> None:
        # No client method reaches this operation yet; the builder is what it has.
        spec = ops.export_snapshot_subset(snapshot_id="9", body={"devices": ["a"]})
        assert spec.accept == "*/*"

    async def test_a_406_names_the_refused_accept_header(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/snapshots/9/files/x.bin", httpx.Response(406))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardError) as caught:
                await client.snapshots.file("9", "x.bin")

        message = str(caught.value)
        assert "406" in message and "Accept:" in message
        assert "no response body" not in message

    async def test_raw_file_reads_do_not_demand_text(self, recorder: Recorder) -> None:
        """A stored file is served under a type taken from its name, so a lone
        `text/plain` fails on anything that is not text."""
        recorder.add("GET", "/api/snapshots/9/files/x.json", httpx.Response(200, text="{}"))
        async with make_client(recorder) as client:
            await client.snapshots.file("9", "x.json")

        accept = recorder.requests[0].headers["accept"]
        assert accept.startswith("text/plain") and "*/*" in accept

    async def test_download_writes_a_file(self, recorder: Recorder, tmp_path: Path) -> None:
        recorder.add("GET", "/api/snapshots/9", httpx.Response(200, content=b"zipdata"))
        target = tmp_path / "snapshot.zip"
        async with make_client(recorder) as client:
            written = await client.snapshots.download("9", target)

        assert written.read_bytes() == b"zipdata"

    async def test_files_lists_raw_snapshot_files(self, recorder: Recorder) -> None:
        recorder.add(
            "GET", "/api/snapshots/9/files", json_response(["fw01,acl.txt", "fw01,arp.txt"])
        )
        async with make_client(recorder) as client:
            files = await client.snapshots.files("9")

        assert files == ["fw01,acl.txt", "fw01,arp.txt"]

    async def test_file_returns_its_content(self, recorder: Recorder) -> None:
        recorder.add(
            "GET", "/api/snapshots/9/files/fw01,acl.txt", httpx.Response(200, text="permit any")
        )
        async with make_client(recorder) as client:
            content = await client.snapshots.file("9", "fw01,acl.txt")

        assert content == "permit any"

    async def test_reprocess_invalidates_and_requests_processing_in_one_call(
        self, recorder: Recorder
    ) -> None:
        recorder.add(
            "POST",
            "/api/snapshots/9",
            json_response({"previousState": "PROCESSED", "state": "PROCESSING"}),
        )
        async with make_client(recorder) as client:
            change = await client.snapshots.reprocess("9")

        sent = recorder.requests[-1]
        assert sent.url.params["action"] == "invalidate"
        assert sent.url.params["reprocess"] == "true"
        assert change.previous_state == "PROCESSED"
        assert change.to_api() == {"previousState": "PROCESSED", "state": "PROCESSING"}

    async def test_invalidate_alone_does_not_request_processing(self, recorder: Recorder) -> None:
        recorder.add(
            "POST",
            "/api/snapshots/9",
            json_response({"previousState": "PROCESSED", "state": "UNPROCESSED"}),
        )
        async with make_client(recorder) as client:
            await client.snapshots.invalidate("9")

        sent = recorder.requests[-1]
        assert sent.url.params["action"] == "invalidate"
        assert "reprocess" not in sent.url.params

    async def test_reprocess_of_an_invalidated_snapshot_uses_the_reprocess_action(
        self, recorder: Recorder
    ) -> None:
        recorder.add(
            "POST",
            "/api/snapshots/9",
            json_response({"previousState": "UNPROCESSED", "state": "PROCESSING"}),
        )
        async with make_client(recorder) as client:
            await client.snapshots.reprocess("9", invalidate=False)

        assert recorder.requests[-1].url.params["action"] == "reprocess"

    async def test_reprocessing_is_not_retried(self, recorder: Recorder) -> None:
        """A POST that changes server state must not be repeated on a transient error."""
        recorder.add("POST", "/api/snapshots/9", error_response(503, "unavailable"))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardServerError):
                await client.snapshots.reprocess("9")

        assert recorder.count("POST", "/api/snapshots/9") == 1

    async def test_file_not_found_raises(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/snapshots/9/files/missing.txt", error_response(404, "not found"))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardNotFoundError):
                await client.snapshots.file("9", "missing.txt")

    async def test_exceptions_are_read_from_the_json_view(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/snapshots/9/exceptions",
            json_response(
                {
                    "exceptions": [
                        {
                            "stackTrace": "java.lang.IllegalStateException: bad token",
                            "occurrences": 2,
                            "exceptionType": "PARSING",
                            "devices": ["edge-01", "edge-02"],
                        },
                        {
                            "stackTrace": "java.lang.RuntimeException: gen",
                            "occurrences": 1,
                            "exceptionType": "SNAPSHOT_GENERATION",
                            "devices": [],
                        },
                    ]
                }
            ),
        )
        async with make_client(recorder) as client:
            found = await client.snapshots.exceptions("9")

        assert recorder.query_for()["view"] == ["json"]
        assert [(e.exception_type, e.occurrences) for e in found] == [
            ("PARSING", 2),
            ("SNAPSHOT_GENERATION", 1),
        ]
        assert found[0].devices == ["edge-01", "edge-02"]

    async def test_no_exceptions_is_an_empty_list(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/snapshots/9/exceptions", json_response({"exceptions": []}))
        async with make_client(recorder) as client:
            assert list(await client.snapshots.exceptions("9")) == []

    async def test_exceptions_text_is_the_plain_dump(self, recorder: Recorder) -> None:
        dump = "Device exceptions:\n\nedge-01\njava.lang.IllegalStateException\n\n"
        recorder.add("GET", "/api/snapshots/9/exceptions", httpx.Response(200, text=dump))
        async with make_client(recorder) as client:
            text = await client.snapshots.exceptions_text("9")

        assert text == dump
        assert "view" not in recorder.query_for()

    async def test_exceptions_need_debug_permission(self, recorder: Recorder) -> None:
        recorder.add("GET", "/api/snapshots/9/exceptions", error_response(403, "forbidden"))
        async with make_client(recorder) as client:
            with pytest.raises(ForwardPermissionError):
                await client.snapshots.exceptions("9")


class TestDevices:
    async def test_list_parses_devices(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            DEVICES,
            json_response([device_row("sw1", model="C9300")]),
        )
        async with make_client(recorder) as client:
            devices = await client.devices.list()

        assert devices[0].name == "sw1"
        assert str(devices[0].vendor) == "CISCO"

    async def test_optional_detail_must_be_requested(self, recorder: Recorder) -> None:
        """Tags and location are absent unless asked for; absence is not emptiness."""
        recorder.add("GET", DEVICES, json_response([device_row("sw1")]))
        async with make_client(recorder) as client:
            devices = await client.devices.list(with_=["tags", "locationId"])

        assert devices[0].tags is None
        assert recorder.query_for()["with"] == ["tags", "locationId"]

    async def test_filters_are_passed_through(self, recorder: Recorder) -> None:
        recorder.add("GET", DEVICES, json_response([]))
        async with make_client(recorder) as client:
            await client.devices.list(vendor="CISCO", model="C9300")

        query = recorder.query_for()
        assert query["vendor"] == ["CISCO"]
        assert query["model"] == ["C9300"]

    async def test_iter_pages_until_short_page(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            DEVICES,
            json_response([device_row("a"), device_row("b")]),
            json_response([device_row("c")]),
        )
        async with make_client(recorder) as client:
            names = [d.name async for d in client.devices.iter(page_size=2)]

        assert names == ["a", "b", "c"]
        assert recorder.query_for()["skip"] == ["2"]

    async def test_device_name_with_slash_is_quoted(self, recorder: Recorder) -> None:
        recorder.add(
            "GET", "/api/networks/101/devices/nyc%2Ffw01", json_response(device_row("nyc/fw01"))
        )
        async with make_client(recorder) as client:
            device = await client.devices.get("nyc/fw01")

        assert device.name == "nyc/fw01"

    async def test_file_returns_text(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/networks/101/devices/sw1/files/running-config",
            httpx.Response(200, text="hostname sw1\n"),
        )
        async with make_client(recorder) as client:
            content = await client.devices.file("sw1", "running-config")

        assert content == "hostname sw1\n"


class TestDeviceTags:
    async def test_list_tags_unwraps_forwards_envelope(self, recorder: Recorder) -> None:
        """Forward answers {"tags": [...]}; reading it as a list gave ["tags"].

        The earlier fixture was a bare list, the shape the parser believed,
        so the two agreed while both were wrong. This is the published shape.
        """
        recorder.add(
            "GET", "/api/networks/101/device-tags", json_response({"tags": [{"name": "core"}]})
        )
        async with make_client(recorder) as client:
            tags = await client.device_tags.list()

        assert tags == [{"name": "core"}]

    async def test_list_with_devices_uses_the_dispatch_parameter(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/networks/101/device-tags",
            json_response({"tags": [{"name": "core", "devices": ["sw1"]}]}),
        )
        async with make_client(recorder) as client:
            tags = await client.device_tags.list(with_devices=True)

        assert recorder.query_for()["with"] == ["devices"]
        assert tags[0]["devices"] == ["sw1"]

    async def test_add_tag_to_devices_sends_a_device_set(self, recorder: Recorder) -> None:
        """Forward wants {"devices": [...]}; a bare array is a 400."""
        recorder.add("POST", "/api/networks/101/device-tags/core", json_response({}))
        async with make_client(recorder) as client:
            await client.device_tags.add_to_devices("core", ["sw1", "sw2"])

        assert recorder.query_for()["action"] == ["addTo"]
        assert recorder.body_for() == {"devices": ["sw1", "sw2"]}

    async def test_remove_tag_from_devices_sends_a_device_set(self, recorder: Recorder) -> None:
        recorder.add("POST", "/api/networks/101/device-tags/core", json_response({}))
        async with make_client(recorder) as client:
            await client.device_tags.remove_from_devices("core", ["sw1"])

        assert recorder.query_for()["action"] == ["removeFrom"]
        assert recorder.body_for() == {"devices": ["sw1"]}
