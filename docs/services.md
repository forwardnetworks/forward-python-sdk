# The API groups

Every operation in Forward's API is reachable from the client. Services are
grouped the way Forward's own documentation groups them.

## Curated services

These are hand-written, because they are where integrations spend their time.
Their methods have names chosen for readability and add behaviour the raw
endpoints do not, such as waiting for a snapshot to finish processing.

| Attribute | Covers |
| --- | --- |
| `client.networks` | Networks and workspaces, plus `client.version()` |
| `client.snapshots` | Snapshots: listing, health, upload, export, waiting |
| `client.devices` | Devices and their collected files |
| `client.device_tags` | Tags and their device membership |
| `client.nqe` | Running queries, and `client.nqe.repo` for the query library |
| `client.ai` | Forward AI, asking questions about a network in plain language |

See [snapshots](snapshots.md) and [the NQE guide](nqe/index.md).

## Generated services

Most of the remaining groups are generated, from Forward's API description and
from the hand-written `spec/unpublished.yaml`. In the table below,
`client.change_sets`, `client.snapshot_diffs`, `client.user_events` and
`client.tapi_network_containers` are hand-written instead. In the generated
groups, method names are the operation ids in Python casing: `getLocations`
becomes `get_locations`.

Published or unpublished is a property of each operation, not of the group.
Groups such as `client.checks`, `client.classic_devices` and
`client.endpoint_profiles` hold both, whatever their notes say. Published
operations map directly onto Forward's API documentation. Unpublished ones are
not in the description this line is generated from. Most have no Forward
documentation, and a generated method for one says "Unpublished" in its
docstring. Some are [published by Forward 26.11.2](unpublished.md#published-by-forward-26112);
the SDK's types for those come from the SDK's own description, and their
docstrings say so. More groups are listed under
[Brought over from the Go SDK](#brought-over-from-the-go-sdk).

| Attribute | Group | Notes |
| --- | --- | --- |
| `client.aliases` | Aliases | |
| `client.checks` | Checks | |
| `client.classic_devices` | Classic Devices | |
| `client.collection_schedules` | Collection Schedules | |
| `client.collector_tasks` | Collector Tasks | |
| `client.credentials` | Credentials | Admin role |
| `client.data_connectors` | Data Connectors | Admin role |
| `client.encryptors` | Encryptors | |
| `client.endpoint_profiles` | Endpoint Profiles | Admin role |
| `client.internet_node` | Internet Node | |
| `client.intranet_nodes` | Intranet Nodes | |
| `client.jump_servers` | Jump Servers | Admin role |
| `client.l2vpns` | L2VPNs | |
| `client.l3vpns` | L3VPNs | |
| `client.legacy_collection` | Legacy Collection | Deprecated by Forward |
| `client.network_endpoints` | Network Endpoints | |
| `client.network_locations` | Network Locations | |
| `client.network_topology` | Network Topology | |
| `client.path_search` | Path Search | |
| `client.system_administration` | System Administration | Licence, deployment, admin |
| `client.user_accounts` | User Accounts | Admin role |
| `client.vulnerability_analysis` | Vulnerability Analysis | Licence |
| `client.wan_circuits` | WAN Circuits | |
| `client.change_sets` | Change Sets | Unpublished; `PREDICT_MODELING` org property |
| `client.snapshot_diffs` | Snapshot Diffs | Unpublished; connectivity needs `LOCATION_CONNECTIVITY_DIFFS` |
| `client.firewall_predict` | Firewall Predict | Unpublished; `FIREWALL_PREDICT` org property |
| `client.webhooks` | Webhooks | Unpublished; writes need `OUTBOUND_CONNECTIONS` |
| `client.configuration` | Configuration | Unpublished; org admin or Forward support |
| `client.sase` | SASE | Zscaler setups: list, create, patch, delete and connectivity tests (unpublished) |
| `client.entity_decorators` | Entity Decorators | NQE entity decorators and decorations (unpublished) |
| `client.flow_trace` | Flow Trace | The GUI's flow-trace routes; undocumented, with no stability promise for the routes' behaviour |
| `client.snapshot_diff_details` | Snapshot Diff Details | Unpublished; per-area RBAC |
| `client.bgp_advertisements` | BGP Advertisements | Unpublished; `PREDICT_MODELING` org property |
| `client.change_set_directories` | Change Set Directories | Unpublished; `PREDICT_MODELING` org property |
| `client.network_maps` | Network Maps | Unpublished; read-only, `VIEW_NETWORK_MAPS`; see [Network maps](network-maps.md) |
| `client.predict_assist` | Predict Assist | Unpublished; `AI_ALLOWED` and `PREDICT_AI_ASSIST` |
| `client.predict_reference` | Predict Reference | Unpublished; Predict OS list and allowed commands per OS and protocol |
| `client.change_set_checks` | Change Set Checks | Unpublished; `PREDICT_MODELING` org property; edit a check, list NQE checks |
| `client.protocol_modeling` | Protocol Modeling | Unpublished; status, partitions and the debug blob need `MANAGE_PROTOCOL_MODELING` (network admin); affected devices need `PREDICT_MODELING`; the BGP, OSPF and config node reads and the change-set subset need only `VIEW_NETWORK_AND_SNAPSHOTS` |
| `client.performance_collection` | Performance Collection | Unpublished; collector upload and collector device list need a collector credential |
| `client.device_interfaces` | Device Interfaces | Published by Forward 26.11.2 as experimental; one device's interfaces |
| `client.device_diffs` | Device Diffs | Published by Forward 26.11.2 as experimental; per-device differences between two snapshots |
| `client.bgp_prefixes` | BGP Prefixes | Unpublished; `RP_PREFIX_SEARCH` and `PREDICT_MODELING`, licensed |
| `client.threat_exposure` | Threat Exposure | Unpublished; SECURITY licence facet, source-only |
| `client.edge_assets` | Edge Assets | Unpublished; source-only |
| `client.nqe_explain` | NQE Explain | Unpublished; internal routes, `VIEW_NQE_LIBRARY` |
| `client.snmp_credentials` | SNMP Credentials | Unpublished; device-credential permissions |
| `client.collector_binding` | Collector Binding | Unpublished; `VIEW_COLLECTORS` to read, collection settings to write |
| `client.cloud_accounts` | Cloud Accounts | Unpublished; collection-source permissions |
| `client.user_events` | User Events | Unpublished; any user |
| `client.adjacent_networks` | Adjacent Networks | Unpublished; collection-source permissions |
| `client.tapi_network_containers` | TAPI Network Containers | Unpublished; collection-source permissions; hand-written (multipart upload) |
| `client.dashboards` | Dashboards | Unpublished; network view to read, edit to write |
| `client.nqe_panels` | NQE Panels | Unpublished; `NQE_DASHBOARD_PANELS` to write, `NQE_DASHBOARD_METRIC_PANELS` for metric values |
| `client.security_zones` | Security Zones | Unpublished; `VIEW_SECURITY_ANALYSIS` |
| `client.security_matrix_filters` | Security Matrix Filters | Unpublished; `VIEW_SECURITY_ANALYSIS` to read, `EDIT_SECURITY_MATRIX_FILTERS` to write |
| `client.security_matrix` | Security Matrix | Unpublished; `VIEW_SECURITY_ANALYSIS` |
| `client.resource_pools` | Resource Pools | Unpublished; `VIEW_SECURITY_ANALYSIS` |
| `client.blast_radius` | Blast Radius | Unpublished; `VIEW_SECURITY_ANALYSIS` |
| `client.internet_exposure` | Internet Exposure | Unpublished; `VIEW_SECURITY_ANALYSIS` |
| `client.connectivity_tests` | Connectivity Tests | Unpublished; `TEST_COLLECTION_SOURCES` |
| `client.collectors` | Collectors | Unpublished; register, delete and upgrade collectors |
| `client.predict_verification` | Predict Verification | Unpublished; unit packet tests need the `UNIT_PACKET_TEST` org property, the model comparison needs `MANAGE_PROTOCOL_MODELING` (network admin) |

"Notes" says what is known to gate a group. It is a hint for interpreting a
refusal, not a guarantee; see [availability](gating.md).

### One name that misleads

`network_locations` returns the **organisation's** locations, not the sites
present in a given network. It is an address book that an org maintains and that
devices may reference, so it is neither scoped to the network you pass nor
limited to places that have equipment. On one live org it held 402 locations for
a 37-device network, 389 of them with no device at all.

If what you want is where a network's devices actually are, derive it from the
devices rather than from this list.

## Common conventions

**Network.** Any method taking `network_id` falls back to the client's network,
so you can set it once and stop repeating it.

```python
client = ForwardClient.from_env(network_id="101")
client.network_locations.get_locations()
```

**Snapshot.** When you omit an optional `snapshot_id`, the client's default
`snapshot_id` applies if you set one; otherwise the call runs against the
network's latest processed snapshot.

**Parameter names.** Query parameters use Python casing: `maxResults` becomes
`max_results`. Two of Forward's names are Python keywords, so `with` and `from`
become `with_` and `from_`.

**Bodies.** Generated methods that send a body take it as `body`, usually sent as
JSON. For a multipart operation such as `client.data_files.add_data_file`, `body`
maps each part name to its content: a dict is sent as a JSON part, and bytes, a
file object or a `(filename, content)` tuple as a file part. Form-encoded
operations take a mapping of fields, and octet-stream ones take bytes. Forward's
API reference gives the shape for published operations;
`spec/unpublished.yaml` gives it for the others.

**Streaming.** Methods whose response is not JSON, such as exporting the CVE
index, return an iterator of bytes.

## Brought over from the Go SDK

Forward's Go SDK covers a good deal of Forward's own surface that the
description this line is generated from leaves out. Some of those calls are
[published by Forward 26.11.2](unpublished.md#published-by-forward-26112). Each call below was ported from it and checked
against Forward's controllers; the calls marked *read* were also run against a
read-only hosted account, and everything else is **from source, not run**, because
that account cannot reach it or the call changes something. The calls are
described by hand in `spec/unpublished.yaml` (see [unpublished endpoints](unpublished.md)).

| Attribute | What it reaches | Seen live |
| --- | --- | --- |
| `client.access_control` | Access control groups, their network roles, device access labels | reads of the name lists |
| `client.organizations` | The signed-in org, and the Forward-admin view of every org | current org |
| `client.user_accounts` | Roles, API tokens, 2FA reset, bulk enable and disable | none (admin or own-account routes) |
| `client.saml` | The org's SAML settings | read |
| `client.audit_logs` | Which user called which mutating route | read |
| `client.trusted_certificates` | Org-wide CA certificates for collectors | none |
| `client.licensing` | Licences, tier and status, per-org licences | tier and status |
| `client.jobs` | Backend jobs: list active and completed, cancel | none (403) |
| `client.backups` | Backups and restore | none (not served on a hosted instance) |
| `client.banners` | Custom banners, system announcement, critical states | reads |
| `client.collection_settings` | Org and per-collector collection settings, performance collection | reads |
| `client.collector_binding` | Listing collectors, a collector's own metrics, resetting its key | reads |
| `client.network_collection` | A network's proxies, device statuses, collection metrics | metrics |
| `client.system_administration` | Forward-admin views of every network and user; supported orgs | none (403) |
| `client.endpoint_profiles` | The approved CLI commands | read |
| `client.classic_devices` | Connection types, glob resolution, tags and connection type | connection types |
| `client.cloud_accounts` | The AWS CAP credential | none |
| `client.configuration` | Clearing a global property default | none |
| `client.vulnerability_analysis` | Per-device vulnerabilities, deleting the CVE index | device list |
| `client.path_search`, `client.synthetic_devices` | Interesting-path queries; compatible NQE queries | compatible queries |
| `client.collection_sources` | Controller-managed and cloud-managed setups | reads |
| `client.custom_command_groups` | Extra CLI commands and OIDs collection runs | reads |
| `client.device_discovery` | Finding devices by scanning, including scheduled scans | reads |
| `client.integrations` | Infoblox, ServiceNow (incidents and CMDB), Rapid7, Tenable Security Center and Tenable VM scanners | Infoblox status, CMDB history, scanner lists |
| `client.data_files` | The org's data-file library and a network's use of it | reads |
| `client.performance_metrics` | Device and interface utilization and health | reads |
| `client.scorecards` | Scorecards, KPI categories and trends | reads |
| `client.cloud_objects` | Cloud objects and the files collected for them | reads |
| `client.checks` | The checks report (a spreadsheet), the per-category report, and ServiceNow incidents on checks | reports, incident lists |
| `client.snapshots` | Progress, estimate, queue, logs, notes, favourites, retention | most reads |
| `client.change_sets` | Commits, restores, copies, whole-device configurations | none (403) |
| `client.nqe`, `client.ai` | The NQE schema, slow-run metrics, and the four NQE assists | schema, metrics |
| `client.client_software` | Deployment artifacts | none (403) |

Three things to know before using them:

- **Secrets can come back.** By Forward's source, the Infoblox settings and the
  AWS CAP credential carry passwords, tokens or a client certificate in their
  GET responses. This has not been seen, since the account had none of them
  configured. Treat those models as sensitive and keep them out of logs. The
  ServiceNow settings and the ServiceNow CMDB configuration are the exception:
  Forward writes their stored secrets as `""`.
- **Some calls are destructive or admin-only.** Deleting an org, resetting 2FA,
  restoring a backup and deleting a commit cannot be undone. Admin routes answer
  403 unless the account holds the role; see [availability](gating.md).
- **The retention preview cannot run the cleanup.** `snapshots.preview_retention()`
  always sends `dryRun=true`, because the same route deletes snapshots without it.

## Security analysis

Forward's blast-radius, security-matrix and internet-exposure views sit
entirely outside the published API; only `client.vulnerability_analysis`
(CVE-driven device impact) is published. The group mirrors the app closely:

- **Security zones.** `security_zones.get_security_zones()` maps every device
  to its zones; `get_security_zone(device_name, zone_name)` gives one zone's
  VRFs, interfaces, subnets and a small topology sketch scoped to it.
- **Resource pools.** A `ResourcePool` is one of three shapes, chosen by
  `type`: `DEVICE_ZONE` (`device` + `zone`), `ON_PREM` (`devices` + `vrfs` +
  `subnets`), or `CLOUD` (`subnets` + `securityGroups`). It is the unit
  everything else here compares: the security matrix runs on a list of them,
  blast radius reads from one, and `resource_pools.analyze_resource_pool()`
  reports which device/VRF/subnet combinations a set of filters actually
  matches before you commit to a pool.
- **Security matrix.** `security_matrix_filters` is full CRUD over saved
  `{name, resourcePools, protocolExclusions, timeoutMins}` filters;
  `security_matrix.get_security_matrix(filter_id=...)` runs a saved one,
  `get_anonymous_security_matrix(body=...)` runs the same shape without
  saving it. Both return a `matrix[i][j]` of `connectivityLevel` plus a
  `sampleQuery` illustrating it, `NO_ROUTE` through `OPEN`.
- **Blast radius.** `blast_radius.get_blast_radius(body={"source": ...,
  "dstSubnets": [...]})` samples connectivity from one `LocationFilter`
  location to a set of IPv4 subnets. `source` reuses the published
  `LocationFilter` union (`DeviceFilter`, `HostFilter`, `SecurityZoneFilter`,
  and so on) already used elsewhere in the SDK. `get_host_centric_blast_radius`
  takes the same body and breaks the result out per destination host, with
  vulnerability counts when a scanner is configured; it shares its path with
  the plain form, dispatched by a fixed query Forward adds automatically.
  `get_host_centric_blast_radius_report` returns the same computation as an
  XLSX workbook, streamed like any other binary export.
- **Internet exposure.** `internet_exposure.get_internet_exposure()` lists the
  interfaces the internet node receives traffic on, or why that could not be
  computed (`error`, e.g. `PENDING_ADVANCED_REACHABILITY` -- trigger it with
  `client.snapshots.compute_advanced_reachability()` and poll). The exposed-
  hosts family hangs off the snapshot directly rather than the network:
  `get_internet_exposed_hosts(snapshot_id=...)` lists hosts reachable from the
  internet, with per-scanner vulnerability counts when Rapid7 or Tenable is
  connected; `get_internet_exposed_host_connectivity(snapshot_id, exposed_host_id)`
  samples the path to one of them.

Every result here can come back `timedOut: true` on a large or slow snapshot;
the shape you asked for is still there, just possibly incomplete.

## Synthetic devices

Forward models what it cannot collect as synthetic devices: the internet, other
sites' intranets, provider L2VPNs and L3VPNs, WAN circuits, encryptors, adjacent
networks and T-API optical networks. The published CRUD for the first six is
generated as usual (`client.internet_node`, `client.intranet_nodes`,
`client.l2vpns`, `client.l3vpns`, `client.wan_circuits`, `client.encryptors`).
The rest of the surface is unpublished and sits on the same services:

- **Backdating.** A change to a synthetic device applies to the network's next
  snapshot. `backdate_*(snapshot_id=...)` applies the changes staged since the
  last snapshot to an existing one and every newer one, which invalidates them
  for reprocessing. It needs both the collection-source and the
  snapshot-invalidation permissions.
- **NQE-derived connections.** An internet node, intranet node, L2VPN, L3VPN or
  adjacent network may carry a `queryId`: a committed library query whose rows
  define its connections, recomputed on each snapshot. `compute_*_connections(
  query_id=...)` previews what that query produces on the latest processed
  snapshot without saving anything. Failure is reported in the body
  (`error.status`, one of `NO_LATEST_SNAPSHOT`, `QUERY_MISSING`,
  `QUERY_RUN_ERROR`, `MISSING_REQUIRED_COLUMNS`, `COLUMN_DATATYPE_MISMATCH`,
  `INVALID_IDENTIFIER`), not as an HTTP error.
- **Batch add.** `client.l2vpns.add_l2_vpns(body=[...])` adds several L2VPNs
  without replacing the existing ones.
- **Suggestions.** `client.internet_node.get_internet_connection_suggestions()`
  lists interfaces in the latest processed snapshot that look like internet
  uplinks; an empty object when none do.
- **Adjacent networks** (`client.adjacent_networks`) are networks Forward does
  not collect, reached over L3 WAN links, with the same connection model as
  intranet nodes plus `ownedSubnets`.
- **T-API containers** (`client.tapi_network_containers`) are built from
  uploaded T-API topology documents: `put(name, files)` takes paths or
  `(filename, bytes)` pairs and merges them into one model.

The internet exposed-hosts reads under
`/snapshots/{id}/internetNode/exposed-hosts` belong to the security analysis
family instead; see [Security analysis](#security-analysis).

## Dashboards and NQE panels

An NQE panel is a committed library query with a presentation, tabular or
metric; a dashboard is a layout of widgets over panels.

```python
panel = client.nqe_panels.create_nqe_panel(
    body={
        "name": "bgp-sessions",
        "queryId": "Q_...",  # committed; query text is refused
        "config": {
            "type": "TABULAR",
            "columnOrder": ["device", "peer", "state"],
            "visibleColumns": [{"name": "device", "width": 200}],
        },
    }
)
dashboard_id = client.dashboards.create_dashboard(body={"name": "Operations"})  # a bare string
client.dashboards.update_dashboard(
    dashboard_id=dashboard_id,
    body={
        "layout": [
            {"type": "ROW", "x": 0, "y": 0, "w": 12, "h": 1, "title": "Core"},
            {"type": "PANEL", "x": 0, "y": 1, "w": 6, "h": 4, "panelId": f"NQE_PANEL_{panel.id}"},
        ]
    },
)
```

Things the shapes do not say:

- A layout replaces the whole layout. Each panel widget carries a
  server-assigned `id` after the first save; echo it to keep that embedding,
  omit it to create a new one.
- `PATCH /nqe-panels/{id}` is flat: configuration fields sit beside `name` and
  `description`, and a field for the other kind of panel is refused. The query
  and the kind cannot be changed.
- A panel in use cannot be deleted (409); `remove_panels_from_dashboards` takes
  it out of every dashboard in a network first.
- Metric values (`get_nqe_panel_metrics`, `preview_nqe_metric`) are computed
  over one execution's result, named by its result key. Forward's published
  execution status omits that key; `execution.result_key()` reads the variant
  that carries it. Metric values are gated by the
  `NQE_DASHBOARD_METRIC_PANELS` org property, which an org admin cannot set,
  so those two operations were verified against Forward's source rather than
  a live instance.
- Forward's own dashboards (`list_default_dashboards`) have negative ids and
  refuse edits.

## Connectivity tests

Probe whether Forward can reach and authenticate to a classic device or
network endpoint right now, rather than waiting for the next scheduled
collection -- what the GUI's "Test connectivity" button does.

```python
client.connectivity_tests.start_connectivity_test(device_name="fw01")
result = client.connectivity_tests.get_connectivity_test_result(device_name="fw01")
# result.end_time is set once the test has finished; poll until it is.
```

- `start_connectivity_tests()` / `stop_connectivity_tests()` run against every
  classic device in the network; the `*_test`/`bulk_*` variants take one name
  or a `{"devices": [...]}` set. Each has a `*_network_endpoint_*` twin,
  dispatched on the same path by a fixed query -- pass an endpoint name to the
  endpoint variant, a device name to the device one; the wrong one 404s.
- There is no job handle. `get_connectivity_test_result()` reads the same
  `SourceConnectivityResult` shape used for scheduled collection; the test is
  still running until `end_time` is set.
- `get_connectivity_test_phase_results()` breaks the same result into its six
  phases in order -- connection, authentication, type discovery, setup,
  authorization, query -- each phase discovering something different (a
  discovered credential id, a neighbor list, and so on) and each generated as
  a discriminated union: `phase_result.root` gets the concrete phase, exactly
  like [`security_zones.get_security_zones()`](#security-analysis)'s map. A
  phase absent from the list was never reached, typically because an earlier
  one failed; `error` is absent on a phase that passed.

## A device's own collector

By default every device in a network is collected by the network's collector. A
device or endpoint can name another with `collectorId`, which Forward accepts and
returns but leaves out of its API description. The SDK declares it, so it is typed
on a read and a write takes it as given:

```python
client.classic_devices.put_classic_devices(
    body=[
        {"name": "edge-01", "host": "10.0.0.1", "type": "cisco_ios_ssh", "collectorId": "C3"},
        {"name": "edge-02", "host": "10.0.0.2", "type": "cisco_ios_ssh"},  # the default collector
    ]
)
device.collector_id  # "C3", or None when the network's default serves it
```

- The value is the collector's number, written `"C3"` by Forward and accepted as
  `"C3"` or `"3"`. A UUID is refused with a 400.
- Leave the field out to keep the default collector. The SDK never sends it as
  null for you; build the body without it.
- On a patch (`patch_classic_devices`, the endpoint patches), leave it out to leave
  the setting alone and send `null` to return the source to the default.
- It applies to classic devices and to CLI, SNMP and HTTP endpoints.
- New classic devices and classic device patches also take a preview
  `concurrency` integer. Omit it to keep Forward's default on a new device, or to
  leave the setting unchanged on a patch.

This is a preview: it is taken from Forward's source and exercised by tests, not
yet by a live write.

## Path search

```python
result = client.path_search.get_paths(
    src_ip="10.0.1.5",
    dst_ip="10.0.2.7",
    ip_proto=6,
    dst_port="443",
    max_results=5,
)
for path in result.info.paths or []:
    print(path)
```

Bulk search takes many queries in one request, and `get_paths_bulk_seq` streams
results as they are found.

## Checks

```python
client.checks.get_checks(snapshot_id="101", type=["NQE", "Predefined"])
client.checks.get_available_predefined_checks()
```

Parameters that Forward accepts more than once take a list.

An NQE check's result in the checks list carries `nqe_result_key` (seen on
Forward 26.11). Pass it with the same snapshot to
`client.nqe.check_result(snapshot_id, result_key)` to read the check's rows
(unpublished).

## Source

- `src/forward_sdk/_async/services/`
- `src/forward_sdk/_sync/services/`
- `src/forward_sdk/_generated/operations.py`
- `spec/unpublished.yaml`
