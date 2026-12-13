# Generated from tests/_async/test_nqe.py by scripts/unasync.py -- do not edit.
# Edit the async source and re-run: uv run python scripts/unasync.py

"""Running queries: the sync endpoint, background executions, diffs, streaming."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from forward_sdk._sync.client import ForwardClient
from forward_sdk.errors import (
    ForwardBadRequestError,
    ForwardConfigurationError,
    ForwardExecutionError,
    ForwardNqeQueryError,
    ForwardPaginationError,
    ForwardTimeoutError,
)
from forward_sdk.nqe import PageGuards, QueryRef
from tests.conftest import Recorder, json_response, ndjson_response

pytestmark = pytest.mark.anyio

EXECUTIONS = "/api/networks/101/nqe-executions"
STATUS = "/api/networks/101/nqe-executions/exec-1"
RESULT = "/api/networks/101/nqe-executions/exec-1/result"

COMPLETED = {"status": "COMPLETED", "outcome": "OK", "rowsProduced": 2}


def make_client(recorder: Recorder, **overrides: Any) -> ForwardClient:
    settings: dict[str, Any] = {
        "username": "key",
        "password": "secret",
        "rate_limit_rpm": None,
        "network_id": "101",
        "transport": recorder.transport,
    }
    settings.update(overrides)
    return ForwardClient("https://forward.test", **settings)


def page(rows: list[dict[str, Any]], total: int | None = None) -> httpx.Response:
    payload: dict[str, Any] = {
        "snapshotId": "9",
        "items": rows,
        "totalNumItems": len(rows) if total is None else total,
    }
    return json_response(payload)


class TestRun:
    def test_runs_inline_query(self, recorder: Recorder) -> None:
        recorder.add("POST", "/api/nqe", page([{"name": "sw1"}], total=1))
        with make_client(recorder) as client:
            result = client.nqe.run("foreach d in network.devices select {name: d.name}")

        assert result.total_num_items == 1
        assert result.items == [{"name": "sw1"}]
        body = recorder.body_for()
        assert body["query"].startswith("foreach")
        assert body["queryOptions"]["itemFormat"] == "JSON"
        assert recorder.query_for()["networkId"] == ["101"]

    def test_omits_snapshot_to_mean_latest_processed(self, recorder: Recorder) -> None:
        """Forward reads an absent snapshot as the network's latest processed one."""
        recorder.add("POST", "/api/nqe", page([]))
        with make_client(recorder) as client:
            client.nqe.run("q")

        assert "snapshotId" not in recorder.query_for()

    def test_explicit_snapshot_is_sent(self, recorder: Recorder) -> None:
        recorder.add("POST", "/api/nqe", page([]))
        with make_client(recorder) as client:
            client.nqe.run("q", snapshot_id="555")

        assert recorder.query_for()["snapshotId"] == ["555"]

    def test_latest_processed_sentinel_omits_the_parameter(self, recorder: Recorder) -> None:
        recorder.add("POST", "/api/nqe", page([]))
        with make_client(recorder) as client:
            client.nqe.run("q", snapshot_id="latestProcessed")

        assert "snapshotId" not in recorder.query_for()

    def test_missing_network_is_a_configuration_error(self, recorder: Recorder) -> None:
        with make_client(recorder, network_id=None) as client:
            with pytest.raises(ForwardConfigurationError, match="no network id"):
                client.nqe.run("q")

    def test_query_errors_carry_source_positions(self, recorder: Recorder) -> None:
        recorder.add(
            "POST",
            "/api/nqe",
            httpx.Response(
                400,
                json={
                    "httpMethod": "POST",
                    "apiUrl": "/api/nqe",
                    "message": "compilation failed",
                    "errors": [{"message": "unknown field 'nmae'"}],
                    "snapshotId": "1",
                },
            ),
        )
        with make_client(recorder) as client:
            with pytest.raises(ForwardNqeQueryError) as caught:
                client.nqe.run("foreach d in x select {n: d.nmae}")

        assert caught.value.query_errors[0].message == "unknown field 'nmae'"


class TestExecute:
    def test_starts_execution_and_returns_handle(self, recorder: Recorder) -> None:
        recorder.add(
            "POST", EXECUTIONS, json_response({"executionKey": "exec-1", "status": "SUBMITTED"})
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute(QueryRef.by_id("FQ_abc"))

        assert execution.key == "exec-1"
        assert execution.last_status == "SUBMITTED"
        assert recorder.body_for() == {"queryId": "FQ_abc"}

    def test_missing_execution_key_is_an_error(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"status": "SUBMITTED"}))
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError, match="no execution key"):
                client.nqe.execute("q")

    def test_wait_polls_until_complete(self, recorder: Recorder, no_sleep: list[float]) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "SUBMITTED"}),
            json_response({"status": "EXECUTING"}),
            json_response(COMPLETED),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            status = execution.wait()

        assert str(status.outcome) == "OK"
        assert recorder.count("GET", STATUS) == 3
        assert execution.rows_produced == 2

    def test_wait_backs_off_between_polls(self, recorder: Recorder, no_sleep: list[float]) -> None:
        """Polling starts fast for short queries, then eases off."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            *[json_response({"status": "EXECUTING"})] * 5,
            json_response(COMPLETED),
        )
        with make_client(recorder) as client:
            (client.nqe.execute("q")).wait(poll_interval=5.0)

        assert no_sleep[0] < no_sleep[-1]
        assert max(no_sleep) <= 5.0

    def test_failed_execution_reports_the_outcome(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response(
                {
                    "status": "COMPLETED",
                    "outcome": "TIMED_OUT",
                    "error": {"message": "query exceeded its time budget"},
                }
            ),
        )
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError) as caught:
                (client.nqe.execute("q")).wait()

        assert caught.value.outcome == "TIMED_OUT"
        assert "time budget" in str(caught.value)

    def test_failed_execution_carries_outcome_detail_and_attempts(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        error = {"message": "boom", "diagnostics": []}
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "COMPLETED", "outcome": "SYSTEM_ERROR", "error": error}),
        )
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError) as caught:
                client.nqe.query("q")

        assert caught.value.outcome == "SYSTEM_ERROR"
        assert caught.value.detail == error
        assert caught.value.attempts == 1

    def test_outcome_retries_resubmit_a_system_error(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add(
            "POST",
            EXECUTIONS,
            json_response({"executionKey": "exec-1"}),
            json_response({"executionKey": "exec-2"}),
        )
        recorder.add(
            "GET", STATUS, json_response({"status": "COMPLETED", "outcome": "SYSTEM_ERROR"})
        )
        recorder.add("GET", "/api/networks/101/nqe-executions/exec-2", json_response(COMPLETED))
        recorder.add(
            "GET",
            "/api/networks/101/nqe-executions/exec-2/result",
            json_response({"snapshotId": "9", "items": [{"a": 1}], "totalNumItems": 1}),
        )
        with make_client(recorder) as client:
            rows = client.nqe.query("q", outcome_retries=2)

        assert rows == [{"a": 1}]
        assert recorder.count("POST", EXECUTIONS) == 2

    def test_outcome_retries_are_off_by_default(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET", STATUS, json_response({"status": "COMPLETED", "outcome": "SYSTEM_ERROR"})
        )
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError):
                client.nqe.query("q")
        assert recorder.count("POST", EXECUTIONS) == 1

    def test_outcome_retries_never_resubmit_a_user_error(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "COMPLETED", "outcome": "USER_ERROR"}))
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError):
                client.nqe.query("q", outcome_retries=3, retry_outcomes={"SYSTEM_ERROR"})
        assert recorder.count("POST", EXECUTIONS) == 1

    def test_outcome_retries_stop_at_the_limit(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "COMPLETED", "outcome": "TIMED_OUT"}))
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError) as caught:
                client.nqe.query("q", outcome_retries=2, retry_outcomes={"TIMED_OUT"})

        assert caught.value.attempts == 3
        assert recorder.count("POST", EXECUTIONS) == 3

    def test_outcome_retries_validate_their_arguments(self, recorder: Recorder) -> None:
        with make_client(recorder) as client:
            with pytest.raises(ForwardConfigurationError):
                client.nqe.query("q", outcome_retries=-1)
            with pytest.raises(ForwardConfigurationError):
                client.nqe.query("q", outcome_retries=1, retry_outcomes="SYSTEM_ERROR")

    def test_outcome_retries_back_off(self, recorder: Recorder, no_sleep: list[float]) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET", STATUS, json_response({"status": "COMPLETED", "outcome": "SYSTEM_ERROR"})
        )
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError):
                client.nqe.query("q", outcome_retries=2, retry_delay=3.0)
        assert [d for d in no_sleep if d >= 3.0] == [3.0, 6.0]

    def test_outcome_retries_skip_a_compile_error(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"message": "bad query"}, status=400))
        with make_client(recorder) as client:
            with pytest.raises(ForwardBadRequestError):
                client.nqe.query("q", outcome_retries=2)
        assert recorder.count("POST", EXECUTIONS) == 1

    def test_wait_skips_polling_when_already_finished(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """A short query can finish in the response that started it."""
        recorder.add(
            "POST",
            EXECUTIONS,
            json_response({"executionKey": "exec-1", **COMPLETED}),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            status = execution.wait()

        assert str(status.outcome) == "OK"
        assert recorder.count("GET", STATUS) == 0
        assert no_sleep == []

    def test_wait_honours_retry_after_while_polling(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """Forward's pacing request wins over the client's own schedule."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "EXECUTING"}, headers={"Retry-After": "12"}),
            json_response(COMPLETED),
        )
        with make_client(recorder) as client:
            (client.nqe.execute("q")).wait()

        assert no_sleep == [12.0]

    def test_wait_stops_at_the_budget_forward_allows(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """Past Forward's own budget the execution can only end in a timeout."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "EXECUTING", "timeoutMinutes": 0}),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            with pytest.raises(ForwardTimeoutError, match="budget Forward"):
                # A local timeout far beyond Forward's own budget.
                execution.wait(timeout=100_000)

    def test_server_budget_is_read_from_the_status(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "EXECUTING", "timeoutMinutes": 30}))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            assert execution.server_deadline is None  # not yet known
            execution.status()
            assert execution.server_deadline is not None

    def test_execution_reports_forward_progress(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "EXECUTING", "millisExecuting": 4200, "rowsProduced": 17}),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            execution.status()

        assert execution.millis_executing == 4200
        assert execution.rows_produced == 17
        assert execution.is_finished is False

    def test_wait_timeout_leaves_execution_running(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "EXECUTING"}))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            with pytest.raises(ForwardTimeoutError, match="still running"):
                execution.wait(timeout=0)


class TestResults:
    def test_rows_pages_until_total_reached(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add(
            "GET",
            RESULT,
            page([{"n": 1}, {"n": 2}], total=3),
            page([{"n": 3}], total=3),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            rows = [row for row in execution.rows(page_size=2)]

        assert rows == [{"n": 1}, {"n": 2}, {"n": 3}]
        assert recorder.query_for()["offset"] == ["2"]

    def test_rows_are_passed_through_unaltered(self, recorder: Recorder) -> None:
        """A row whose only key is 'fields' is a row, not an envelope.

        Both plugins this SDK replaces stripped a ``fields`` wrapper, and the
        SDK copied them. Forward's serializer names its internal field ``fields``
        but writes the row's own entries at the top level, so no envelope is ever
        sent. Stripping one silently rewrote the result of
        ``select {fields: {...}}``, dropping a level and a key name, and it was
        unrecoverable because the row and the supposed envelope are identical on
        the wire.
        """
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([{"fields": {"inner": 1}}], total=1))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            rows = [row for row in execution.rows(page_size=10)]

        assert rows == [{"fields": {"inner": 1}}]

    def test_one_page_and_every_row_agree_on_shape(self, recorder: Recorder) -> None:
        """The bounded-page path and the iterate-everything path must match.

        A caller who asks for one page rather than every row should not get a
        different row shape for it.
        """
        row = {"fields": {"inner": 1}, "n": 2}
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([row], total=1))
        recorder.add("GET", RESULT, page([row], total=1))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            paged = (execution.result_page(offset=0, limit=1)).items
            iterated = [r for r in execution.rows(page_size=10)]

        assert paged == iterated == [row]

    def test_rows_stop_on_short_page_without_a_total(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([{"n": 1}]))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            rows = [row for row in execution.rows(page_size=10)]

        assert rows == [{"n": 1}]
        assert recorder.count("GET", RESULT) == 1

    def test_non_advancing_paging_is_caught(self, recorder: Recorder) -> None:
        """A server ignoring the offset would otherwise loop forever."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([{"n": 1}, {"n": 2}], total=1000))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            with pytest.raises(ForwardPaginationError, match="not advancing"):
                for _ in execution.rows(page_size=2, guards=PageGuards(repeat_limit=3)):
                    pass

    def test_row_ceiling_is_enforced(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add(
            "GET",
            RESULT,
            page([{"n": 1}, {"n": 2}], total=1000),
            page([{"n": 3}, {"n": 4}], total=1000),
        )
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            with pytest.raises(ForwardPaginationError, match="row limit"):
                for _ in execution.rows(page_size=2, guards=PageGuards(max_rows=3)):
                    pass

    def test_stream_reads_ndjson(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, ndjson_response([{"n": 1}, {"n": 2}]))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            rows = [row for row in execution.stream()]

        assert rows == [{"n": 1}, {"n": 2}]
        request = recorder.requests[-1]
        assert "ndjson" in request.headers["accept"]
        assert "limit" not in request.url.params

    def test_stream_falls_back_to_json_document(self, recorder: Recorder) -> None:
        """An older deployment may answer the stream request with plain JSON."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([{"n": 1}], total=1))
        with make_client(recorder) as client:
            execution = client.nqe.execute("q")
            rows = [row for row in execution.stream()]

        assert rows == [{"n": 1}]

    def test_query_helper_runs_waits_and_collects(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, page([{"n": 1}], total=1))
        with make_client(recorder) as client:
            rows = client.nqe.query(QueryRef.by_id("FQ_abc"))

        assert rows == [{"n": 1}]
        assert client.counters.nqe_rows == 1

    def test_query_helper_can_stream(self, recorder: Recorder) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response(COMPLETED))
        recorder.add("GET", RESULT, ndjson_response([{"n": 1}]))
        with make_client(recorder) as client:
            rows = client.nqe.query("q", stream=True)

        assert rows == [{"n": 1}]


class TestTelemetry:
    def test_client_retains_a_record_of_each_execution(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """A sync collects telemetry at the end, long after the handles are gone."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response({"status": "EXECUTING"}),
            json_response({**COMPLETED, "millisExecuting": 250}),
        )
        recorder.add("GET", RESULT, page([{"n": 1}], total=1))

        with make_client(recorder) as client:
            client.nqe.query("foreach d in network.devices select {n: d.name}")
            reports = client.nqe.execution_reports()

        assert len(reports) == 1
        report = reports[0]
        assert report.execution_key == "exec-1"
        assert report.network_id == "101"
        assert report.terminal_reason == "OK"
        assert report.rows_produced == 2
        assert report.millis_executing == 250
        assert report.poll_count == 2
        assert report.poll_sleep_seconds > 0
        assert report.timeout_minutes is None
        assert "inline query" in (report.query or "")
        assert set(report.as_dict()) >= {"execution_key", "terminal_reason"}

    def test_report_records_the_budget_and_the_pacing_forward_asked_for(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """Both explain a slow run, and both go into a support bundle."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add(
            "GET",
            STATUS,
            json_response(
                {"status": "EXECUTING", "timeoutMinutes": 30},
                headers={"Retry-After": "8"},
            ),
            json_response({**COMPLETED, "timeoutMinutes": 30}),
        )
        with make_client(recorder) as client:
            (client.nqe.execute("q")).wait()
            report = client.nqe.execution_reports()[0]

        assert report.timeout_minutes == 30
        assert report.retry_after_seconds == 8.0

    def test_a_failed_execution_is_recorded_with_its_reason(
        self, recorder: Recorder, no_sleep: list[float]
    ) -> None:
        """Telemetry is most wanted on the failure path, so it must be there."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "COMPLETED", "outcome": "TIMED_OUT"}))
        with make_client(recorder) as client:
            with pytest.raises(ForwardExecutionError):
                client.nqe.query("q")
            reports = client.nqe.execution_reports()

        assert [r.terminal_reason for r in reports] == ["TIMED_OUT"]

    def test_client_timeout_is_recorded(self, recorder: Recorder, no_sleep: list[float]) -> None:
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        recorder.add("GET", STATUS, json_response({"status": "EXECUTING"}))
        with make_client(recorder) as client:
            with pytest.raises(ForwardTimeoutError):
                (client.nqe.execute("q")).wait(timeout=0)
            reports = client.nqe.execution_reports()

        assert [r.terminal_reason for r in reports] == ["CLIENT_TIMEOUT"]


class TestDiff:
    def test_diff_pages_entries(self, recorder: Recorder) -> None:
        recorder.add(
            "POST",
            "/api/nqe-diffs/100/101",
            json_response({"rows": [{"type": "ADDED"}], "totalNumRows": 1}),
        )
        with make_client(recorder) as client:
            entries = client.nqe.diff(QueryRef.by_id("FQ_abc"), before="100", after="101")

        assert len(entries) == 1
        assert str(entries[0].type) == "ADDED"
        assert recorder.body_for()["queryId"] == "FQ_abc"

    def test_diff_calls_and_pages_are_counted_apart_from_queries(self, recorder: Recorder) -> None:
        """A release gate reads these separately; they are different workloads."""
        recorder.add(
            "POST",
            "/api/nqe-diffs/100/101",
            json_response({"rows": [{"type": "ADDED"}], "totalNumRows": 1}),
        )
        with make_client(recorder) as client:
            client.nqe.diff(QueryRef.by_id("FQ_abc"), before="100", after="101")
            counters = client.counters

        assert counters.nqe_diff_calls == 1
        assert counters.nqe_diff_pages == 1
        assert counters.nqe_pages == 0

    def test_execute_accepts_parameters_and_sort_keys(self, recorder: Recorder) -> None:
        """Matching run(), for callers not building a QueryRef up front."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        with make_client(recorder) as client:
            client.nqe.execute(
                QueryRef.by_id("FQ_abc"), parameters={"site": "nyc"}, sort_keys=["name"]
            )

        body = recorder.body_for()
        assert body["parameters"] == {"site": "nyc"}
        assert body["sortKeys"] == [{"columnName": "name", "order": "ASC"}]

    def test_diff_page_fetches_one_page_only(self, recorder: Recorder) -> None:
        """A diff preview should cost one page, not the whole diff.

        Page guards cannot stand in for this: a page ceiling raises rather than
        stopping, which is right for a ceiling and wrong for a limit.
        """
        recorder.add(
            "POST",
            "/api/nqe-diffs/100/101",
            json_response({"rows": [{"type": "ADDED"}], "totalNumRows": 500}),
        )
        with make_client(recorder) as client:
            result = client.nqe.diff_page(
                QueryRef.by_id("FQ_abc"), before="100", after="101", limit=1
            )
            counters = client.counters

        assert len(result.rows or []) == 1
        assert result.total_num_rows == 500
        assert recorder.count("POST", "/api/nqe-diffs/100/101") == 1
        assert counters.nqe_diff_pages == 1

    def test_diff_page_honours_offset_and_limit(self, recorder: Recorder) -> None:
        recorder.add(
            "POST",
            "/api/nqe-diffs/100/101",
            json_response({"rows": [], "totalNumRows": 500}),
        )
        with make_client(recorder) as client:
            client.nqe.diff_page(
                QueryRef.by_id("FQ_abc"), before="100", after="101", offset=50, limit=25
            )

        options = recorder.body_for()["options"]
        assert options["offset"] == 50
        assert options["limit"] == 25

    def test_diff_page_rejects_inline_source(self, recorder: Recorder) -> None:
        """The same rule as diff(): Forward cannot diff source it has not seen."""
        with make_client(recorder) as client:
            with pytest.raises(ForwardConfigurationError, match="committed query"):
                client.nqe.diff_page("foreach d in x select {}", before="1", after="2")

    def test_diff_rejects_inline_source(self, recorder: Recorder) -> None:
        """Forward cannot diff query source it has never seen."""
        with make_client(recorder) as client:
            with pytest.raises(ForwardConfigurationError, match="committed query"):
                client.nqe.diff("foreach d in x select {}", before="100", after="101")


class TestLibrary:
    def test_lists_queries(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/nqe/queries",
            json_response(
                [{"queryId": "FQ_1", "path": "/L2/Mtu", "repository": "ORG", "intent": "Check MTU"}]
            ),
        )
        with make_client(recorder) as client:
            queries = client.nqe.queries(directory="/L2")

        assert queries[0].query_id == "FQ_1"
        assert recorder.query_for()["dir"] == ["/L2"]

    def test_path_is_resolved_before_running(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/nqe/repos/org/commits/head/queries",
            json_response({"queries": [{"queryId": "FQ_9", "path": "/NetBox/Devices"}]}),
        )
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        with make_client(recorder) as client:
            client.nqe.execute(QueryRef.by_path("/NetBox/Devices"))

        assert recorder.body_for() == {"queryId": "FQ_9"}

    def test_resolving_a_path_keeps_the_commit_pin(self, recorder: Recorder) -> None:
        """Forward nests the commit as lastCommit.id.

        Reading only the flat key loses the pin on every path resolution, so the
        query runs against whatever is at head. Nothing fails; the run just
        quietly answers a different question.
        """
        commit = "84f84b0c0a0a1805ddff0ca5451c2c55c58605e5"
        recorder.add(
            "GET",
            "/api/nqe/repos/org/commits/head/queries",
            json_response(
                {
                    "queries": [
                        {
                            "queryId": "FQ_9",
                            "path": "/NetBox/Devices",
                            "lastCommit": {"id": commit},
                        }
                    ]
                }
            ),
        )
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        with make_client(recorder) as client:
            client.nqe.execute(QueryRef.by_path("/NetBox/Devices"))

        assert recorder.body_for() == {"queryId": "FQ_9", "commitId": commit}

    def test_unknown_path_is_reported_clearly(self, recorder: Recorder) -> None:
        recorder.add(
            "GET", "/api/nqe/repos/org/commits/head/queries", json_response({"queries": []})
        )
        with make_client(recorder) as client:
            with pytest.raises(Exception, match="no query at"):
                client.nqe.execute(QueryRef.by_path("/Missing"))

    def test_query_index_is_cached_across_resolutions(self, recorder: Recorder) -> None:
        recorder.add(
            "GET",
            "/api/nqe/repos/org/commits/head/queries",
            json_response(
                {"queries": [{"queryId": "FQ_9", "path": "/A"}, {"queryId": "FQ_8", "path": "/B"}]}
            ),
        )
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        with make_client(recorder) as client:
            client.nqe.execute(QueryRef.by_path("/A"))
            client.nqe.execute(QueryRef.by_path("/B"))

        assert recorder.count("GET", "/api/nqe/repos/org/commits/head/queries") == 1
        assert client.counters.cache_hits == 1

    def test_abbreviated_commit_id_is_refused(self, recorder: Recorder) -> None:
        """Pinning to a short hash must fail loudly, not quietly run at head.

        Silently dropping the pin would answer a different question and report
        success, which is what pinning exists to prevent.
        """
        with make_client(recorder) as client:
            with pytest.raises(ForwardConfigurationError, match="abbreviated"):
                client.nqe.execute(QueryRef.by_id("FQ_abc", commit_id="84f84b0"))

        assert recorder.requests == []

    def test_head_commit_id_is_dropped_silently(self, recorder: Recorder) -> None:
        """`head` is not a hash; omitting the field means the same thing."""
        recorder.add("POST", EXECUTIONS, json_response({"executionKey": "exec-1"}))
        with make_client(recorder) as client:
            client.nqe.execute(QueryRef.by_id("FQ_abc", commit_id="head"))

        assert "commitId" not in recorder.body_for()
