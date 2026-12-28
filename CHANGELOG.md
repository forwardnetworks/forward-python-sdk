# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/).

A version is `YY.M.N`, written without leading zeros: `YY.M` is the Forward
release line the SDK is built for, and `N` is the SDK's own count within that
line. Releases before 26.11.0 are numbered `0.1.N`. See "Versions and
compatibility" in the README for what stays the same within a line.

- An entry that begins **Breaking:** is a change forbidden within a line. It
  waits for the first release of a later line.
- From the release after 26.11.0, every other change that alters what working
  code can observe, including any bug fix and any change a line allows, has an
  entry that begins **Behaviour change:**.

## [Unreleased]

## [26.12.1] - 2026-12-28

- **Behaviour change:** in `client.change_reports.compare()`, a read that Forward
  does not answer (an empty body, `null`, an array where an object is given or
  the reverse, or a count reply with no count) now makes its section
  `unavailable` (`error`). Before, the section was `ok` with nothing in it and
  could support a `no_regression` verdict.
- **Behaviour change:** `collector_binding.list_collectors()`,
  `get_network_collector()`,
  `security_matrix_filters.get_security_matrix_filters()` and
  `performance_metrics.get_default_performance_thresholds()` no longer raise
  `ForwardResponseError` against Forward 26.12.0-12. A collector's `created_at`
  and a security matrix filter's `created_at` and `last_edited_at` are now
  `datetime`, not `int`; epoch milliseconds are still accepted. The four
  `medium_*` default thresholds may be `None`. Creating a collector no longer
  fails on its `createdAt` after the account was made, which left the one-time
  key only in the error's payload.
- **Behaviour change:** `bundle_sources()` and `nqe.repo.bundle()` scope names as
  Forward does. A `foreach`, `let` or `group` expression that uses a top-level
  name it also binds is now rewritten, as are names after `;` in a `when` inside
  a comprehension, names in `limit`, and type names are left alone. A duplicate
  import, or a use of a name that two imports export, now raises
  `NqeBundleError`; before, the last import won.

## [26.12.0] - 2026-12-13

The first release of the 26.12 line: the API of Forward release 26.12.0-02, plus
the unpublished routes that release still serves. Nothing is kept for earlier
releases. It has not been checked against a running Forward 26.12 server. The NQE
data model was not updated for 26.12, so the NQE enums and typed queries are as
they were.

**Breaking:** code written for 26.11 can need changes. To stay on the earlier
line, require `forward-sdk==26.11.*`.

### Removed

- **Breaking:** `collect`, `cancel_collect`, `get_collector_state`
  (`client.legacy_collection`) and the three snapshot link override operations,
  none of which Forward 26.12.0-02 publishes.
- **Breaking:** `client.snapshots.start_reachability_job()` and
  `ReachabilityJob`. Use `compute_advanced_reachability()`.
- **Breaking:** the four BGP prefix operations of `client.bgp_prefixes`,
  `get_protocol_modeling_status()` and `get_threat_exposure_analysis_scope()`.
  Forward 26.12.0-02 does not serve their routes.

### Changed

- **Breaking:** the backdate routes send `action=backdate`, not
  `op=backdate`. Earlier Forward releases do not accept it.
- **Breaking:** credential models have no `password` field, because Forward 26.12
  does not return one.
- **Breaking:** `client.device_diffs.get_network_device_diffs()`. Forward 26.12
  publishes its route: use `client.devices.get_device_diffs()`.
- **Breaking:** `get_network_maps()`, `get_network_map_directories()` and
  `client.network_maps.get_link_appearance_rules()` return dicts keyed by
  Forward's names, not models.
- **Breaking:** model names are those of the 26.12 description, so a name can mean
  another type than in 26.11. For example, the enum of `Device.vendor` is now
  `Vendor1`, and `Vendor` belongs to `MissingDevice`.
- **Breaking:** the device interface methods are `client.devices.get_device_interfaces()`
  and `client.devices.get_device_interface()`.
- The endpoint profile and network endpoint operations that return one item return
  it as Forward sent it, whatever its kind.
- `repo.queries()` raises `ForwardConfigurationError` for a commit other than head
  given without a path.
- An NQE error position with no column is reported by its line alone.
- A collector task answered without an id raises `ForwardResponseError`, not
  `ForwardExecutionError`, from `client.snapshots.collect()`.
- Schemas no operation used, such as `PerfDevicePerfSample`, are no longer in
  `client.models`.

### Added

- **Behaviour change:** `NetworkCheckResult` declares `outdated`, which Forward sends
  and leaves out of its API description. It is no longer in `model_extra`.
- `client.devices.get_device_diffs()`.
- **Breaking:** operations Forward 26.12 publishes use Forward's names and types.
  Controller-managed setups moved from `client.collection_sources` to
  `client.controller_managed_setups`, device interfaces left
  `client.device_interfaces`, and the map link appearance rule readers are
  `get_link_appearance_rule(s)`.
- **Breaking:** `client.snapshot_diff_details.get_device_diffs()` is
  `get_snapshot_device_diffs()`, and its entry model is
  `SnapshotDeviceDiffEntry`. Forward's `getDeviceDiffs` is a different route.
- **Breaking:** `client.nqe.repo.queries()` requires `path` at a commit other
  than the head, as Forward does.
- **Breaking:** generated model names that carry a number (`Type40` and others)
  are numbered afresh for this line.

### Added

- The operations Forward 26.12 adds, among them
  `client.controller_managed_setups`, writes for network maps and their link
  appearance rules and directories, and `client.snapshots.get()`.
- The properties and enum values 26.12 describes on existing models.

## [26.11.2] - 2026-11-30

26.11.1 was not released.

### Added

- `client.collection_sources.test_controller_managed_setup()` tests a controller before its setup is saved.
  A failed test is a result with `error` set; a pass has `end_time` and no `error`. The call waits at least
  1260 seconds. Its request model is `SrcControllerManagedSetupTestRequest`.
- A setup test result declares `discovered_cli_credential2_id` and `discovered_cli_credential3_id`, and each
  controller or switch it reports declares `unique_identifier`.

### Changed

- **Behaviour change:** `discoveredCliCredential2Id`, `discoveredCliCredential3Id` and a controller's
  `uniqueIdentifier` were kept as extra fields and are now declared fields, so they are no longer in
  `model_extra`. Read them by their Python names.

### Fixed

- The documentation and docstrings are corrected: they no longer call routes that Forward 26.11.2 publishes,
  including the controller-managed setup routes, undocumented. The SDK's types for them are still its own.

## [26.11.0] - 2026-11-28

### Changed

- Versions are now `YY.M.N` and name the Forward release line the SDK is built for, starting with 26.11.0.
  A requirement without an upper bound, such as `forward-sdk>=0.1.45`, accepts these releases; require
  `forward-sdk==26.11.*` to stay within the line.

### Fixed

- Streamed requests now count their transport failures as ordinary requests do. A transport failure before
  the response head, or while the body is read, adds to `transport_errors`, and a timeout also to
  `http_timeouts`; each response counts once. A failure while a streamed response is closed is not counted.
  A program that alerts on these counters may see them rise after upgrading.

## [0.1.45] - 2026-11-26

### Removed

- The import paths `forward_sdk._async.services._generated.snapshot_diffs` and
  `forward_sdk._sync.services._generated.snapshot_diffs`. They were left over from before the snapshot
  comparison service was written by hand, and nothing in the SDK used them. `client.snapshot_diffs` is
  unchanged; the service is in `services.diffs`.

### Fixed

- A response body that does not match its `Content-Encoding` no longer escapes as `httpx.DecodingError`. On a
  successful response it raises `ForwardResponseError`, so code that catches `httpx.DecodingError` must catch
  `ForwardResponseError`. On an error response you get that status's usual error, and it is retried wherever
  that status with an empty body would be.
- A `Retry-After` that is not a finite number is ignored. `nan` no longer retries with no delay, and infinity no
  longer reaches `ForwardRateLimitError.retry_after` or the wait for an NQE execution.
- MCP: when opening a session fails after Forward issued a session id, the client now tries to end that
  session, and `client.mcp.server_info` is emptied.
- `client.snapshots.delete()` clears the snapshot cache, so a cached "latest" cannot be the deleted snapshot.
- `latest_collected_id()` considers the same snapshots as `latest_processed()`: no predictions, drafts or forks,
  newest first. It can return an older snapshot than before. The call now lists the network's processed
  snapshots (archived ones are not asked for) without a limit before `scan_limit` applies, so the listing
  response can be larger. Because drafts, forks and predictions are left out before `scan_limit` counts, a
  call that used to raise `ForwardNotFoundError` can now return an id, and a call that used to return the id
  of a draft, fork or prediction can now raise it.
- `collect(start=False, wait=False)` reports the joined task's status instead of `QUEUED`.
- Streamed requests now call `on_response` (before the body is read) and update the status counters like other
  requests.

## [0.1.44] - 2026-11-26

### Fixed

- A streamed response that fails while its body is read now raises `ForwardTransportError`, with the `httpx`
  error as its cause. Code that catches `httpx.TransportError` around a stream, as 0.1.43's documentation
  suggested, must catch `ForwardTransportError`. Errors raised by your own code inside the block are unchanged.
- MCP: a session that fails to open is dropped, so the next call opens a new one; a result that is not a JSON
  object, `null` included, raises `ForwardResponseError`.
- A `Retry-After` that is a past date or a negative number no longer retries with no delay: it is ignored, the
  client uses its own backoff, and `ForwardRateLimitError.retry_after` is `None`.
- Two thread-safety fixes in the synchronous client: `client.nqe.repo.index()` no longer raises `KeyError` when
  another thread clears its cache, and `access()` no longer pairs roles with the wrong impersonation flag.

## [0.1.43] - 2026-11-26

The user documentation also corrects about a hundred statements that disagreed with the code, and states the
known limitations of this release.

### Fixed

- A streamed request that is not safe to repeat is no longer sent again after a retryable status or a
  transport failure. It is retried only after a failure to connect or Forward's rate-limit refusal, as a
  request that is not streamed already was. This affects `runFdbGarbageCollection`,
  `getHostCentricBlastRadiusReport`, `explainCommittedNqeQuery` and `explainNqeQueryAtPath`; before,
  each could reach Forward once per retry.
- `config_from_env` raises `ForwardConfigurationError`, naming the variable, instead of `ValueError` when
  `FORWARD_TIMEOUT`, `FORWARD_RATE_LIMIT_RPM`, `FORWARD_RETRIES` or `FORWARD_SNAPSHOT_CACHE_TTL` is not a
  number (`FORWARD_SNAPSHOT_CACHE_TTL` also accepts `lifetime`). Code that caught `ValueError` for this needs
  to catch `ForwardConfigurationError`.
- The synchronous client's docstring says it is safe to share across threads, instead of repeating the
  asynchronous client's sentence about its event loop.

## [0.1.42] - 2026-11-25

### Added

- `forward_sdk.nqe.files.missing_fields` is exported: it is listed in the module's `__all__`, so
  `from forward_sdk.nqe.files import *` brings it in and a dead-export check counts it as public. The function and its
  import path are unchanged.

### Changed

- `uv run` and `uv sync` install every dependency group (`dev`, `codegen` and `docs`) by default (`[tool.uv] default-groups = "all"`), as CI does, so the tests that need the docs build or the code generators run in a plain checkout. The package's own dependencies are unchanged.
- The package's author contact is the maintainer's address, `craigjohnson@forwardnetworks.com`, instead of Forward's support address: the SDK is handled through its GitHub issues, not through Forward Support.
- Licence: from this release forward-sdk is licensed under the Fair Core License 1.0 with an Apache 2.0 future
  licence (FCL-1.0-ALv2), the licence Forward's integrations use. It is source-available, not open source: any use
  except a competing commercial product or service is permitted, and each release becomes available under the
  Apache License 2.0 two years after it is published. Releases up to and including 0.1.41 remain available under
  the MIT License. The package declares `LicenseRef-FCL-1.0-ALv2` and ships `LICENSE` and `NOTICE`; building it
  needs hatchling 1.27 or later.
- `networks.create_classic_device_with_api_key` takes a credential or device mapping keyed by the SDK's field names
  (`http_credential_id`, `login_type`) as well as Forward's (`httpCredentialId`, `loginType`), and always sends
  Forward's. A field named both ways is refused before any request, and the existing checks (no name or host, a
  credential that is not `API_KEY`, a device naming its own HTTP credential) hold whichever spelling is used. Keys
  the models do not describe are sent unchanged, and model arguments are serialized as before.
- Type annotations, and where the error body is parsed: `ForwardAPIError.response`, `ForwardAPIError.error_info` and
  `ForwardNqeQueryError.query_errors` are annotated with small structural protocols (an HTTP response, an error
  body, a query diagnostic with a region whose start has `line`) instead of `httpx.Response`, the generated
  `ErrorInfo`/`NqeErrorInfo` and `NqeQueryError`. The objects are the same ones as before. Code that type-checks
  `.response` as an `httpx.Response`, `.error_info` as a generated model, or the elements of `.query_errors` as
  `NqeQueryError` (for `location.end`, `location.start.character` or `.model_dump()`) needs a `cast` or an
  `isinstance` check. `ForwardBgpKeyMatchedNothingError.report` is annotated with a `StagingReport` shape (its `staged`, `withdrawn` and
  `unmatched` lists) instead of `BgpStagingReport`; the object is the same. `flatten_cells` is defined in the new `forward_sdk.nqe.cells` (so its `__module__` is that); `forward_sdk.nqe.rows`
  and `forward_sdk.nqe` still export it, as the same object. A caller who type-checks `.report` as `BgpStagingReport`
  needs a `cast`. `Hooks.on_request` and `Hooks.on_response` take an `HttpRequest` and an `HttpResponse` shape instead of `httpx.Request` and
  `httpx.Response`; a hook receives the same objects. A `Hooks` subclass whose overrides annotate the parameters as `httpx.Request` and
  `httpx.Response` now fails type-checking (override incompatibility): annotate them as `Any` (or as the
  `HttpRequest` and `HttpResponse` shapes in the private `forward_sdk._wire_shapes`). `forward_sdk.rbac.RoleTable` and `forward_sdk.access.Access` now subclass the same classes in the private `forward_sdk._role_table` and `forward_sdk._access`, which hold the rules and never read a file, git or the environment; every name, result and error is unchanged, and `isinstance` checks against the public classes hold for everything the SDK builds. The private helper `forward_sdk._ports.raise_for_response` no longer parses the body: a caller
  passes `error_info=parse_error_body(response)` (also in `forward_sdk._ports`) to get Forward's message, reason and
  query diagnostics in the exception.

### Fixed

- `networks.create_classic_device_with_api_key` refused a device naming its own HTTP credential only as
  `httpCredentialId`: `http_credential_id` slipped past the check, and the request carried both keys.

## [0.1.41] - 2026-11-20

### Added

- Go SDK v0.8.51 to v0.8.58 parity:
  - `device_tags.add_tags_to_devices`, `remove_tags_from_devices`, `remove_all_from_devices` and
    `replace_all_for_devices` take `snapshot_id`, so the change takes effect from that snapshot (an NQE read of it
    shows the tags at once); `device_tags.list(with_devices=True, snapshot_id=...)` reads the tags as of a snapshot.
  - `vulnerability_analysis.get_cve_config_detection_logic(cve_id=...)`: how Forward decides a configuration is
    exposed to a CVE (a config block pattern or an NQE query). Needs the `CVE_DETECTION_LOGIC_EXPOSED` org property
    (off by default). A malformed CVE id is refused before a request; lower case is sent upper-cased.
  - `collection_sources.delete_controller_device` and `delete_managed_device` remove one member of a
    controller-managed setup. Removing the last one is a 400; a 404 means it is already absent.
  - `networks.create_classic_device_with_api_key(credential, device)`: an `API_KEY` HTTP credential, then a classic
    device that uses it (such as `k8s_cni_control_plane_api` with the cluster's bearer token). Not atomic: on a
    failed device create the error carries `error.http_credential`.
  - `forward_sdk.classic_devices`: connection-type statuses, the Kubernetes CNI type ids, and
    `conn_type_exposed(info)` (Forward's rule: PRODUCTION and TECH_PREVIEW).
  - `forward_sdk.snapshot_package`: `read_sources(path)` decodes a snapshot package's `sources.json`, whose
    `devices_without_snapshots()` explains a snapshot that processed with zero devices; `redact_log(text)` masks
    `Authorization` headers and bearer or basic tokens in package logs (Forward writes a Kubernetes token there
    unmasked).
  - Docs: the per-property org overrides list holds stored rows, including orgs since deleted, not effective
    values; `describe_properties` with another org's listings gives that org's effective values and their source.
  - Go's `Properties.CurrentValue` was already covered by `configuration.get_org_config_value` with
    `config_value()`; its `forwardtest` change is Go-only. All of this is from Forward's source and the Go SDK, not
    run against a live Forward.
- `error.denial` recognises an NQE query refused by the organization's licence tier ("Query ... is not
  permitted for this organization's license tier", and "Custom Query ...") as kind `license`, with the query's
  path or id in `detail`.
- Docs: which NQE paths each licence tier reads as empty (Forward empties them without an error), and the
  optional support dates and `isVulnerable` on CVE findings. Raised by the Infrahub integration.
- A test that every `client.<service>.<method>(` (and deeper, such as `client.nqe.repo.<method>(`) named in the
  docs and README exists.
- Docs: `device.securityPolicy` exists in NQE only when the `NQE_SECURITY_RULES_PANOS` or `_FORTIOS`
  setting is on (both default off), which is why the vendored data-model schema has no such field.

### Fixed

- `device_tags.remove_all_from_devices` sends `{"devices": [...]}`, the `DeviceSet` Forward reads; it sent a bare
  array, which Forward refuses (`add_to_devices` had the same bug once).
- The vendored unpublished spec had 20 descriptions cut at a comma into a stray schema key; they are quoted, and a
  test keeps them so.
- `docs/gating.md` showed `client.vulnerabilities.list`, which never existed; it is
  `client.vulnerability_analysis.get_vulnerabilities`.
- Confirmed live since 0.1.40 (no code change): the form-field fix for `create_current_user_api_token`; the
  AutoCon6 workshop minted and rotated a key with it on fwd.app.

## [0.1.40] - 2026-11-18

### Added

- `client.change_reports.compare(base, after, change_set_id=, flows=, state=)`: one report comparing two
  snapshots, for Predict (a predicted `after`) or before/after a change (two collections). A three-way verdict
  (`regression`, `no_regression`, `incomplete`; a refused or unevaluable read never reads as no regression), then
  checks, flows, state, connectivity, routing, config, devices, security rules, vulnerabilities, diff counts and
  the predicted snapshot's state, with `.to_json()` and `.to_markdown()` (for a pull request comment). Built from
  reads the SDK already has. The Go SDK's `ChangeReports.Compare` (v0.8.50) reads the same way and assembles
  and renders the same report byte for byte; both test against shared golden files (`tests/fixtures/change_report`: rules, JSON Schema, 12 hand-written
  cases). `forward_sdk.change_report` holds the pure assemble and render steps. Ran live read-only on a pair of
  collected snapshots (262 checks compared); a Predict comparison has not run live. A section Forward answers
  with data the rules do not allow is reported unavailable, not raised. schema_version 1 is a preview.
- `ForwardAPIError.denial` now also reads a refusal whose body lacks the fields `ErrorInfo` requires, as the
  other error properties do.
- `client.networks.register_devices(names)` registers devices as classic devices Forward never collects from
  (`collect` false, no credentials) in one request, skipping the ones the network has, so an upload-only network
  can place them with `set_device_locations`. A name doubles as the host unless a name-to-host mapping is given;
  one that is not a valid hostname is refused before sending. Asked for by the AutoCon6 workshop; not yet run
  live (it writes).
- `forward_sdk.provenance.describe_archive(path)`: a snapshot ZIP's SHA-256, size, devices and files (from
  `"<device>,<file>"` names), and `.note(prefix)` to upload with it so a snapshot can be tied back to the
  collector output it came from. Asked for by the AutoCon6 workshop.

### Fixed

- Request bodies are now sent in the media type each operation declares. `user_accounts.create_current_user_api_token`
  sent its body as JSON, and Forward answered 403 "'password' is required" (reported live by the AutoCon6 workshop);
  it and `change_current_user_password` now send form fields, as the Go SDK does. `body=None` mints a token with
  its name only, as an SSO user does. The multipart uploads made through the generated services
  (`data_files.add_data_file`, `infer_data_file_schema`, `replace_data_file_content`,
  `assess_data_file_replacement`, `endpoint_profiles.update_approved_cli_commands`,
  `integrations.attach_change_set_change_request_file`) also sent JSON and now send their `body` mapping as parts:
  bytes, a file object or a `(filename, content[, content_type])` tuple is a file part; a mapping is a JSON part
  (`add_data_file`'s `request`); text, numbers, bools and lists of them are plain fields. A body that is not a
  mapping, or that has no file part, is refused before sending. Neither fix was re-run
  live before release.

### Changed

- Docs: `PathQuery.trace_request` and `trace.selections` are now confirmed live on fwd.app with a `through` chain
  hop. The NQE guide explains reading a union value (`when ... is`, cases separated by semicolons), checked live.

## [0.1.39] - 2026-11-18

### Added

From the Go SDK v0.8.39 to v0.8.47 (v0.8.46 is the doc fix also made here):

- `forward_sdk.checks`: `existential`, `isolation` and `reachability` build path-check definitions from a
  `trace.PathQuery`, `nqe_check(query_id, params)` an NQE check's, and `validate_new_check(body)` applies Forward's
  field rules before a request (no name on a Predefined or unparameterized NQE check, a name required on a
  parameterized one, no note on NQE, tags only on path checks, `perfMonitoringEnabled` only on Existential; from
  `NewNetworkCheck`). Names and notes are trimmed and Forward's older type names count, as Forward does.
  `header_fields_with_defaults` takes Forward's seven (`SearchUtils`). Go fixed its version of these rules in
  v0.8.47 after this port reported them.
- `ForwardAPIError` properties for refusals seen live on 26.10.6: `servicenow_instance_asleep`,
  `unknown_network_property`, `check_field_not_allowed` (Forward's capitalised `Predefined`, the name-required and
  `perfMonitoringEnabled` wordings too; Go matches since v0.8.47), `unrecognized_devices` (the device names) and
  `org_not_accessible`.
- `client.nqe.repo.export_org_sources(paths)` and `export_forward_sources(paths)`: the source of many library
  queries in one request, decoded from Forward's export ZIP (a small protobuf, read without a protobuf
  dependency). The download stops past 256 MiB. From source; not run live.
- `client.system_administration.test_fwd_app_connection()`, `get_fwd_app_proxy()` and
  `update_cve_index_from_software_central()`: an on-premises deployment's Software Central connection. On-premises
  only; from source, not run live.
- `forward_sdk.configuration`: the network property names Forward defines and the `advanced_reachability_analysis`
  values, for `set_network_config_property`.
- `LocationPairs.no_forwarding_change`, the honest name for what `nothing_compared` measures.

### Fixed

- `client.nqe.repo.drafts()` read an edit's or a deletion's path as empty: Forward lists drafts as `ChangeInfo`,
  where only an addition has a path and an edit carries the committed query it started from. `DraftChange` now
  has `type`, `directory`, `name`, `source_code_sha` and the basis fields, and `query_path` names the query in
  every case. The spec's example had the staging request's shape, not Forward's.
- `LocationPairs.nothing_compared` and the subnet-connectivity docs said zero subnet pairs meant nothing was
  compared (no locations). Forward compares only the subnet pairs a route, ACL or NAT change could affect
  (`LocalDiffComputer.generateDeviceSubnetPairs`), so zero means no forwarding change, a real "no reachability
  change". Seen live on 26.10.6 by the AutoCon6 workshop. `nothing_compared` stays as an alias.

### Changed

- Docs: `ensure_locations` and `set_device_locations` are now confirmed live on 26.10.6 (by the AutoCon6 workshop),
  and `set_device_locations` says Forward places only devices registered as collection sources.

## [0.1.38] - 2026-11-15

### Added

- Asked for by the AutoCon6 workshop after live use on 26.10.6:
  - Every generated method that takes a JSON `body` now accepts the request model itself (or a list of them) as
    well as its `.to_api()` dict, and its docstring names the model. A query parameter with fixed values lists
    them in the docstring (for example `get_connectivity_diff_location_pairs`' `type`: `ADDED`, `DELETED` or
    `MODIFIED`; Forward answers 400 to `ALL`).
  - `client.snapshot_diffs.wait_for_location_pairs(before, after, type)`: waits for the connectivity comparison
    to settle before reading the per-location-pair diff, which answers `{"counts": []}` while still computing
    and so looks like no change. Returns the pairs with the settled comparison; `nothing_compared` flags a
    comparison with no subnet pairs at all, where empty pairs say nothing.
  - Method signatures keep `body: Any`: a body can be a model, a dict, a list or a root model, and narrowing the
    annotation would break callers who build dicts. A model sent this way cannot carry an explicit `null` (unset
    fields are dropped); use a dict for that.
  - `client.networks.ensure_locations({name: fields})` checks every entry first, then creates or patches
    locations by name (trimmed, ignoring case, as Forward does) and sends only the read when they already match; `set_device_locations({device: location_name})` places devices by location name.
    Both were checked with tests only, not live, because they write.
  - An org admin cannot set `LOCATION_CONNECTIVITY_DIFFS` (403 "Permission denied", seen live); a support
    account sets it with `set_org_scoped_config_value`. Noted in the docs.
- `client.mcp`, for Forward's MCP server (`/api/mcp`), asked for by the AutoCon6 workshop. `config(style=)`
  writes an MCP client entry (VS Code, Cursor, Claude Code or generic) with the Basic auth header from the
  client's own settings. `tools()` and `call(name, network_id=, snapshot_id=, **args)` talk to the server
  through the client's transport (retries, errors, hooks), and `close()` ends the session. The server is
  session-based, although Forward's documentation calls it stateless, and answers as Server-Sent Events;
  `client.mcp` opens the session, and reopens it once if Forward forgets it. All seen live on 26.10.6.
  New `ForwardMcpError` for JSON-RPC errors; a tool that fails returns `is_error` instead.

From the Go SDK v0.8.28 to v0.8.38, read from Forward master. Live on 26.11 (read-only): the received-advertisements
and collection-requirements routes are served (both answered empty on a lab network), the readiness check ran end
to end, an NQE check's rows were read, and the four state-read queries ran; the BGP row and diff shapes and the
check edit are from source.

- `client.bgp_advertisements.get_device_bgp_advertisements(device_name=, vrf=, prefix=)`: the BGP
  advertisements a device received for one prefix in one VRF, eBGP first, in the same record shape Predict
  stages. Whether a predicted snapshot answers with the staged state is not confirmed. `vrf` and `prefix` are
  trimmed, and a blank one is refused before sending, as in Go: Forward compares the VRF exactly, so a blank or
  padded one would answer an empty list.
- `change_set.verify_bgp_staging(device_name, staged=, withdrawn=)` reads the draft's BGP diffs back and raises
  `ForwardBgpKeyMatchedNothingError` (with `.report`) when a withdrawal reads `ABSENT` or a key has no row. A
  staged key matches only added rows and a withdrawal only withdrawn rows, since Forward keeps the two apart and a
  key can be in both.
  Forward accepts such a stage and ignores it when the change set runs. A prefix given as a bare address and as
  the same `/32` (or `/128`) compare equal; Forward writes a host route back as a bare address.
  `forward_sdk.bgp.match_staging` does the same matching on diffs already read.
- `ForwardAPIError.action_not_supported`: a 400 `Parameter conditions "action=..." not met`, which is what an
  older Forward answers for a newer `?action=`. A caller can fall back to the older call.
- `NqeRunResult.truncated`: the page holds fewer rows than `totalNumItems`, so it is not the whole answer.
- `client.change_sets.bgp_advertisement_readiness(device_name)`, and `bgp_advertisement_readiness_for([...])` for
  several devices on three requests in all: before staging BGP on a device, reports what would make Predict model
  nothing without an error (`PREDICT_MODELING`, `PREDICT_MODEL_BGP` or `PREDICT_MODEL_EXT_ADV` off, the device not
  collecting received routes, or collecting only ADJ_RIB_OUT) and whether the network requires BGP collection on
  it. A read refused for permission, a property the API does not return, or a device with no classic collection
  source (a controller-managed device is configured elsewhere) goes in `unknown` rather than raising or counting
  as a problem; `ready` is false while anything is unknown, and `blocked` is true only for a definite problem.
  Forward keys org properties in lowercase (seen live); Go v0.8.29 missed them, and v0.8.30 fixed it.
- `client.bgp_advertisements.get_bgp_collection_requirements()`: the network's groups of devices that must collect
  BGP advertisements. `permittedTableTypes` and `permittedPeerTypes` are modeled as optional: the source does not
  hide them, but Go reads only `devices` and no non-empty answer has been seen.
- `client.checks.update_check(snapshot_id=, check_id=, body=CheckUpdate(...).to_api())`: edit a check in place.
  Fields left out are kept, and an empty `tags` list clears the tags. Unlike Go, an empty patch is not refused
  before sending.
- `client.snapshot_diffs.wait_for_check_diffs(before, after, types)`: reads the check diff again while any row is
  `PROCESSING` (NQE answers early with such rows), with an optional `max_poll_interval` backoff and a timeout.
- `client.nqe.check_result(snapshot_id, result_key, offset=, limit=)`: the rows behind an NQE check, by the
  `nqeResultKey` now modeled on `NetworkCheckResult`. Forward answers with its internal run result (typed cells,
  `totalNumValues`), not the published result page, so it returns `NqeCheckResult` with `.rows()` (cells
  unwrapped) and `.truncated`. Forward refuses `itemFormat` in this body (400), so it is dropped. All seen live;
  Go v0.8.30 decodes it as the published page and reads no rows, which has been reported.
- `client.nqe.diff_source(query, before=, after=, key_columns=)`: diff a query's results on the client. Forward's
  own diff takes only a committed query, so this covers inline source and queries with parameters. It reads every
  row of both snapshots. `forward_sdk.nqe.diff_rows` does the keyed comparison on rows already read.
- `client.nqe.bgp_sessions()`, `lldp_adjacencies(devices=, skip_interfaces=)`, `interface_admin()`,
  `acl_entries()` and `acl_counts()`: the state a change check compares before and after, as typed rows
  (`forward_sdk.nqe.state`), with the same queries and columns as the Go SDK. All four ran on 26.11; interface
  admin state reads `AdminStatus.UP`, not `UP`, so use `InterfaceAdmin.up`. A BGP `remote_as` is text whether NQE
  sends a number or text, and a null name reads as `""` rather than failing the read.
- `client.nqe.acl_entries_with(query=, key_columns=)`: the ACL read with a query and key of your own, so each entry
  is identified (by `UUID`, say) and a repeated key raises rather than hiding an entry. Each entry keeps the whole
  row (`row`) and its key values (`identity`). `AclEntry` gains the optional `uuid` and `description` columns.
- `BgpReadiness.unknown_reasons`: why each `unknown` entry could not be checked.
- `forward_sdk.bgp.bgp_attributes(details)` decodes a BGP node's attributes from `getRpPrefixDetails` into
  `RpBgpAttributes`, and documents how the predicted side differs from a collected advertisement (MED written as 0
  when unset, local preference always present, the AS path a list of sets; `flat_as_path` flattens it). From
  source; not yet decoded live.
- `PathQuery.trace_request(group, path)` and `forward_sdk.trace.selections(facets)`: trace each path of a typed
  query hop by hop, which is Go's `TraceFor` and `ExplainQuery`. The `get_trace` body form was seen live earlier;
  a typed query with a chain or `to` through it is not yet run live.
- `forward_sdk.nqe.decode_rows(rows, Model, normalize_enums=)` validates rows into a model, dataclass or TypedDict,
  optionally turning `Vendor.CISCO` into `CISCO`; `flatten_cells` unwraps typed run-result cells.

Go v0.8.38 also moved its Infoblox instance list to `GET /integrations/infoblox`, because the
`/integrations/infoblox/instances` route answers only with `?view=status` (400 otherwise, seen live on 26.10.6). The
Python SDK already had both right (`get_infoblox_integration` and `list_infoblox_instance_statuses`).

Not ported from Go v0.8.31–v0.8.32: `RunAll`'s key checks (`KeyColumns`, `NonUniqueKey`), which guard Go's paging of
a live query page by page. `nqe.query()` reads one stored background result, which `PageTracker` already checks.
Also not ported: the `forwardtest` fake Forward server, which is Go test tooling. Python's `forward_sdk.testing`
is only a partial equivalent: a request recorder without the ready-made scenarios.

### Changed

- `BgpAdvertisement` requires only its key (`vrf`, `externalPeer`, `prefix`). Received routes can lack `nextHop`
  and `origin`, and one such row used to fail the whole response. Forward still refuses a stage without them.

## [0.1.37] - 2026-11-15

### Added

From the Go SDK v0.8.19 to v0.8.24, read from Forward master (ec7a86a); unpublished routes.

- `client.protocol_modeling`: the predict debug reads. The protocol-modeling partitions and debug ZIP, the
  devices with modeled BGP, OSPF or config nodes, one BGP node, a device's OSPF and config nodes, a BGP node's
  policy rules, and `get_change_set_subset` (the devices a routing change on some devices can reach). The OSPF
  and config node reads are newer than Forward 26.10. The config node reads go beyond Go. A `neighbor_addr`
  that is not an IP address is refused before sending, because Forward answers 500 to it.
  Checked live on 26.10.5: the BGP node list, a BGP node, BGP rules and the subset. The OSPF read answers
  404 there because it is newer.
- `client.configuration`: read, set and remove one network's property override
  (`/networks/{id}/config/{property}`). Reading was checked live.
- `snapshots.list(include_predicted=...)`, and the `includePredicted` parameter on the `listNetworkSnapshots`
  operation.

From the Go SDK v0.8.25 and v0.8.26, read from Forward master; unpublished routes, not run live beyond the two lists.

- `client.integrations`: Tenable Vulnerability Management scanners at org level. List, add, change, delete,
  collect now and test a connection, plus a network's scanner list and its include switch. Build bodies with
  `NewTenableVmScanner`, `TenableVmScannerPatch` and `TenableVmScannerTestConfig` and send `.to_api()`. The
  test model fills in `type: TENABLE_VM` for you, and the test waits at least 90 seconds without retrying,
  because Forward holds the request while a collector runs it. Both lists answered empty on a live 26.11.
- `client.credentials`: the org-level HTTP credentials (`/http-credentials`): list, create, get, update and
  delete. A Tenable VM scanner needs one of these, of type LOGIN; a network credential is refused with
  400 "HTTP credential ... does not exist". Forward refuses to delete a credential a scanner still uses.
- Unlike Go, the SDK does not pre-check that a scanner sets exactly one of `allowedForAllNetworks` and
  `allowedForNetworkIds`; Forward answers 400. The name pattern is checked by the models.

From the Go SDK v0.8.27:

- `forward_sdk.trace`: typed path queries for `client.flow_trace` (`PathQuery`, `Endpoint`, `ChainHop` and
  location builders such as `device()`, `interface()` and `subnet()`). It covers from, to, chain hops,
  header filters and `PERMIT_ALL`, and refuses before sending what Forward refuses (plus, as Go does, an empty
  query or header filter, which Forward accepts). `interface()` writes
  Forward's `"<device> <interface>"` form; the comma form is a 400 (live). See docs/flow-trace.md for what
  was seen live on 26.11 and what is read from source.

### Changed

- Slow reads wait longer: `verify_predict_modeling_base` waits up to 30 minutes, and the protocol-modeling
  partitions and blob up to 20 minutes, when the client's own read timeout is shorter. A longer client timeout
  is kept. These calls are not repeated after a read timeout or a 5xx, so the wait is not multiplied by the
  retry count and Forward does not queue the same job twice. A failure to connect, or a 429, is still retried.
- `networks.get()` uses Forward's single-network read where it exists (after 26.10). On older Forward the
  route answers 405, and `get()` falls back to filtering the list as before. Where the direct read exists, a
  network the caller cannot see may now raise `ForwardPermissionError` (403) rather than
  `ForwardNotFoundError`.

### Fixed

- Forward 26.11 leaves predicted snapshots out of the snapshot listing unless asked (FWD-61712). The SDK looks
  snapshots up there, so `change_set.predict_and_wait()` and `wait_until_processed()` would never have found a
  predicted snapshot. They now ask for them, and so does `latest_processed(include_predicted=True)`. Forward
  26.10 ignores the parameter (checked live).

## [0.1.36] - 2026-11-07

### Added

From the Go SDK v0.8.15 to v0.8.17; unpublished, read from Forward master.

- `client.entity_decorators`: list, upsert (create and update are both `PATCH /decorators/{name}`), delete,
  enable or disable a system-managed decorator, and `decorate_entities` for a snapshot. Each decorator query
  has a 5-minute limit on Forward, so give the client a longer timeout for `decorate_entities`. Listing was
  checked live; the writes and `decorate_entities` were not run.
- `client.flow_trace`: the Forward GUI's own flow-trace routes (trace facets, one traced path, trace responses,
  behaviors, flows and trace diffs). Undocumented by Forward, with no stability promise. All six read only and
  were called live. Put every header filter under `filters.from.headers`; an empty result is only
  `{"timedOut": false}`.
- `ClassicDevice.bmpStationHost` on the read. A batch `put_classic_devices` rebuilds each device from its item,
  so leaving the field out clears it.

From the Go SDK v0.8.18; unpublished, read from Forward master.

- ServiceNow incidents on `client.integrations`: `get_service_now_incident`, `close_service_now_incident` and
  `close_service_now_incidents` (a JSON array of numbers).
- ServiceNow incidents on checks, on `client.checks`: list the incidents linked to a snapshot's checks, raise
  one or several, link and unlink an existing one, refresh their state from ServiceNow, and read the work-note
  update history. `type` takes Forward's spellings (`Isolation`, `Existential`, `Predefined`, `NQE`, ...).
  Each link carries only `checkId`, `number`, `state` and `stateLastUpdated`.
- The rest of the ServiceNow CMDB routes: read and delete the configuration, disable, push, status,
  synchronization history and report, payload preview and download, connection test, and the lists of
  classes and discovery sources. The configuration and its connection details are now fully modeled.
  Stored secrets read back as `""`, and Forward keeps them when the configuration is saved back with
  `save_service_now_cmdb_configuration(body=config.to_api())` (pydantic 2.12 or later; see Fixed).
- `close_service_now_incident` is refused with 400 while the incident still applies to a check. To detach
  an incident from a check, use `unlink_check_service_now_incident`.

Reads checked live: CMDB status, configuration and history, check incidents, update history. Nothing that
writes was run.

### Fixed

- ServiceNow settings `autoCreateImpact` and `autoCreateUrgency` are ServiceNow's numeric levels
  (`"1"` high, `"2"` medium, `"3"` low). The SDK had `HIGH`/`MEDIUM`/`LOW`, which Forward neither sends
  nor accepts. The enum member names (`AutoCreateImpact.high` and so on) are unchanged, but the values are
  now the numbers.
- ServiceNow settings `password` and `token` are documented as Forward sends them: `""` when set, never
  the secret itself.
- A CMDB connection's `password` is optional (Forward keeps the stored one) and `proxyConfig` is modeled.
- URLs round-trip exactly: a model read from Forward no longer turns `https://host` into `https://host/` when
  sent back. Forward compares some URLs as they are, and the slash made it ask again for a CMDB password it
  already held. This needs pydantic 2.12 or later; older versions keep adding the slash. `str()` of a URL field
  read from Forward drops the trailing slash too.

## [0.1.35] - 2026-11-05

### Added
- `snapshots.file_info(snapshot_id, file_name)`: a raw file's id, name, creation time and size without its
  content, and `snapshots.file_access(network_id=None, snapshot_id=None)`: which devices' collected files the
  caller may read (`BLOCK` with no devices is full access). Both checked live.
- The documentation site is published to GitHub Pages from `main`
  (<https://forwardnetworks.github.io/forward-python-sdk/>), and the README and package metadata link to it again.

### Changed
- Development tools: pytest 9.2, ruff 0.17, mypy 2.4. `pymdown-extensions` is held below 12, which breaks
  mkdocstrings' code highlighting and so the docs build.

## [0.1.34] - 2026-11-04

### Added

From the Go SDK v0.8.11 to v0.8.13; unpublished, read from Forward master, none run live except empty reads.

- `client.sase`: Zscaler SASE setups under `/networks/{id}/sase-setups` (list, get, create, patch, delete, newly
  discovered connectors, and the four connectivity tests). The test calls return 204 once queued; poll
  `get_sase_setup` until `testResult.savedAt` moves. Create saves first and then tests, so it answers 400 with no
  online collector even though the setup exists.
- `client.configuration`: `get_global_config_property_org_overrides` (every org's override of one property;
  Forward support), `get_network_config_property_overrides` and `patch_network_config_property_overrides`
  (a JSON `null` removes a network's override).

## [0.1.33] - 2026-11-04

### Fixed
- `vulnerability_analysis.get_os_vulnerabilities` raised `ForwardResponseError` when a CVE came back with
  `dependsOnConfig: null`. Forward documents it as null when unknown but lists it as required. It is now optional
  and nullable. The generator gained `x-relax-schema-properties` for such cases; this was the only published
  property whose own description says it can be null while the schema requires it.

## [0.1.32] - 2026-11-03

### Fixed
- The PyPI page's links went nowhere: the README linked to `docs/...` relatively, and the documentation site
  it named has never been published (GitHub Pages is not enabled). Links now point at the guides on GitHub,
  and `Documentation` in the package metadata points at the `docs` folder.

### Added

- `client.call(operation_id, **kwargs)` runs any operation by its `operationId` with the generated methods'
  keywords (`network_id` and `snapshot_id` default from the client); streaming operations are refused.
- `ForwardClient.from_env(environ)` reads from a mapping instead of `os.environ`; `config_from_env` is documented
  as public.
- `snapshots.collect(start=False)` waits on the collection already queued or running on the network instead of
  starting one, and raises `ForwardExecutionError` (outcome `NO_COLLECTION`) when there is none.

Predict routes brought up to Forward master (`fe0daf63c899`) from the Go SDK v0.8.9; all unpublished and read
from source, none run live.

- Protocol modeling: `trigger_protocol_modeling`, `retrigger_protocol_modeling`,
  `get_protocol_modeling_seed_routes`, `get_protocol_modeling_path_selection`.
- Unit packet tests: `run_i_entry_checks` and `verify_predict_modeling_base` under `client.predict_verification`.
- ServiceNow change requests for a change set: create, get, attach a file, download an attachment
  (`client.integrations`).
- Routing prefix routes with master's new bodies (`search_rp_prefix`, `trace_rp_prefix`,
  `get_rp_prefix_details`, `get_device_rp_prefix_info`). The older `*_bgp_prefix*` operations keep the primary
  build's bodies; stable builds have neither.
- `handle.commit(note, analysis_mode=...)` (`BEHAVIORAL` or `CONFIG_ONLY`, honoured only with
  `PREDICT_CONFIG_ONLY` on) and `handle.discard_device_changes(device)`, which drops every change the change set
  makes to a device (unlike `discard_device`, which reverts the draft to the last commit).
- Raw snapshot files: `snapshots.file_excerpts(snapshot_id, "<device>,<file>", ranges)` reads line ranges
  without fetching the file (more than 20 ranges go in the body) and `snapshots.search_file(...)` finds the
  lines containing a string. `predictedFileInfo` is present only on a predicted snapshot with `PREDICT_MODELING` on.
- Models: `analysisMode` on change sets, a typed `commandError`, rule schedule, URL, address and user
  specifications, and `SecurityObjectId.objectId`. `PREDICT_DIFF_INSIGHT_ENHANCEMENTS` is retired on master and
  still gates the bidirectional diffs on pinned builds.

## [0.1.31] - 2026-11-02

### Added

Routes brought over from the Go SDK (v0.8.3 to v0.8.7), all unpublished and read from Forward's source; the
account used for live checks could read the own-org usage routes only.

- Licensing: `activate_organization_license` (cannot be undone), organization and admin platform usage, own-org
  platform usage with the CCH views, licensed devices and edge-asset counts, and license usage history.
  `start` and `end` take ISO-8601 instants, not epoch milliseconds. `License` gained `supportEndsOn`.
- Tenable Security Center sources: create, test, update (explicit `null` clears `maxPageSize` and `collectorId`)
  and delete, under `client.integrations`.
- `delete_network_in_org` and `delete_org_networks` (destructive; the second needs the org disabled), and
  `get_fdb_usage`, `get_fdb_size`, `run_fdb_garbage_collection` under `client.system_administration`.

## [0.1.30] - 2026-11-02

### Added
- `client.nqe.execution(key, network_id=None)`: a public handle on an existing execution, replacing
  the private `NqeExecution` constructor. Makes no request.
- `client.nqe.execute_and_wait(...)`: start, wait and return the finished execution, with the same
  `outcome_retries`, `retry_outcomes` and `retry_delay` as `query()` (which now uses it). For callers
  that read one bounded page through `result_page()`.
- `forward_sdk.testing`: `ForwardRecorder` (scripted `httpx.MockTransport` that runs the real
  transport) and `snapshot_payload()` (includes `createdAt`, which `latest_processed` orders by).

## [0.1.29] - 2026-10-30

### Added
- `client.nqe.query(..., outcome_retries=N, retry_outcomes=..., retry_delay=...)`:
  opt-in resubmission of a query whose execution finished with a transient
  outcome. The default set is `SYSTEM_ERROR`; `TIMED_OUT` and `USER_ERROR` are
  not retried unless named. Off by default.
- `ForwardExecutionError.detail` (Forward's `error` object) and `.attempts`;
  the possible `outcome` values are documented on the class.

## [0.1.28] - 2026-10-28

### Added

Routes brought over from the Go SDK (v0.8.0 to v0.8.2), all unpublished. Network Maps were already in 0.1.27.

- `client.predict_reference` (`list_predict_oses`, `get_predict_os_allowed_commands`), `client.change_set_checks`
  (`update_change_set_check`, `list_change_set_nqe_checks`) and `client.protocol_modeling`
  (`get_protocol_modeling_status`, `list_predict_affected_devices`: which devices Forward modelled for a
  predicted snapshot). Protocol-modeling status needs the network administrator role.
- `client.performance_collection`: the collector's upload (`upload_performance_data`, raw protobuf bytes), device
  list and raw SNMP read, plus synthetic data generation. Performance reads join `client.performance_metrics`:
  default thresholds, device and interface health, devices with data. `get_performance_settings` joins
  `client.collection_settings`. The upload needs a collector credential and has not been tried against a live
  Forward.
- `client.device_interfaces`, `client.device_diffs` and `client.bgp_prefixes` (installed prefixes, search, trace,
  details, and a device's view of a prefix).
- `client.threat_exposure` and `client.edge_assets`. Source-only: the live account used for checks does not serve them.
- `client.nqe_explain`: the plan Forward builds for a saved query or a query at a path. Internal routes.
- `client.collection_sources` gains `patch_controller_device` and `patch_managed_device`; `client.predict_assist`
  gains `assist_failure_diff_summary`.
- A request body declared `application/octet-stream` is now sent as the bytes themselves. Anything that is not
  bytes raises `TypeError` before a request is made.

Already covered and not duplicated: the head and committed-query listings are `client.nqe.repo.queries`; the
generic endpoint-profile PATCH is the CLI, SNMP and HTTP profile updates; clearing an org property is
`clear_org_scoped_config_value`.

Not brought over, on purpose: sign-in, SAML, CSRF and impersonation routes.

### Changed

- Examples and descriptions in the unpublished spec, and so in the generated models and docstrings, no longer name
  the account, hostnames, users or ids they were first recorded from. Shapes are unchanged.

## [0.1.27] - 2026-10-27

### Added

- `client.network_maps`: read-only Network Maps (saved diagrams of chosen devices, kept in
  folders and drawn against any snapshot). `get_network_maps`, `get_network_map` (with
  `with_="directory"` for the folder), `get_network_map_snapshot`, `get_network_map_structures`,
  `get_network_map_directories`, `get_network_map_link_appearance_rules` and
  `get_network_map_link_appearance_rule`. Unpublished: Forward's GUI uses these routes but its
  documented API does not list them. Reads need `VIEW_NETWORK_MAPS`. Writes are not covered yet.

### Fixed

- `snapshots.latest_processed()` and `latest_processed_id()` ordered by `processedAt`, so an
  older snapshot that was reprocessed after a newer one was created came back as the latest.
  Forward's own rule (the UI, `fwdctl`) is the newest by creation among processed snapshots,
  skipping drafts and forks (any snapshot with a `parentSnapshotId`); the helpers now follow it.
  Predictions are forks, so `include_predicted=True` still returns them.

### Changed

- `snapshots.metrics()` documents that it raises `ForwardNotFoundError` for an unprocessed,
  processing or predicted snapshot.

## [0.1.26] - 2026-10-22

### Removed

- `snapshots.cancel_jobs()` and `JobCancellation`, added in 0.1.25. Forward has no
  snapshot-level job cancel: its only route is the administrator's `DELETE /jobs/{cancelJobId}`
  for one job or group of jobs. The helper was a client-side composite over the active-jobs
  list, cancelling other people's work on a guess about which rows belonged to a snapshot.
  Cancel a job with the raw `cancel_job` call, using a row's `cancelLink` from the active jobs.

## [0.1.25] - 2026-10-20

### Added

- `snapshots.cancel_jobs(snapshot_id)`: cancel the backend jobs working on one snapshot
  (administrators; cancels everyone's), returning how many rows matched, were cancelled and
  had already finished.

## [0.1.24] - 2026-10-20

### Fixed

- Role checks answer `None`, not `False`, for an impersonated session and for a Forward
  support account, which gain operations their roles do not show. A `True` is unchanged.
- The role-table reader refuses forms it does not follow in `NetworkRole.java` (streams,
  filters, set arithmetic, `VALUES`) instead of reading past them.

## [0.1.23] - 2026-10-20

### Added

- `client.access()` and `forward_sdk.Access`: whether an account's roles allow an
  operation, answered the way Forward's enforcer answers it and without making the call.
  `access.may("NetworkOperation.TRIGGER_SNAPSHOT_COLLECTION")` gives a `Decision`:
  `allowed` is `True`, `False`, or `None` when the roles cannot settle it, with a reason and
  the role it rested on; `can()` returns just `allowed`. The roles are read once per client,
  and a refusal to read them gives `None` rather than raising. `describe_operation()` and `operations()` list
  each operation's access type, licence facet and lowest network role. The table of
  operations and the roles that hold them is read from Forward's own source (a checkout
  named by `FORWARD_SOURCE`, or a JSON copy by `FORWARD_RBAC_TABLE`), because Forward
  serves no endpoint for it. It is not shipped with the SDK; without one every answer is
  `None` and says so. See [what an account may do](docs/access.md).

### Fixed

- `error.denial` also reads "No permission for network operation X", which Forward's service code throws instead of the enforcer's "Missing permission".

## [0.1.22] - 2026-10-17

### Added

- About two hundred operations that Forward's Go SDK covers and this one did not: access
  control, organizations, user tokens and roles, SAML, audit logs, trusted certificates,
  licensing, jobs, backups, banners, collectors and their settings, controller- and
  cloud-managed setups, custom command groups, device discovery, Infoblox, ServiceNow and
  Rapid7, org data files, performance metrics, scorecards, cloud objects, the checks
  reports, snapshot progress, logs and retention, change-set commits and whole-device
  configurations, the NQE schema and assists, and deployment artifacts. All are
  unpublished and described by hand. Some reads were run against a read-only account;
  the rest, and every write and admin route, are from Forward's source and say so.
- Per-service methods for the hand-written groups among them: `snapshots.progress()`,
  `process_estimate()`, `processing_queue()`, `logs()`, `collection_log()`,
  `collection_exceptions()`, `favorite()`, `set_note()`, `retention_policy()`,
  `set_retention_policy()` and `preview_retention()`; change-set handle
  `commit_detail()`, `edit_commit_note()`, `restore_commit()`, `restore_commit_as_new()`,
  `delete_commit()`, `duplicate()` and the four device-configuration calls; `ai`'s NQE
  assists; `nqe.schema()` and `run_metrics()`; `nqe.repo.source_by_id()`; and
  `client_software.deployment_artifacts()`.
- Six query variants of routes already covered: users with their roles and with their
  two-factor status, the atlas by location, a collector task with its sub-tasks, and the
  CVE index's metadata. Four were read against a read-only account.
- Fields the Go SDK reads that were missing: who created and last updated a classic
  device, the controllers and managed devices in a connectivity result, and the Azure,
  GCP and AWS cloud-account fields.
- `spec/unpublished.yaml` is checked for repeated keys. YAML keeps the last of two equal
  keys, which had silently dropped operations when two drafts described one path.
- `error.endpoint_not_served` and `error.account_locked` on API errors: a 404 for a route
  Forward does not map (not a missing resource), and a 401 for a locked account (not a
  wrong credential).

### Fixed

- A job's `cancelLink` is put in the path as Forward gave it. Forward hands it out already
  percent-encoded, and encoding it again made Forward answer 400. Found by the Go SDK
  against a live instance; a parameter marked `x-forward-pre-encoded` is now left as it is.
- `collector_tasks.stop_collector_task()` always sent an empty `action`, which Forward
  refuses; the bare `?action` in its route is now the caller's to set.
- A create is retried after Forward's rate-limit 429 ("Rate limit exceeded"). That limiter
  refuses before the request reaches its handler, so repeating it cannot do the work twice;
  only idempotent requests were retried before, so a create under a lockout failed at once.
  Any other 429 (the one-active-chat refusal is one) and every other retryable status still
  leave a create alone, since they may follow a processed request.
- A bare key in a dispatch string (`?action=duplicate&targetNetworkId`) is replaced by the
  caller's value instead of being sent twice.
- The NQE schema model read a type's `deprecated` as a string; Forward sends a flag there
  and the advice only on fields.
- A path parameter of `.` or `..` is refused. Dots are not percent-encoded, and the HTTP
  client collapses such a segment, so a device named `..` addressed its parent route (a
  per-device call went to the network). Names that merely contain dots are unaffected.
  Found by comparing with the Go SDK, which fixed the same thing.

## [0.1.21] - 2026-10-10

### Added

- `snapshots.upload()` streams its archives from disk. It read each whole into memory,
  and the multipart body then held them again, so a multi-gigabyte archive cost twice
  its size. A 400 MiB upload now moves the process's peak memory by 3 MiB. Retries are
  unchanged: an upload is still retried only on a connection error, before any of the
  body has gone out.
- Progress for the calls long enough to look hung, all optional, all plain functions
  called synchronously, and a callback that raises is logged and ignored rather than
  aborting the transfer: `upload(on_progress=)` and `export(on_progress=)` /
  `download(on_progress=)` take `(bytes_done, total_or_None)`, and
  `wait_until_processed(on_poll=)` takes `(snapshot, elapsed_seconds)`.
- `snapshots.collect()`: start a network collection, wait for the task to succeed, and
  return a `CollectionRun` with the new snapshot id. The collector task carries no
  snapshot id, so it is found by comparing the network's newest snapshots before and
  after, ignoring predictions. A failed, timed-out or cancelled task raises
  `ForwardExecutionError`; `wait=False` returns once queued; `on_poll(task, elapsed)`
  reports the task. Replaces the start-and-poll loop field scripts were writing. Forward
  marks the task succeeded and creates the snapshot in the same step, so the post-success
  wait for the snapshot is short; it can create one even when every device failed and the
  task ended `FAILED`, which the error does not look for. Checked against Forward's source
  and recorded response shapes, not a live collection, which would change a real network.
- A device's own collector, a preview: `collectorId` is declared on classic devices
  and on CLI, SNMP and HTTP endpoints (create, patch and read), so it is typed on a
  read and documented for a write. Forward binds it but leaves it out of its API
  description; the Go SDK session found it in the server source. The value is the
  collector's number, `"C3"` or `"3"`. To add fields to schemas Forward publishes
  without redefining them, `spec/unpublished.yaml` has an `x-extend-schemas`
  section, and the build fails if Forward ever publishes one of those fields, so an
  entry cannot go stale. Reads carry it only when a collector is set (the read response unwraps a metadata
  record that omits it when null; confirmed in source, not seen live because no device on
  the network I could read had a collector set).
- Listing properties, unpublished: `configuration.get_org_config_values()`,
  `get_global_config_values()` and `get_org_scoped_config_values(org_id=)`, each with
  the five filters Forward defines (`OFF`, `CONFIGURABLE`, `CONFIGURED`,
  `OVERRIDDEN`, `NONDEFAULT`) and no default of their own, since the routes disagree
  about it. `describe_properties()` combines three listings into each property's
  effective value and its source (`org`, `global` or `default`); Forward reports no
  source itself. Verified live: 15 org, 6 global and 175 default out of 196.
- `snapshots.export()` and `download()` take `include_devices`, `exclude_devices`,
  `obfuscation_key` and `obfuscate_names`, selecting Forward's subset export. That
  operation was in the API description and had a request builder, but nothing on the
  client reached it. Verified live: one device's subset was a real 51 MB, 72-file
  archive, and Forward's refusal of an empty subset surfaces as a 400.

### Fixed

- `snapshots.export()` and `download()` failed with `HTTP 406: no response body` on some
  Forward builds. The SDK asked for `application/octet-stream`; those builds answer 406 to
  that and to `application/zip`, and serve `*/*` or no Accept header. The API description
  names no media type for the export, so the SDK now asks for anything. Found by the ATOS
  field script, which had been patching the constant at runtime. Reproduced only on their
  build: the test network accepted either header. The three raw-file reads
  (`snapshots.file()`, `snapshots.exceptions_text()` and `devices.file()`) asked for
  `text/plain` with only JSON as the alternative; they now prefer text and accept
  anything, as a precaution for the same reason. That was not seen to fail.
- A 406 with no body now says what was refused (`Accept: <header>`) instead of
  "no response body".

## [0.1.20] - 2026-09-29

### Added

- `snapshots.exceptions(snapshot_id)` and `snapshots.exceptions_text(snapshot_id)`,
  unpublished: the exceptions Forward raised while processing a snapshot. The first
  reads the JSON view, merging identical stack traces into `SnapshotException`
  entries with their `exception_type`, `occurrences` and `devices`; the second is the
  same as one plain-text dump. `PARSING` and `MODELING` exceptions belong to devices,
  the other types are snapshot-wide. Parser-equivalence failures surface here, which
  an earlier NQE integration had been reading with raw requests. Needs
  the network's `DEBUG_SNAPSHOTS` permission. Verified live on fwd.app (reachable
  and empty on two snapshots; non-empty parsing is covered by unit tests).

### Fixed

- `nqe.repo.queries(path=...)` returned entries with an empty `path`. Forward answers
  a path-filtered lookup with the query on its own (`CommittedNqeQuery`: `queryId`,
  commit counts, first and last commit, and the source when asked), and that type has
  no path field at all -- confirmed in the server source and on fwd.app. The SDK now
  fills in the path the caller asked for. `bundle()` and `source()` already tolerated
  the blank path; any other caller matching entries by path got nothing.

Dry runs and commits were also reported as needing work: a dry run was seen to
refuse a `title`, and a successful commit answers with an empty body. Forward's
dry-run request takes only `paths` and `accessSettings`, and its commit handler
returns nothing. The SDK already sends exactly those two fields and reads the new
commit id from the head, so nothing changed there; both are now pinned by tests.

## [0.1.19] - 2026-09-29

Versions 0.1.17 and 0.1.18 were numbered in the repository but never published;
everything they held is here.

### Added

- `networks.create_workspace()` now accepts `devices`, `cloud_accounts`, `vcenters` and
  `omissions`, matching the full `POST /networks/{networkId}/workspaces` request body.
  Previously only `name` and `retention_days` were exposed, so every workspace forked the
  parent network's *entire* device set -- there was no way to scope a workspace to the
  handful of devices actually in a change window, which is the feature's whole point.
- `client.collectors.create_collector_account(body={"collectorName": ...})` and
  `.delete_collector_account(collector_name=...)`, unpublished: registers/removes a
  collector account for the org -- the same call Settings > Collectors > Add collector
  makes in the UI. There was previously no way to provision a collector from the SDK at
  all; a first-time registration required a human in the UI. The response's
  `authorizationKey` is the one-time install key (`username:password` when the org is on
  the V2 auth-key format, a base64 protobuf blob on V3) and cannot be fetched again after
  creation.
- `client.collectors.upgrade_collector(collector_name=...)` and
  `.upgrade_collectors()`, unpublished: start a remote upgrade of one collector, or of
  every online collector in the org that supports remote upgrade and auto-start (the
  latter returns the names it queued). Needs `MANAGE_COLLECTORS`. The single form
  refuses a collector it cannot upgrade -- 400 when it is offline, never connected, not
  remotely upgradeable or already current, 409 when an upgrade is already running --
  while the org-wide form skips those and upgrades the rest.
- `client.client_software.download(destination, type="HEADLESS_LINUX")` and
  `get_client_package(type)`, unpublished: download a Forward client package -- the
  headless collector above all -- as the signed-in user, so a network-scoped API token
  can fetch its own collector instead of a person clicking through Software Central.
  `download` saves to a file (or into a directory under the server's file name, e.g.
  `fwd-unix-26.9.0-18.tar.gz`), writes through a `.part` file so a failed download never
  leaves a truncated archive, and returns a `ClientPackage` with the name, size and
  SHA-256 of what it saved. It reports the release it got rather than checking a pinned
  one: the package is whatever the server runs. fwd.app serves every type; an on-prem
  appserver serves only the Windows and Linux installers and 400s the headless ones.
- `snapshots.invalidate(snapshot_id, reprocess=...)` and `snapshots.reprocess(snapshot_id)`,
  unpublished: rebuild a snapshot's model in place from its collected data under the
  org's current settings, the way a parser or modelling change (a new data-model
  feature, a parsing mode) reaches data already collected. The snapshot keeps its id
  and cannot answer queries until processing finishes; both return a
  `SnapshotStateChange` and do not wait, so follow with `wait_until_processed()`.
- `nqe.repo.bundle(entry, commit_id=..., overrides=...)` and the pure
  `forward_sdk.nqe.bundle_sources()`: run a library query with some of its imported
  modules replaced, before committing anything. Every other module is read at the
  pinned commit and the whole closure is merged into one self-contained inline
  query, with each module's top-level names prefixed so private helpers that share a
  name stay distinct. Inline source could not do this before: Forward resolves an
  inline query's imports against head (sync) or not at all (async), with no way to
  pin them. Anything the token-level rewrite cannot rename safely raises
  `NqeBundleError`. Found when a hierarchy fix three imports deep had to be
  performance-tested against its baseline without committing it; a bundle of the
  unchanged commit returned rows byte-identical to that commit run by ID.
- `busy_timeout` on `ai.start()`, `ai.ask()` and a conversation's `ask()` /
  `ask_and_wait()`. Forward answers one question per user at a time and refuses the
  next with a 429 ("Please wait until 'conversation-212' is done processing"); the
  question was never accepted, so it is safe to repeat, but the transport retries no
  POST. With `busy_timeout` the SDK waits its turn (every five seconds, or after
  `Retry-After`) instead of raising `ForwardRateLimitError`. Default `0`: unchanged.
  Found when a webhook's remediation chat landed while a research chat was thinking.

### Fixed

- `FORWARD_VERIFY_TLS` now also takes the path to a CA bundle file or directory,
  which is what a self-hosted deployment with a private CA needs; it was read as a
  boolean only, so a path silently meant "verify against the system trust store"
  and failed on the private root. `true`/`false` (and `1`/`0`, `yes`/`no`,
  `on`/`off`) keep their meaning; any other value must be an existing path, or
  `from_env()` raises `ForwardConfigurationError` instead of guessing. A CA path
  passed as `verify=` is checked for existence at construction too.
- A CA path in `verify` is handed to httpx as an `ssl.SSLContext`, so it no longer
  raises httpx 0.28's `` `verify=<str>` is deprecated `` warning.

## [0.1.16] - 2026-09-17

### Added

- Raw snapshot artifacts, unpublished: `client.snapshots.files(snapshot_id)`
  lists every file Forward stored for a snapshot, and `.file(snapshot_id,
  file_name)` reads one -- unlike a device's own files, these need not belong
  to a modeled device, useful for cloud integrations needing artifacts such as
  GCP's `cloud_instances.gen`. Closes a gap `docs/snapshots.md` had documented
  by name (`client.snapshots.files`/`.file`) since it was written; verified
  live by listing and reading a real collected file, and confirming an unknown
  name 404s as `ForwardNotFoundError`.

## [0.1.15] - 2026-09-16

### Added

- Connectivity tests, unpublished: `client.connectivity_tests` starts and stops
  an on-demand reachability/authentication probe against a classic device or a
  network endpoint (`start`/`stop`, one name or a `DeviceSet`, dispatched to
  the endpoint variant by a fixed query on the same path), reads the result
  Forward already publishes for scheduled collection (`SourceConnectivityResult`),
  and reads the same result broken into its six phases -- connection,
  authentication, type discovery, setup, authorization, query -- each a
  discriminated union generated as a `RootModel`, so `phase.root` gets the
  concrete phase. Requested by the change-demo integration, which found the
  GUI's "Test connectivity" button backed by no SDK surface at all. Verified
  live: a device tested end to end through all six phases, an endpoint tested
  through the dispatched variant, both singly and in bulk; nothing is left
  behind since starting or stopping a test never touches a snapshot.

## [0.1.14] - 2026-09-12

### Added

- Security analysis, unpublished and previously undocumented: security zones
  (`client.security_zones`), full CRUD over saved security-matrix filters and
  running the matrix itself (`client.security_matrix_filters`,
  `client.security_matrix`), resource-pool analysis and pairwise connectivity
  (`client.resource_pools`), blast radius including the host-centric variant
  and its XLSX report (`client.blast_radius`), and internet exposure with the
  per-scanner exposed-hosts listing (`client.internet_exposure`). Resource
  pools are a new three-way discriminated union (`DEVICE_ZONE`/`ON_PREM`/
  `CLOUD`); blast radius reuses the published `LocationFilter` union already
  in the SDK. Verified live: filter created, matrix run, deleted; blast radius,
  resource-pool analysis, and internet exposure read on the local instance's
  real snapshot; the XLSX report streamed and its bytes confirmed as a genuine
  workbook.
- Dashboards and NQE panels, unpublished: `client.dashboards` (list, defaults,
  create, get, update with a whole-layout replace, delete, remove panels from
  every dashboard, display settings) and `client.nqe_panels` (list with usage,
  create, patch, delete one or many, metric values and a metric preview over an
  execution's result). Requested by the change-demo integration in its fourth
  report. Shapes from Forward's controllers; verified live with a dashboard and
  a panel created, embedded, unembedded and deleted. The metric-value reads are
  gated by an org property an org admin cannot set, so those two were verified
  against the source rather than a live instance.
- `execution.result_key()`: the `R_` key naming an execution's result, which
  the metric reads take. Forward's published execution status omits it; the
  variant its UI reads (`?for=ui`) carries it.
- Synthetic devices, the unpublished remainder: `backdate_*` on every family
  (apply staged changes to an existing snapshot, invalidating it),
  `compute_*_connections` on the families that accept an NQE query
  (a preview of what the query produces, with failure in the body),
  `l2vpns.add_l2_vpns` (batch add), and
  `internet_node.get_internet_connection_suggestions`. Two families had no
  published surface at all: adjacent networks (`client.adjacent_networks`, full
  CRUD and connection filtering) and T-API optical containers
  (`client.tapi_network_containers`, hand-written because a container is
  created from uploaded documents). Verified live in a scratch network that
  was deleted afterwards; the backdate routes were confirmed to reach their
  handlers without invalidating anything.

### Fixed

- `device_tags.list()` returned `["tags"]`. Forward wraps the listing as
  `{"tags": [...]}`, published in the description, and the SDK read the payload
  as a list, which yielded the envelope's keys. Both forms, with and without
  devices, now return the tag records.
- `device_tags.add_to_devices()` and `remove_from_devices()` sent a bare array.
  Forward takes `{"devices": [...]}`, also published, and refused with "Cannot
  deserialize value of type DeviceSet from Array value". Both reported by the
  change-demo integration in its fourth report. Verified live with a tag
  created, applied to a device, removed and deleted.

  Both had tests, and both tests asserted the wrong shape, because fixture and
  parser were written from one assumption. The description had the right shape
  all along; nothing compared the SDK's bodies to it.

### Changed

- The conformance test now validates the request bodies that hand-written
  builders assemble against the declared schema, structurally: type, key
  names, required keys the builder is responsible for, and enumerations the
  builder chose. Bodies had been excluded on the grounds that a synthesized
  payload proves nothing about content, which is true and beside the point: an
  array where the description declares an object is wrong whatever it holds.
  Reverting the device-tag builder makes the new check fail, so it would have
  caught this on the first release.

## [0.1.13] - 2026-09-12

### Added

- Deployment configuration on `client.configuration`: list every deployment
  property, and read, set or clear one. The third scope beside org and
  global, and the only route to properties such as `OUTBOUND_CONNECTIONS`,
  which gates webhook creation, and `PROBE_LLM_AVAILABILITY`, which makes
  Forward AI appear on a self-hosted deployment. Keys come back in upper case
  here, unlike the org routes; `config_value()` reads either. Verified live,
  including a write of a property's current value back to itself. Reported by
  the change-demo integration as the last item of its third report.

## [0.1.12] - 2026-09-11

### Fixed

- `nqe.repo.publish` with a dry run refused every clean change. Forward's dry
  run returns `newErrors` as a map from every path examined to that path's
  diagnostics, and a path that compiles maps to an empty list; the SDK read the
  map's size as an error count, so a changed query that compiled was refused as
  "1 new error". The recommended path, dry run before commit, could therefore
  not publish a changed query at all. Older than any of the reports: the line
  dates from the NQE layer's first commit, and its test fixture was a list, the
  shape the parser believed, so the two agreed while both were wrong.

  Diagnostics are now read by severity, as Forward's own commit dialog reads
  them: an `ERROR` refuses the publish and puts Forward's message and the path
  in the exception, since diagnostics like "Mismatched input 'this'. Reminder:
  record fields are comma-separated." are what the caller needs to see; a
  `WARNING` does not block and is returned on `CommitReport.warnings`. Verified
  live: a broken edit is refused quoting the diagnostic with no draft left and
  the library unchanged. Reported by the change-demo integration in its third
  report, found while verifying the previous fix.

### Added

- `devices.upsert_classic()`, which runs Forward's batch upsert and then reads
  the same names back, returning the devices as stored. The upsert itself
  answers 201 with nothing worth reading, so confirming what was written took a
  second call every consumer had to write. Verified live; a second run with the
  same manifest returns the same devices.

## [0.1.11] - 2026-09-11

### Fixed

- `nqe.repo.dry_run` drops paths with nothing staged and retries, exactly as
  `commit` does. A dry run is the same request with a flag and Forward refuses
  it for the same reason, so `publish(dry_run_snapshot_id=...)` raised on an
  unchanged corpus where `publish()` alone reported it. The documented
  recommendation to dry-run before publishing and the no-op case could not be
  used together. Reported by the change-demo integration in its third report
  and verified live: 23 unchanged paths with a dry run now publish as 23
  skipped, nothing raised, no drafts left.

## [0.1.10] - 2026-09-11

### Added

- `client.user_events.stream()`, the calling user's live events as Server-Sent
  Events, parsed into typed `UserEvent` values with keepalives consumed. It is
  the only source of per-device collection progress; polling a collector task
  gives the task, not each device. Verified live: a change set created and
  deleted while subscribed arrived as `CHANGE_SET_DELETED` with its id. The
  parser is pure and shared by both clients.
- `client.cloud_accounts`: seventeen operations for cloud collection sources,
  list, create, update, delete, credential rotation, sub-account discovery
  before and after creation, connectivity tests, the AWS assume-role external
  id, and the region and environment lookups. Bodies are selected by cloud
  type and the per-type fields are documented on each schema; secrets are
  accepted on input and never returned. Verified live for the reads.

That completes the change-demo integration's second report. Everything Forward
serves for Predict, credentials, collectors, cloud sources and live events is
now an SDK call.

## [0.1.9] - 2026-09-11

### Added

- `client.snmp_credentials`: list, create, update and delete a network's SNMP
  credentials, which the published description leaves out although classic
  devices reference them by id. Verified live with a credential created,
  renamed and deleted. Secrets never come back: the community string and V3
  passwords are returned as the numeric id of the stored secret.
- `client.collector_binding`: which collector serves a network, its connection
  and health status, its version and update state, plus binding and unbinding.
  The published `/collector/status` is the deprecated busy flag; this is the
  route a pre-flight wants. Verified live, where the collector reported
  `CONNECTED` and `UNHEALTHY`. Its `createdAt` is epoch milliseconds, which the
  new response error caught on the first live call.
- `snapshots.list(exclude_triggers=[...])`, applied after the response since
  Forward does not filter by trigger, with the limit applied after filtering so
  the answer is not a short page.

### Noted

- The second gap report from the change-demo integration, written against
  0.1.7, listed the unchanged-corpus publish failure and the predicted-snapshot
  default as still open. Both are fixed in 0.1.7 and verified again here on the
  published package: 23 unchanged paths publish as 23 skipped, and predictions
  are excluded by default. It also asked for a classic-device upsert, which the
  SDK has had all along as `classic_devices.put_classic_devices()` and the
  per-device `put_classic_device()` and `patch_classic_device()`, generated from
  the published description under Forward's operation names.

## [0.1.8] - 2026-09-11

### Added

- The rest of Forward Predict's surface, 51 more unpublished operations, so
  everything the diff and change-set controllers serve is reachable. Nine
  firewall object listings, which return the scoped identifiers the rule
  writes expect. Four Forward AI assists. BGP advertisement injection,
  withdrawal, restore and diffs. The change-set directory tree, with directory
  paths percent-encoded for you. And `client.snapshot_diff_details` for every
  remaining diff view: check, file, device and cloud-object diffs, per-device
  interface, ACL, NAT, routing, ARP and MAC entries, topology, VLANs and the
  four connectivity views. All verified against a live instance of the current
  build, writes included: a directory created, renamed and deleted; a BGP
  route injected, reported as `INJECTED`, restored and gone.

  The curated `snapshot_diffs` service keeps the summaries and the connectivity
  wait; the details service is generated from the description like every
  published group. An NQE diff over the data model reaches the same per-device
  differences with columns of your choosing, and the Predict page says when
  each route is the better one.

### Fixed

- A positional enum alias in the public models is resolved from the field that
  uses it rather than from a literal number, which shifted the moment an inline
  enum was added earlier in the description.

## [0.1.7] - 2026-09-11

### Added

- Forward Predict, as five new groups of unpublished operations: 50 in all,
  described from Forward's server source and verified against a live instance
  of the current build. Requested by the change-demo integration, which had
  been reaching them through a raw request helper.

  `client.change_sets` covers the rehearsal loop with a handle per change set:
  create against a base snapshot, stage device commands as plain text, validate,
  commit, `predict_and_wait()` for the processed predicted snapshot, checks, and
  delete. `client.snapshot_diffs` compares two snapshots: subnet connectivity
  with `wait_for_subnet_connectivity()` for the asynchronous computation,
  vulnerability and routing-loop counts, their bidirectional views, a file
  summary, and `counts()` for every per-area count at once.
  `client.firewall_predict` holds the structured security-rule edits PAN-OS
  needs, since CLI-driven Predict does not work there. `client.webhooks` and
  `client.configuration` round it out, with `config_value()` to read a
  configuration response whatever its key.

  The traps a consumer met while working around these are encoded rather than
  documented: `note` is required on predict and commit, the bulk delete key is
  `changeSetIds`, the create body carries no `networkId` because Forward
  rejects unknown properties, and the first connectivity read after a
  prediction returns zeros that mean "not finished". See the new "Rehearsing a
  change" page for the ones a signature cannot carry, including the global
  configuration route reporting a default that the org route contradicts.

  Two claims in the consumer's notes were wrong and are corrected here: the
  create body must not carry `networkId`, and an omitted webhook network list
  is a 400 rather than a server crash.

- `HAND_WRITTEN_TAGS` is now one list, on the operation definitions module,
  read by the service generator and the coverage test alike, so the two cannot
  disagree about which groups are generated.

### Fixed

- The unpublished-endpoints page said the NQE execution request's sort and
  filter fields were absent from the published description. They are in it.

- `nqe.repo.publish` no longer raises when nothing has changed. Forward
  terminates its rejection with a full stop, `User has no changes at the
  following paths: /a/q1, /a/q2.`, and the parser kept it, so the last path read
  as `/a/q2.` and matched nothing. The caller then stripped every path but that
  one and retried a commit Forward refused for the same reason, and the second
  refusal escaped. Re-running an idempotent publisher with nothing to publish is
  the normal case in a pipeline, and it reported failure. A single-path commit
  was affected too, since that path is also the last one.

  A second refusal of the stripped set is now also read as a no-op rather than
  raising, so a message this parser cannot read cannot turn a no-op into an
  error again. Found by reading Forward's own source, which builds that string,
  and confirmed on an instance of the current build: re-publishing a committed
  query's own source returns a report with it skipped, commits nothing and
  leaves no draft behind.

### Changed

- `latest_processed` and `latest_processed_id` exclude predicted snapshots.
  Forward creates and processes one for every Predict run, so on a network using
  Predict the newest processed snapshot is very often a prediction rather than a
  state the network was ever in, and basing a change set on one predicts a
  change against a change. Pass `include_predicted=True` for the old behaviour.

  The filter excludes `PREDICT` rather than requiring `COLLECTION`. A reprocessed
  snapshot reports `REPROCESS` and is real collected data, and on one live
  network 20 of 43 processed snapshots were reprocessed; requiring `COLLECTION`
  would skip those and select the previous collection, which during a rehearsal
  is the snapshot taken while the change was still applied. Reported by the
  change-demo integration, which had hit exactly that.

  Confirmed against a Predict-enabled instance: on a network there, 4 of 5
  processed snapshots were predictions, so the previous default picked one four
  times in five.

## [0.1.6] - 2026-09-11

### Added

- Paging no longer reports a stall on a query whose rows are identical. The
  guard compared each page's first and last row, so `select {n: 1}` produced the
  same signature on every page whether the offset advanced or not, and raised
  "paging is not advancing" at `repeat_limit * page_size` rows on a query that
  was paging correctly. A page whose first and last rows match is now skipped as
  carrying no evidence, and the message names the other possibility.

  Reported as a Forward-side cap at 250,000 rows. It is not one: 250,000 is the
  default `repeat_limit` of 25 times a 10,000-row page. Verified against a
  545,464-row result, which now pages to completion in 55 pages, and where
  Forward returns 3 rows at offset 545,461 and 0 at 545,464, so the offset is
  honoured to the last row.

  A genuinely stalled server returning uniform rows is no longer diagnosed by
  this guard. It still terminates, bounded by `max_rows`, `max_pages` and the
  reported total.
- A failed NQE query now says what was wrong with it. Forward's message is the
  fixed string "Error encountered while executing the NQE query" for every
  failure, whatever went wrong; the detail lives in a separate `errors` list
  that the SDK carried on the exception but left out of its message, so every
  query failure read identically in a log. Up to three diagnostics, with line
  and column, now reach the message, and the full list stays on `query_errors`.
- `CounterSnapshot` reads as a mapping, so `dict(snapshot)` and `**snapshot`
  work. It always had `as_dict()`, but nothing signalled that, and a consumer
  who tried the obvious thing concluded it could not be serialized.
- `error.denial` on an API error, which says what kind of refusal it is. Read
  from Forward's server source rather than inferred: its access enforcer sets
  `reason` to `null` on every refusal, so no code distinguishes a missing
  permission from an unlicensed feature from a setting switched off, but its
  wording does. Six kinds are recognised, each from the enforcer's own format
  string. This is prose rather than a contract, so it is documented as something
  to show an operator rather than something to branch on.

  This narrows a question the SDK previously called unanswerable. Denials remain
  indistinguishable by status code; they are not indistinguishable in practice.
- `use_latest_data_files` on `nqe.execute()`. A published field on the execution
  request that the SDK never sent, so a caller could not evaluate a query
  against the most recently uploaded data files instead of the versions the
  snapshot captured.
- `snapshot_cache_ttl="lifetime"`, which resolves a snapshot once and keeps that
  answer for the life of the client. A number of seconds was the wrong shape for
  the case the setting was added for: a run that has pinned one point in time
  does not want the answer to change underneath it, and a TTL expiring mid-run
  lets the next resolution return a different snapshot, so the run straddles two
  moments with nothing raising and the data real on both sides.

  Seconds remain right for repeated independent reads, and the documentation now
  says which shape suits which caller rather than leaving it to be discovered.
  `"lifetime"` still yields to an upload through the same client, because that is
  an event that makes the answer wrong rather than merely old. Suggested by the
  Nautobot integration, whose own cache is lifetime-scoped for this reason.

## [0.1.5] - 2026-09-09

### Changed

- The rate-limiting documentation now describes Forward's actual limiter, read
  from the server source rather than inferred from a plugin's constant. Three
  corrections matter. The budget is per authenticated user per minute, not
  per account, per host or per client, so every process using one set of
  credentials spends from one allowance. Exceeding it does not slow a request,
  it blocks the user for a lockout of one to sixty minutes, answered with 429
  and a `Retry-After` carrying the remaining block. And the ceiling is an org
  setting defaulting to 2000 and adjustable from 1 to 10,000, disabled entirely
  by default on self-hosted deployments, none of which the SDK can query. The
  `"auto"` default of 1800 is unchanged but is now described as headroom
  against a default rather than as a reading of your ceiling.

### Added

- `to_api()` on `RepositoryQuery` and `DraftChange`. These are frozen
  dataclasses rather than pydantic models, so they never had `model_dump`, and a
  consumer calling it saw their query index come back empty instead of failing:
  their normalisation swallowed the `AttributeError`, and an empty library is a
  plausible answer, so the symptom surfaced two calls later. The method is named
  to match `ForwardModel.to_api` so serializing something the SDK returned does
  not require knowing which of the two kinds it is.

  Note also that `forward_sdk._generated.models` declares its own
  `RepositoryQuery`, the wire schema these are built from. That one is a
  pydantic model and is not what the library methods return. The docstrings now
  say so.
- `ForwardResponseError`, so a response the SDK cannot parse stays inside the
  exception tree. A body that failed validation previously raised pydantic's
  `ValidationError`, which is not a `ForwardError` and therefore travelled
  straight through every consumer's error handling: a sync died with a
  validation traceback in a job log rather than a failure it could classify and
  report. Reported by the NetBox integration, which hit it on a `Network`
  missing `orgId`.

  It carries the unparsed `payload` and the `model_name` the SDK tried to build,
  and keeps the original `ValidationError` as `__cause__` for per-field detail.
  The wrapping is done once on the model base rather than at the 118 call sites
  that parse a response, because a caller's `except ForwardError` has to cover
  every one of them or it covers none.

  Required fields are unchanged and stay strict. They come from Forward's own
  generated description, and a model with a hole in it would carry a wrong
  response silently into whatever the caller writes next. The exposure is also
  smaller than it looks: 170 of 276 models require at least one field, 379 in
  total, and `SnapshotInfo`, `Device`, `NqeRunResult` and `ApiVersion` require
  none. The live suite passes unchanged against fwd.app, so real traffic carries
  what the description promises on every path it covers.
- `snapshot_cache_ttl`, an opt-in cache for snapshot resolution, off by default.
  Covers `latest_processed` and `latest_collected_id`, keyed by the exact
  question so two tag scopes stay two answers, and cleared when an upload
  through the same client makes it wrong. `client.snapshots.clear_cache()`
  handles what the SDK cannot see.

  It exists for the rate limit rather than for latency. Forward's budget is per
  authenticated user and exceeding it blocks the user, so a sync resolving a
  snapshot once per slice across a thread pool spends a large share of an
  allowance on a question with one answer. It stays off by default because a
  stale snapshot does not raise, it returns real data from the wrong moment, and
  only the caller knows how long "latest" should stay true.
- `.github/workflows/live.yml` runs the live tests weekly against a configured
  instance and opens an issue on failure. The unpublished endpoints have no
  generated description to check against, so nothing in CI could notice Forward
  changing one of their shapes; every such defect so far was reported by a
  consumer whose sync broke.
- Six live tests under `TestShapesWithNoCiBackstop`, each pinning a shape that
  has been wrong at least once: rows surviving unrewritten, one page agreeing
  with all rows, committed source reaching only from a concrete commit, source
  without a path being refused before it is sent, a query carrying its commit,
  and the current user parsing.

## [0.1.4] - 2026-09-07

### Added

- `nqe.diff_page()`, one page of a snapshot diff, the counterpart to `run()`
  for diffs. `diff()` pages to completion, which is the wrong shape for showing
  an operator the first rows that changed: it fetches the whole diff to display
  fifty rows. Page guards cannot stand in, because a page ceiling raises rather
  than stopping, which is right for a ceiling and wrong for a limit. Requested
  by the NetBox integration, which was slicing a complete diff.

### Fixed

- NQE result rows are no longer rewritten. `rows()` and `stream()` stripped a
  `fields` wrapper that Forward never sends. Its serializer holds a row in a
  field it calls `fields` internally and writes the row's own entries at the top
  level, confirmed against the server source, the API description and a live
  instance. The stripping silently rewrote the result of
  `select {fields: {...}}`, dropping a level and a key name, and it could not be
  detected downstream because a row with one key named `fields` and the envelope
  it was mistaken for are identical on the wire.

  This also settles a shape disagreement reported by an integration: `run()` and
  `result_page()` never stripped, so asking for one bounded page returned
  different rows than iterating all of them. All four paths now agree.

- `nqe.repo.queries()` honours `path` and `with_source` at `head`. Forward
  ignores both there and returns the whole library without source, so a path
  filter looked applied and a source audit read every query as
  source-unavailable and passed vacuously. `head` is now resolved to its commit
  whenever either argument is used.

- `attempts_per_minute` counts intervals, not attempts. The window runs from the
  first attempt to the most recent, which spans one fewer interval than there
  are attempts, so the rate was overstated by `n / (n - 1)`: 100% at two
  attempts, 5% at twenty. The error was pessimistic, so a release gate comparing
  it against Forward's published ceiling could fail a build on a rate that was
  within the limit.

- Forward's error body is parsed on its own merits rather than on the
  `content-type` it arrives with. A proxy that rewrote or dropped the header
  turned a described denial into a bare status. That mattered because Forward
  exposes no endpoint for an account's entitlements, so a refusal's message is
  the only signal a licence-tier denial exists, and losing it fails silently:
  the denial looks like any other 4xx. A body that is not a JSON object still
  parses to nothing, so an HTML gateway page is unchanged. A test now pins that
  the message and the raw body reach the exception verbatim.

### Changed

- `nqe.repo.queries(with_source=True)` without a `path` now raises
  `ForwardConfigurationError`. Forward returns committed source one query at a
  time and rejects the combination with a message naming the parameters rather
  than the reason. Use `source()` for a single query's text.

## [0.1.3] - 2026-09-07

### Added

- `forward_sdk.nqe.enums`, the member names **NQE** accepts, generated from
  Forward's NQE data model rather than from the REST schema. 59 types, 659
  members, regenerated by the same sync that handles the OpenAPI description.

  This exists because the two are different namespaces, not one list lagging the
  other. NQE's `Vendor` has `AZURE` and `GENERAL_DYNAMICS` where the REST model
  has `MICROSOFT`, `GD` and `IBM`. NQE's `DeviceType` has 16 members describing
  what a device does; the REST model has 75 describing how it is deployed.
  Building a predicate from the REST names produces a query Forward rejects with
  *Unknown alternative*.

  ```python
  from forward_sdk.nqe.enums import members

  "AZURE" in members("Vendor")  # True
  "MICROSOFT" in members("Vendor")  # False, that is the REST name
  ```

### Changed

- `enum_one_of()` checks member names against the NQE data model, so a REST name
  fails locally with a message naming both namespaces instead of building a
  query Forward refuses. A type the data model does not cover is left alone.
- `enum_one_of()` no longer accepts a model class in place of the NQE type name.
  The NQE type name is not always the class name: `device.platform.os` has NQE
  type `OS` where the model class is `VendorOs`, and passing `VendorOs` fails
  with *Variable VendorOs not in scope*. This was added and withdrawn without
  ever being released.

### Documentation

- The NQE data model reference is cited with a URL that resolves, and named as
  the source for type and member names.
- How to run the live tests, and when they are worth running: after touching a
  predicate builder, a response parser, or anything under `spec/unpublished.yaml`.

## [0.1.2] - 2026-09-07

Everything here came from running the SDK against a real Forward instance
(26.8.4) for the first time. Seven defects, none of which any test suite in this
repository could have caught, because they were all wrong assumptions about what
Forward actually sends.

### Fixed

- `one_of()` produced invalid NQE for enum fields such as
  `device.platform.vendor`, failing at run time with *the type of lookup value
  Vendor is not equal to list element type String*. Added `enum_one_of()`, which
  emits `field == Vendor.CISCO`; `one_of()` is now documented as string-only.
- `nqe.repo.source()` always failed. Forward honours `path` and
  `with=sourceCode` only against a specific commit; asked at `head` it ignores
  both and returns the whole library without source. It now pins the commit.
- `publish()` could not create a query in a directory that did not exist yet,
  which Forward refuses. Missing enclosing directories are now created first.
- `discard()` could not remove a directory. Forward requires a trailing slash to
  create one and rejects it to discard one, so every directory a failed publish
  created was stranded.
- The `CurrentUser` shape was wrong: the account is nested under `user`, not
  spread at the top level.
- The Forward AI answer arrives as `finalAnswer` and is an object, not a string,
  so every message failed to parse. Added `answer_of()`, which reads whichever
  field a given deployment uses.
- Recorded that a repository listing returns a flat `lastCommitId` at `head` and
  a nested `lastCommit` against a pinned commit. Both are real; reading only one
  loses the commit pin.

### Confirmed against a live instance

- `contains` is rejected by Forward, so the predicate fix in 0.1.0 was necessary
  rather than cosmetic.
- The snapshot listing is genuinely unordered, in neither direction. Taking the
  first row of a one-row request, as the SDK once did, would have pinned a sync
  to an arbitrary snapshot.
- A resolved query path sends a full 40-character commit id to Forward.
- The dry-run report carries exactly the four fields modelled for it.

## [0.1.1] - 2026-09-07

### Added

- **Forward AI** (`client.ai`). Ask a question about a network in plain language
  and get an answer grounded in one snapshot, with the tools Forward used to
  reach it. A conversation stays pinned to its snapshot, so follow-up questions
  are answered against the same model as the first.

  This reverses an earlier decision to leave Forward AI out of scope. It is
  unpublished and gated twice over: absent from Forward's published API, and
  requiring the `AI_ALLOWED` organization property, so most organizations are
  refused with a 403. That refusal arrives as an ordinary
  `ForwardPermissionError` carrying Forward's own sentence rather than a status
  invented here.

- `client.nqe.repo.source(path)` returns a query's committed source, fetching
  with the flag a caller would otherwise have to remember, and failing loudly
  when Forward returns none. Previously `RepositoryQuery.source` was simply
  `None` when `with_source=True` had been forgotten, which reads like an empty
  query rather than a missing argument.

## [0.1.0] - 2026-09-07

First release.

### Added

- Every operation in Forward's API: 208 published, plus 11 endpoints Forward
  does not publish that real integrations depend on. All of them described, so
  responses are validated against a declared shape rather than read by hand.
- Synchronous and asynchronous clients with identical surfaces. The async one is
  the source; the sync one is generated from it, so their retry rules, poll
  loops and paging cannot diverge.
- NQE as the most developed surface: running a query inline or in the
  background, paging or streaming results, diffing across snapshots, and
  publishing queries to the library. Paging carries guard rails for the ways it
  fails in production: a result set that ends before its promised total, a
  server that stops advancing, a query larger than expected.
- Per-execution telemetry retained on the client, and request counters split by
  failure cause with an observed request rate.
- 364 models generated from the API description, tolerant of fields and enum
  values a newer Forward adds.
- Helpers for the work integrations were each doing themselves: loading `.nqe`
  files, stripping `@primaryKey`, inlining local imports, reading a query's
  column contract, and building escaped predicates.

### Notes

- Licensing, deployment and role-based denials arrive as the same status codes,
  so the SDK does not claim to tell them apart. It surfaces Forward's own
  explanation and a documented hint about what gates each group. See
  `docs/gating.md`.
- NQE result rows are `dict[str, Any]`. A query's columns are defined by the
  query, and column names are frequently not valid Python identifiers.
- Unpublished endpoints are isolated, described in `spec/unpublished.yaml` and
  marked in the operation table. They are stable and used in production, but a
  change to one would not appear in a spec diff, so this SDK's own tests are
  what guard them. See `docs/unpublished.md`.
