# Generated from src/forward_sdk/_async/services/_base.py by scripts/unasync.py -- do not edit.
# Edit the async source and re-run: uv run python scripts/unasync.py

"""Shared plumbing for service objects."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

from forward_sdk._ops import RequestSpec
from forward_sdk.errors import ForwardConfigurationError, ForwardResponseError
from forward_sdk.nqe.query_ref import LATEST_PROCESSED

if TYPE_CHECKING:  # pragma: no cover
    from forward_sdk._sync.ports import TransportPort


_ANSWER_REQUIRED: ContextVar[bool] = ContextVar("forward_sdk_answer_required", default=False)


@contextmanager
def answers_required() -> Iterator[None]:
    """Within this block, a JSON read that is not answered raises.

    An empty body, ``null``, or an array where the operation gives an object (or
    the reverse) is otherwise read as an empty result, which a caller that
    reports "nothing changed" must not do.
    """
    token = _ANSWER_REQUIRED.set(True)
    try:
        yield
    finally:
        _ANSWER_REQUIRED.reset(token)


class Service:
    """Base for the grouped call surfaces hanging off a client."""

    def __init__(self, transport: TransportPort) -> None:
        self._transport = transport

    @property
    def _config(self) -> Any:
        return self._transport.config

    def _network(self, network_id: str | None) -> str:
        """Resolve a network id, falling back to the client's default."""
        resolved = network_id or self._config.network_id
        if not resolved:
            raise ForwardConfigurationError(
                "no network id: pass network_id, or set one on the client "
                "(ForwardClient(..., network_id=...) or FORWARD_NETWORK_ID)"
            )
        return str(resolved)

    def _snapshot(self, snapshot_id: str | None) -> str | None:
        """Resolve a snapshot id.

        ``None`` is meaningful: Forward interprets an omitted snapshot as the
        network's latest processed one, so it is passed through rather than
        resolved eagerly.
        """
        resolved = snapshot_id if snapshot_id is not None else self._config.snapshot_id
        if resolved in (None, "", LATEST_PROCESSED):
            return None
        return str(resolved)

    def _send_json(self, spec: RequestSpec) -> Any:
        response = self._transport.send(spec)
        payload = response.json() if response.content else None
        if _ANSWER_REQUIRED.get():
            expected = list if spec.operation.response_is_array else dict
            if not isinstance(payload, expected):
                raise ForwardResponseError(
                    f"{spec.operation.operation_id} was not answered: expected a JSON "
                    f"{'array' if expected is list else 'object'}"
                )
        return payload
