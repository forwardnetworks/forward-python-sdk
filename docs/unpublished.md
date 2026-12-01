# Unpublished endpoints

Most of this SDK is generated from the OpenAPI description Forward produces from
its own server code. Many endpoints are not in that description (the operation
table marks hundreds of them `stability="unpublished"`) but are supported here
anyway. `stability="unpublished"` means the operation is not in the description
this line is generated from; a later Forward release may publish it, and
[Forward 26.11.2 publishes some](#published-by-forward-26112). The table below
lists the main groups, not every operation.

## Why

Most have no published equivalent, and real integrations depend on them.
Publishing NQE queries from code is the main example: it is how an integration
keeps the queries it ships in step with the code that consumes them.

## What that means for you

Forward's own integrations depend on some of these endpoints (the Forward NetBox
and Nautobot plugins use the NQE repository ones). That is not a stability
promise about their behaviour. Apart from the routes listed under
[Published by Forward 26.11.2](#published-by-forward-26112), Forward does not publish or version these routes,
so a Forward release may change how any of them behaves. The SDK's names and
calls for them keep the compatibility promise. Rows marked "from source, not run
live" were read from Forward's source and have not been exercised against an
instance; a row with no note is not by itself a claim that it was run live. Some
request and response fields are labelled Preview in the spec because Forward
binds or returns them but leaves them out of its API description.

Because they are absent from the description this line is generated from:

- The SDK describes their shapes by hand, in `spec/unpublished.yaml`, rather
  than deriving them.
- Apart from those Forward 26.11.2 publishes, they will not appear in
  Forward's generated API reference.
- A change to one would not show up in a diff of that description, so the drift
  check that covers it would not catch it.
- `tests/spec/test_unpublished_shapes.py` requires an example in
  `spec/unpublished.yaml` for every unpublished operation with a JSON success
  response. An example is not proof that the shape was seen live: some were built
  from Forward's source. The test reads only stored data and never calls Forward,
  so it cannot detect a change in what Forward sends. It runs the repository
  query listing and draft examples through the SDK's parsers and makes a few
  field checks on the head commit, reachability job, current user and AI chat
  examples. For the other operations it checks only that an example exists.

They are marked `stability="unpublished"` in the operation table, so nothing
lands here by accident. A generated service method for one also says
"Unpublished" in its docstring, or says that Forward 26.11.2 publishes it.

The same spec file also adjusts the published description: for example, it adds
fields to some published models, lets `OsVulnerability.dependsOnConfig` be null
or absent, and adds `includePredicted` to the snapshot listing (see
[predicted snapshots](snapshots.md#predicted-snapshots)).

## Published by Forward 26.11.2

Forward 26.11.2 publishes some routes that the description this line is
generated from does not have. The SDK still describes them by hand, in
`spec/unpublished.yaml`, and the operation table still marks them
`stability="unpublished"`. The types for them are the SDK's own and can differ
from Forward's published schemas. Fields the models do not declare are kept as
extra fields. Forward publishes some of these routes under other operation ids;
the ids below are the SDK's:

- `getNetwork`
- `createControllerManagedSetup`
- `createControllerManagedSetupMigratingClassic`
- `listControllerManagedSetups`
- `testControllerManagedSetup`
- `testControllerManagedSetups`
- `patchControllerManagedSetup`
- `deleteControllerManagedSetup`
- `patchControllerDevice`
- `deleteControllerDevice`
- `patchManagedDevice`
- `deleteManagedDevice`
- `listDeviceInterfaces`, published as experimental
- `getDeviceInterface`, published as experimental
- `getNetworkDeviceDiffs`, published as experimental under the id `getDeviceDiffs`
- `invalidateSnapshot`
- `reprocessSnapshot`

Forward 26.11.2 does not publish `concurrency` for either of the two device
patch operations. Its managed-device patch has no `concurrency` or `ndoName`,
although the SDK's shared patch model keeps both fields.

### Testing a controller before saving it

`client.collection_sources.test_controller_managed_setup(body=...)` asks the
collector to reach and log in to a controller before its setup is saved, and
waits for the result. The body is a `SrcControllerManagedSetupTestRequest`:
`id` and `host` are required; `type`, the two credential ids, the jump server id
and the collector id are optional. A failed test is a normal result with `error`
set, and the method does not raise for it. A result is a pass only when it has
`end_time` and no `error`.

`type` names how the collector connects to the controller. It is not the
setup's `type`: for a setup of type `CISCO_ACI`, send `cisco_apic_api`.
Forward 26.11.2 answered `400` to a test that sent `CISCO_ACI`. These are the
values Forward 26.11.2 publishes, each with the name Forward 26.11.2's source
gives it:

| `type` | Forward's name |
| --- | --- |
| `cisco_apic_api` | Cisco ACI Controller (API) |
| `128t_conductor` | 128T Conductor SSH |
| `silver_peak_orchestrator_api` | Silver Peak Unity Orchestrator |
| `prisma_sdwan_unified_api` | Palo Alto Prisma SD-WAN Portal (Unified API) |
| `cisco_sdwan_vsmart_ssh` | Cisco SD-WAN vsmart |
| `versa_director_api` | Versa Director |

The SDK accepts any string, so a value that a later Forward release adds needs
no SDK update. You can also leave `type` out, and Forward detects it.

The call waits at least 1260 seconds, 60 more than Forward's default general
job timeout. An organization with a longer job timeout needs a client configured
with a longer timeout; a longer configured timeout is kept. A request that may
have reached Forward is not sent again, so one call does not make the collector
log in to the controller twice. A failure to connect, and a rate-limit refusal
(a 429 whose body says "rate limit exceeded"), are still retried.

The result's `controllerInfos` and `managedDevices` list the controllers and
switches the controller reported, and each entry can carry a `uniqueIdentifier`.
These three come from the Forward 26.11.2 server, not from its published
description, so Forward may change them without saying so. When Forward sends no
list, `controller_infos` or `managed_devices` is `None`. An absent list is not
proof that there are no switches.

## The list

| Operation | Endpoint | Reached through |
| --- | --- | --- |
| List repository queries | `GET /nqe/repos/{repository}/commits/{commitId}/queries` | `client.nqe.repo.queries()` |
| Head commit | `GET /nqe/repos/org/commits/head` | `client.nqe.repo.head_commit_id()` |
| Query history | `GET /nqe/queries/{queryId}/history` | `client.nqe.repo.history()` |
| List drafts | `GET /users/current/nqe/changes` | `client.nqe.repo.drafts()` |
| Stage a change | `POST /users/current/nqe/changes` | `client.nqe.repo.stage_add()` and friends |
| Discard a draft | `DELETE /users/current/nqe/changes` | `client.nqe.repo.discard()` |
| Commit or dry-run | `POST /nqe/repos/org/commits` | `client.nqe.repo.commit()`, `dry_run()` |
| Start reachability | `POST /networks/{id}/snapshots/{id}/reachability` | `client.snapshots.start_reachability_job()` |
| Poll reachability | `GET /networks/{id}/snapshots/{id}/reachability/{jobKey}` | `job.wait()` |
| Current user and roles | `GET /users/current` | `client.user_accounts.get_current_user()` |
| Network data files | `GET /networks/{id}/data-files` | `client.data_files.get_data_files()` |
| Raw snapshot artifacts | `GET /snapshots/{id}/files[/{fileName}]` | `client.snapshots.files()`, `.file()` |
| Processing exceptions | `GET /snapshots/{id}/exceptions`, `?view=json` | `client.snapshots.exceptions()`, `.exceptions_text()` |
| Reprocess a snapshot in place (published by Forward 26.11.2) | `POST /snapshots/{id}?action=invalidate[&reprocess=true]`, `?action=reprocess` | `client.snapshots.invalidate()`, `.reprocess()` |
| Tenable VM scanners: list, add, change, delete, collect, test (read from Forward source; the list and its row shape seen live on 26.11) | `/vulnerability-scanners[/{name}][?action=collect]`, `/vulnerability-scanner-tests` | `client.integrations.*_vulnerability_scanner(s)` |
| A network's scanners and include switch (read from Forward source; the list and its row shape seen live on 26.11) | `/networks/{id}/vulnerability-scanners[/{name}]` | `client.integrations.list_network_vulnerability_scanners()`, `set_network_vulnerability_scanner_include()` |
| Org-level HTTP credentials (read from Forward source; the list and one read seen live on 26.11) | `/http-credentials[/{credentialId}]` | `client.credentials.*_org_http_credential(s)` |
| MCP server (session-based; seen live on 26.10.6) | `POST`/`DELETE /mcp` | `client.mcp` |
| Export org library query sources (from source, not run live) | `POST /users/current/nqe/changes?action=export` | `client.nqe.repo.export_org_sources()` |
| Export Forward Library query sources (from source, not run live) | `POST /nqe/repos/fwd/commits/head/queries?action=export` | `client.nqe.repo.export_forward_sources()` |
| Software Central connection test, on-premises (from source, not run live) | `POST /fwd-app-connection?action=test` | `client.system_administration.test_fwd_app_connection()` |
| fwd.app proxy settings, on-premises (from source, not run live) | `GET /fwd-app-proxy` | `client.system_administration.get_fwd_app_proxy()` |
| CVE index self-update, on-premises (from source, not run live) | `POST /cve-index?action=update` | `client.system_administration.update_cve_index_from_software_central()` |
| List chats | `GET /ai-chats` | `client.ai.list()` |
| Start a chat | `POST /ai-chats` | `client.ai.start()` |
| Get a chat | `GET /ai-chats/{id}` | `client.ai.get()` |
| Rename a chat | `PATCH /ai-chats/{id}` | `conversation.rename()` |
| Delete a chat | `DELETE /ai-chats/{id}` | `conversation.delete()` |
| Ask a follow-up | `POST /ai-chats/{id}/messages` | `conversation.ask()` |
| Read the answers | `GET /ai-chats/{id}/messages` | `conversation.messages()` |
| Export a transcript | `GET /ai-chats/{id}/transcript` | `conversation.transcript()` |
| Change sets: create, list, tag, delete | `/networks/{id}/change-sets` and `?action=delete` | `client.change_sets` |
| Change set: summary, update, delete | `/networks/{id}/change-sets/{id}` and `?view=summary` | `handle.summary()`, `update()`, `delete()` |
| Stage, validate, discard device changes | `.../draft/devices/{name}/commands`, `.../commands?action=validate` | `handle.set_commands()`, `validate_commands()`, `discard_device()` |
| Draft, commits, head | `.../draft`, `.../commits`, `.../commits/head` | `handle.draft()`, `commits()`, `head()` |
| Commit | `POST .../commits?note=` | `handle.commit()` |
| Predict | `POST .../change-sets/{id}?action=predict&note=` | `handle.predict()`, `predict_and_wait()` |
| Predicted snapshots | `GET .../predicted-snapshots` | `handle.predicted_snapshots()` |
| Checks: add, list, delete | `.../checks`, `.../checks/{id}` | `handle.add_check()`, `checks()`, `delete_check()` |
| Firewall rules diff and edits | `.../devices/{name}/security-rules-diff`, `.../scopes/{s}/rulebases/{r}/security-rules` | `client.firewall_predict` |
| Snapshot diffs, curated | `/diffs/{a}/{b}/...` (connectivity with a wait, vulnerabilities, routing loops, per-area counts, file summary) | `client.snapshot_diffs` |
| Snapshot diffs, everything else | `/diffs/{a}/{b}/...` (checks, files, devices, cloud objects, per-device interface, ACL, NAT, routing, ARP and MAC entries, topology, VLANs, connectivity views) | `client.snapshot_diff_details` |
| Firewall object listings | `.../devices/{name}/{address-objects,zones,...}` | `client.firewall_predict.list_firewall_*()` |
| An NQE check's rows (seen live on 26.11) | `POST /nqe/queryResults?snapshotId=&resultKey=` | `client.nqe.check_result()` |
| BGP collection requirements (served on 26.11, empty list seen live) | `GET /networks/{id}/bgp-collection-requirements` | `client.bgp_advertisements.get_bgp_collection_requirements()`, `client.change_sets.bgp_advertisement_readiness()` |
| Edit a check in place (read from Forward source, not run live) | `PATCH /snapshots/{id}/checks/{checkId}` | `client.checks.update_check()` |
| BGP advertisements | `.../draft/devices/{name}/bgp-advertisements?action=...` and `?view=diffs`; received: `/networks/{id}/devices/{name}/bgp-advertisements?vrf=&prefix=` (served on 26.11, empty list seen live; row shape from source) | `client.bgp_advertisements`, `handle.verify_bgp_staging()` |
| Change-set directories | `/networks/{id}/change-set-directories[/{path}?action=...]` | `client.change_set_directories` |
| SNMP credentials | `/networks/{id}/snmpCredentials[/{id}]` | `client.snmp_credentials` |
| Collector binding and health | `/networks/{id}/collector` | `client.collector_binding` |
| Cloud accounts | `/networks/{id}/cloudAccounts[...]`, discovery, tests, region lookups | `client.cloud_accounts` |
| User event stream | `GET /users/current/events` (Server-Sent Events) | `client.user_events.stream()` |
| Predict AI assists | `.../cli-assists`, `.../overview-assists`, `/diffs/{a}/{b}/{config,impact}-summary-assists` | `client.predict_assist` |
| Webhooks | `/webhooks`, `/webhooks/{name}`, `?action=test`, `/webhook-types/{type}?view=default-templates` | `client.webhooks` |
| Synthetic devices: backdate, NQE-derived connections, L2VPN batch add, internet suggestions | `.../{family}?op=backdate`, `?action=computeNqeBasedConnections`, `/l2-vpns?action=addBatch`, `/internet-node/connection-suggestions` | the family's service |
| Adjacent networks | `/networks/{id}/adjacent-networks[/{name}[/connections]]` | `client.adjacent_networks` |
| T-API optical containers | `/networks/{id}/tapi-network-containers[/{name}]` | `client.tapi_network_containers` |
| Dashboards and display settings | `/networks/{id}/dashboards[/{id}[/display-settings]]`, `?type=DEFAULT`, `?action=removePanels` | `client.dashboards` |
| NQE panels and metric values | `/nqe-panels[/{id}]`, `?action=delete`, `/networks/{id}/nqe-panels?resultKey=`, `?action=preview` | `client.nqe_panels` |
| Execution result key | `GET .../nqe-executions/{key}?for=ui` | `execution.result_key()` |
| Security zones | `/networks/{id}/security-zones[/...]` | `client.security_zones` |
| Security matrix filters (CRUD) | `/networks/{id}/securityMatrixFilters[/{id}]` | `client.security_matrix_filters` |
| Security matrix | `/networks/{id}/security-matrix` | `client.security_matrix` |
| Resource pool analysis and connectivity | `/networks/{id}/resource-pools?action=analyze`, `/networks/{id}/resource-pool-connectivity-details` | `client.resource_pools` |
| Blast radius, host-centric variant, XLSX report | `/networks/{id}/blast-radius[-report]?type=host-centric` | `client.blast_radius` |
| Internet exposure and exposed hosts | `/networks/{id}/internet-exposure`, `/snapshots/{id}/internetNode/exposed-hosts[/{id}]` | `client.internet_exposure` |
| Connectivity tests: start, stop, results, phase breakdown | `/networks/{id}/connectivityTests[/{name}][/start\|/stop]`, `?type=endpoint` | `client.connectivity_tests` |
| Listing org, global and support-scoped properties | `GET /config`, `/global-config`, `/orgs/{id}/config` (`?filter=`) | `client.configuration.get_*_config_values()`, `describe_properties()` |
| Org, global and deployment configuration | `/config/{p}`, `/global-config/{p}`, `/orgs/{org}/config/{p}`, `/deployment-config[/{p}]` | `client.configuration`, `config_value()` |
| One network's property | `/networks/{id}/config/{p}` (GET, PUT `?value=`, DELETE) | `client.configuration.get_network_config_property()` and the set and delete |
| Client packages (headless collector) | `GET /software/client?type=` | `client.client_software.download()`, `get_client_package()` |

The published `POST /snapshots/{id}?action=computeAdvancedReachability` does the
same work as the reachability job without progress polling; prefer it when you
do not need progress.

The Predict families are described in [Rehearsing a change](predict.md),
including the traps a consumer met while working around their absence.

The Forward AI endpoints carry a second condition beyond being unpublished: they
require the `AI_ALLOWED` organization property, so most organizations are
refused with a 403 on every Forward AI operation whatever their licence otherwise covers. See
[Forward AI](ai.md).

## Source

- `spec/unpublished.yaml`
- `src/forward_sdk/_generated/operations.py`
- `src/forward_sdk/nqe/repository.py`
- `tests/spec/test_unpublished_shapes.py`
