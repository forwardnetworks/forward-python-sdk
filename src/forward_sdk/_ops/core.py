"""Request builders for versions, networks, snapshots, devices and device tags."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from forward_sdk._ops import FileUpload, RequestSpec, op, spec_for

# The API description names no media type for the export, so there is nothing to
# match. One Forward build (reported by ATOS) answered 406 to
# `application/octet-stream` and to `application/zip` on the export and served
# `*/*`, so exports ask for anything. The raw file reads are served under a type
# taken from the file's name and used to ask for `text/plain` first with only JSON
# as the alternative; they now accept anything too, as a precaution for the same
# reason. That was not seen to fail.
BINARY_ACCEPT = "*/*"
TEXT_ACCEPT = "text/plain, */*;q=0.5"


@op("getApiVersion")
def api_version() -> RequestSpec:
    return spec_for("getApiVersion")


# --- networks ---------------------------------------------------------------


@op("getNetworks")
def list_networks() -> RequestSpec:
    return spec_for("getNetworks")


@op("getNetwork")
def get_network(*, network_id: str) -> RequestSpec:
    """Forward after 26.10 only; older Forward answers 405."""
    return spec_for("getNetwork", path_params={"networkId": network_id})


@op("createNetwork")
def create_network(*, name: str) -> RequestSpec:
    """Create a network.

    Forward takes the name as a query parameter here and accepts no body; set a
    note afterwards with :func:`update_network`.
    """
    return spec_for("createNetwork", query={"name": name}, idempotent=False)


@op("updateNetwork")
def update_network(*, network_id: str, changes: Mapping[str, Any]) -> RequestSpec:
    return spec_for("updateNetwork", path_params={"networkId": network_id}, json=dict(changes))


@op("deleteNetwork")
def delete_network(*, network_id: str) -> RequestSpec:
    return spec_for("deleteNetwork", path_params={"networkId": network_id})


@op("createWorkspaceNetwork")
def create_workspace(
    *,
    network_id: str,
    name: str | None = None,
    retention_days: int | None = None,
    devices: Sequence[str] | None = None,
    cloud_accounts: Sequence[str] | None = None,
    vcenters: Sequence[str] | None = None,
    omissions: Sequence[str] | None = None,
) -> RequestSpec:
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if retention_days is not None:
        body["retentionDays"] = retention_days
    if devices is not None:
        body["devices"] = list(devices)
    if cloud_accounts is not None:
        body["cloudAccounts"] = list(cloud_accounts)
    if vcenters is not None:
        body["vcenters"] = list(vcenters)
    if omissions is not None:
        body["omissions"] = list(omissions)
    return spec_for(
        "createWorkspaceNetwork",
        path_params={"networkId": network_id},
        json=body or None,
        idempotent=False,
    )


# --- snapshots --------------------------------------------------------------


@op("listNetworkSnapshots")
def list_snapshots(
    *,
    network_id: str,
    state: str | Sequence[str] | None = None,
    limit: int | None = None,
    include_archived: bool = False,
    include_predicted: bool = False,
    **filters: Any,
) -> RequestSpec:
    """List a network's snapshots, newest first."""
    query: dict[str, Any] = {
        "state": state,
        "limit": limit,
        # Sent even when false, so the argument asserts something rather than
        # deferring to a server default that could change.
        "includeArchived": bool(include_archived),
        # Forward 26.11 hides predicted snapshots unless asked; older Forward
        # ignores the parameter and lists them anyway.
        "includePredicted": bool(include_predicted),
    }
    query.update(filters)
    return spec_for("listNetworkSnapshots", path_params={"networkId": network_id}, query=query)


@op("getLatestProcessedSnapshot")
def latest_processed_snapshot(*, network_id: str) -> RequestSpec:
    """Deprecated by Forward; prefer listing snapshots filtered by state."""
    return spec_for("getLatestProcessedSnapshot", path_params={"networkId": network_id})


@op("getSnapshot")
def get_snapshot(*, snapshot_id: str) -> RequestSpec:
    return spec_for("getSnapshot", path_params={"snapshotId": snapshot_id})


@op("getSnapshotMetrics")
def snapshot_metrics(*, snapshot_id: str) -> RequestSpec:
    return spec_for("getSnapshotMetrics", path_params={"snapshotId": snapshot_id})


@op("deleteSnapshot")
def delete_snapshot(*, snapshot_id: str) -> RequestSpec:
    return spec_for("deleteSnapshot", path_params={"snapshotId": snapshot_id})


@op("computeAdvancedReachability")
def compute_advanced_reachability(*, snapshot_id: str) -> RequestSpec:
    return spec_for(
        "computeAdvancedReachability",
        path_params={"snapshotId": snapshot_id},
        idempotent=True,
    )


@op("invalidateSnapshot")
def invalidate_snapshot(*, snapshot_id: str, reprocess: bool | None = None) -> RequestSpec:
    """Discard a snapshot's model; with ``reprocess``, rebuild it at once."""
    return spec_for(
        "invalidateSnapshot",
        path_params={"snapshotId": snapshot_id},
        query={"reprocess": reprocess},
    )


@op("reprocessSnapshot")
def reprocess_snapshot(*, snapshot_id: str) -> RequestSpec:
    """Rebuild a snapshot that was already invalidated."""
    return spec_for("reprocessSnapshot", path_params={"snapshotId": snapshot_id})


@op("getSnapshotFiles")
def list_snapshot_files(*, snapshot_id: str) -> RequestSpec:
    """List every raw file Forward stored for a snapshot.

    Unlike a device's own files, these need not belong to one -- a cloud
    provider's metadata for an object no device represents, for instance.
    """
    return spec_for("getSnapshotFiles", path_params={"snapshotId": snapshot_id})


@op("getSnapshotFileContent")
def get_snapshot_file(*, snapshot_id: str, file_name: str) -> RequestSpec:
    """Fetch one raw file stored for a snapshot."""
    return spec_for(
        "getSnapshotFileContent",
        path_params={"snapshotId": snapshot_id, "fileName": file_name},
        accept=TEXT_ACCEPT,
    )


@op("getSnapshotFileExcerpts")
def get_snapshot_file_excerpts(*, snapshot_id: str, file_name: str, lines: str) -> RequestSpec:
    """Read line ranges of one raw file; ``lines`` is ``"0-9,40-49"``."""
    return spec_for(
        "getSnapshotFileExcerpts",
        path_params={"snapshotId": snapshot_id, "fileName": file_name},
        query={"lines": lines},
    )


@op("postSnapshotFileExcerpts")
def post_snapshot_file_excerpts(
    *, snapshot_id: str, file_name: str, ranges: Sequence[tuple[int, int]]
) -> RequestSpec:
    """The same read with the ranges in the body, for a list too long for a URL."""
    return spec_for(
        "postSnapshotFileExcerpts",
        path_params={"snapshotId": snapshot_id, "fileName": file_name},
        json=[{"start": start, "end": end} for start, end in ranges],
    )


@op("searchSnapshotFile")
def search_snapshot_file(*, snapshot_id: str, file_name: str, query: str) -> RequestSpec:
    """Line indexes of a raw file that contain ``query``."""
    return spec_for(
        "searchSnapshotFile",
        path_params={"snapshotId": snapshot_id, "fileName": file_name},
        query={"q": query},
    )


@op("getSnapshotExceptions")
def list_snapshot_exceptions(*, snapshot_id: str) -> RequestSpec:
    """Exceptions raised while processing a snapshot, grouped by stack trace."""
    return spec_for("getSnapshotExceptions", path_params={"snapshotId": snapshot_id})


@op("getSnapshotExceptionsText")
def get_snapshot_exceptions_text(*, snapshot_id: str) -> RequestSpec:
    """The same exceptions as one plain-text dump of stack traces."""
    return spec_for(
        "getSnapshotExceptionsText",
        path_params={"snapshotId": snapshot_id},
        accept=TEXT_ACCEPT,
    )


@op("exportSnapshot")
def export_snapshot(*, snapshot_id: str, only: str | None = None) -> RequestSpec:
    """Download a snapshot as a zip archive."""
    return spec_for(
        "exportSnapshot",
        path_params={"snapshotId": snapshot_id},
        query={"only": only},
        accept=BINARY_ACCEPT,
        stream=True,
    )


@op("exportSnapshotSubset")
def export_snapshot_subset(
    *, snapshot_id: str, body: Mapping[str, Any], only: str | None = None
) -> RequestSpec:
    return spec_for(
        "exportSnapshotSubset",
        path_params={"snapshotId": snapshot_id},
        query={"only": only},
        json=dict(body),
        accept=BINARY_ACCEPT,
        stream=True,
        idempotent=True,
    )


@op("createSnapshot")
def upload_snapshot(
    *,
    network_id: str,
    files: Sequence[Path],
    note: str | None = None,
    process: bool = True,
    wait: bool = False,
    on_bytes: Callable[[int], None] | None = None,
) -> RequestSpec:
    """Upload one or more snapshot archives.

    Several files are merged into one snapshot, so they must not describe the
    same device. Uploading is asynchronous by default: Forward answers 202 with
    the new snapshot's identity while unpacking continues.

    The archives are streamed from disk when the request is sent, not read here,
    so a multi-gigabyte archive costs no memory.
    """
    parts: list[tuple[str, Any]] = [
        ("file", FileUpload(path, path.name, "application/zip", on_bytes)) for path in files
    ]
    data: dict[str, Any] = {"process": "true" if process else "false"}
    # `async` is Forward's parameter name; sending false makes it block.
    data["async"] = "false" if wait else "true"
    if note:
        data["note"] = note
    return spec_for(
        "createSnapshot",
        path_params={"networkId": network_id},
        files=parts,
        data=data,
        idempotent=False,
    )


# --- devices ----------------------------------------------------------------


@op("getDevices")
def list_devices(
    *,
    network_id: str,
    snapshot_id: str | None = None,
    skip: int | None = None,
    limit: int | None = None,
    with_: Sequence[str] | None = None,
    **filters: Any,
) -> RequestSpec:
    """List devices, optionally filtered and paged."""
    query: dict[str, Any] = {
        "snapshotId": snapshot_id,
        "skip": skip,
        "limit": limit,
        "with": with_,
    }
    query.update(filters)
    return spec_for("getDevices", path_params={"networkId": network_id}, query=query)


@op("getDevice")
def get_device(
    *,
    network_id: str,
    device_name: str,
    snapshot_id: str | None = None,
    with_: Sequence[str] | None = None,
) -> RequestSpec:
    return spec_for(
        "getDevice",
        path_params={"networkId": network_id, "deviceName": device_name},
        query={"snapshotId": snapshot_id, "with": with_},
    )


@op("getDeviceFiles")
def list_device_files(
    *, network_id: str, device_name: str, snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "getDeviceFiles",
        path_params={"networkId": network_id, "deviceName": device_name},
        query={"snapshotId": snapshot_id},
    )


@op("getDeviceFileContent")
def get_device_file(
    *,
    network_id: str,
    device_name: str,
    file_name: str,
    snapshot_id: str | None = None,
) -> RequestSpec:
    """Fetch one collected file, such as a device's running configuration."""
    return spec_for(
        "getDeviceFileContent",
        path_params={
            "networkId": network_id,
            "deviceName": device_name,
            "fileName": file_name,
        },
        query={"snapshotId": snapshot_id},
        accept=TEXT_ACCEPT,
    )


@op("getMissingDevices")
def list_missing_devices(*, network_id: str, snapshot_id: str | None = None) -> RequestSpec:
    """List devices referenced by the network but absent from the snapshot."""
    return spec_for(
        "getMissingDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
    )


# --- device tags ------------------------------------------------------------


@op("getDeviceTags")
def list_device_tags(*, network_id: str) -> RequestSpec:
    return spec_for("getDeviceTags", path_params={"networkId": network_id})


@op("getDeviceTagsWithDevices")
def list_device_tags_with_devices(
    *, network_id: str, snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "getDeviceTagsWithDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
    )


@op("getDeviceTag")
def get_device_tag(*, network_id: str, tag_name: str) -> RequestSpec:
    return spec_for("getDeviceTag", path_params={"networkId": network_id, "tagName": tag_name})


@op("getDeviceTagWithDevices")
def get_device_tag_with_devices(*, network_id: str, tag_name: str) -> RequestSpec:
    return spec_for(
        "getDeviceTagWithDevices",
        path_params={"networkId": network_id, "tagName": tag_name},
    )


@op("addDeviceTag")
def add_device_tag(*, network_id: str, tag: Mapping[str, Any]) -> RequestSpec:
    return spec_for(
        "addDeviceTag",
        path_params={"networkId": network_id},
        json=dict(tag),
        idempotent=False,
    )


@op("addDeviceTagsBatch")
def add_device_tags(*, network_id: str, tags: Sequence[Mapping[str, Any]]) -> RequestSpec:
    return spec_for(
        "addDeviceTagsBatch",
        path_params={"networkId": network_id},
        json=[dict(tag) for tag in tags],
        idempotent=False,
    )


@op("updateDeviceTag")
def update_device_tag(*, network_id: str, tag_name: str, changes: Mapping[str, Any]) -> RequestSpec:
    return spec_for(
        "updateDeviceTag",
        path_params={"networkId": network_id, "tagName": tag_name},
        json=dict(changes),
    )


@op("deleteDeviceTag")
def delete_device_tag(*, network_id: str, tag_name: str) -> RequestSpec:
    return spec_for("deleteDeviceTag", path_params={"networkId": network_id, "tagName": tag_name})


@op("addDeviceTagToDevices")
def add_tag_to_devices(*, network_id: str, tag_name: str, devices: Sequence[str]) -> RequestSpec:
    """Forward takes a DeviceSet, ``{"devices": [...]}``, not a bare array.

    A bare array is refused with "Cannot deserialize value of type DeviceSet
    from Array value", which the SDK sent for its first thirteen releases
    because the test fixture had been written from the same assumption.
    """
    return spec_for(
        "addDeviceTagToDevices",
        path_params={"networkId": network_id, "tagName": tag_name},
        json={"devices": list(devices)},
    )


@op("removeDeviceTagFromDevices")
def remove_tag_from_devices(
    *, network_id: str, tag_name: str, devices: Sequence[str]
) -> RequestSpec:
    return spec_for(
        "removeDeviceTagFromDevices",
        path_params={"networkId": network_id, "tagName": tag_name},
        json={"devices": list(devices)},
    )


@op("addDeviceTagsToDevices")
def add_tags_to_devices(
    *, network_id: str, body: Any, snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "addDeviceTagsToDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
        json=body,
    )


@op("removeDeviceTagsFromDevices")
def remove_tags_from_devices(
    *, network_id: str, body: Any, snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "removeDeviceTagsFromDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
        json=body,
    )


@op("removeAllDeviceTagsFromDevices")
def remove_all_tags_from_devices(
    *, network_id: str, devices: Sequence[str], snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "removeAllDeviceTagsFromDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
        # A DeviceSet, as for add_tag_to_devices: Forward refuses a bare array.
        json={"devices": list(devices)},
    )


@op("replaceAllDeviceTagsForDevices")
def replace_all_tags_for_devices(
    *, network_id: str, body: Any, snapshot_id: str | None = None
) -> RequestSpec:
    return spec_for(
        "replaceAllDeviceTagsForDevices",
        path_params={"networkId": network_id},
        query={"snapshotId": snapshot_id},
        json=body,
    )
