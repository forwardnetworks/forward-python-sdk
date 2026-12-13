<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/forwardnetworks/forward-python-sdk/main/docs/brand/forward-labs.svg">
    <img src="https://raw.githubusercontent.com/forwardnetworks/forward-python-sdk/main/docs/brand/forward-labs-light.svg" alt="Forward Labs" width="260">
  </picture>
</p>

# forward-sdk

Python SDK for the [Forward Networks](https://www.forwardnetworks.com/) REST API.

> **A Forward Labs project.** Built and maintained by Forward Labs to make integration work easier. It is not a supported Forward Networks
> product: it carries no SLA, and issues are handled on a best-effort basis
> rather than through Forward Support.

```bash
pip install forward-sdk
```

```python
from forward_sdk import ForwardClient

with ForwardClient.from_env() as client:
    for network in client.networks.list():
        print(network.id, network.name)

    rows = client.nqe.query(
        "foreach device in network.devices select {name: device.name}",
        network_id="101",
    )
```

`from_env` reads `FORWARD_URL`, `FORWARD_USERNAME`, `FORWARD_PASSWORD` and the
other variables listed under
[Configuration](https://forwardnetworks.github.io/forward-python-sdk/configuration/).

Authentication is HTTP basic. Use an API token: its access key is the username
and its secret is the password. A login name and password also work, but are
subject to two-factor authentication and account lockout.

## What it covers

Every operation in Forward's API. Some groups, among them NQE, snapshots,
networks, devices and device tags, are hand-written with curated names and
behaviour such as waiting for a snapshot to finish processing. Most of the others
are generated from the OpenAPI description Forward produces from its own server
code.

Both a synchronous and an asynchronous client, with the same surface except that
you close the asynchronous one with `aclose()` rather than `close()`. An
asynchronous client belongs to the event loop that created it.

The client also has `call(operation_id, ...)`, for an operation chosen at run
time (streaming operations are refused); `access()`, which reports what your
account may do from its roles, read through an unpublished endpoint and cached
until `refresh=True`; `version()`; and request `counters`.

By default, requests to Forward's hosted service are paced
(`rate_limit_rpm="auto"`) and requests to self-hosted deployments are not. Where
`snapshot_id` is optional and neither the call nor the client sets one, Forward
uses the network's latest processed snapshot.

## Notable

**NQE first.** Running a query, paging or streaming the results, diffing a query
across snapshots, and publishing queries to the library are all first-class.
Paging carries guard rails for the ways it can go wrong in production: a result
set that ends early, a server that stops advancing, a query far larger than
expected.

**Typed, but tolerant.** Responses are pydantic models. Unknown fields and
unknown enum values are preserved rather than rejected, so a Forward release
that adds either does not break an older SDK. NQE rows stay `dict[str, Any]`,
because a query's columns are defined by the query.

**Honest about refusals.** A missing licence, a feature absent from your
deployment, and a role-based denial all arrive as the same status codes, so the
SDK does not pretend to tell them apart. It gives you Forward's own explanation
and a documented hint about what gates that operation.

## Documentation

<https://forwardnetworks.github.io/forward-python-sdk/>

- [Quickstart](https://forwardnetworks.github.io/forward-python-sdk/quickstart/)
- [Configuration](https://forwardnetworks.github.io/forward-python-sdk/configuration/)
- [NQE guide](https://forwardnetworks.github.io/forward-python-sdk/nqe/)
- [Availability and gating](https://forwardnetworks.github.io/forward-python-sdk/gating/)
- [Migrating from the NetBox plugin](https://forwardnetworks.github.io/forward-python-sdk/migration/netbox/) or
  [the Nautobot plugin](https://forwardnetworks.github.io/forward-python-sdk/migration/nautobot/)

## Versions and compatibility

A version is `YY.M.N`. `YY.M` is the release line: the Forward release the SDK
version is built for. `N` is the SDK's own count within the line, starting at 0
for each new line.

A line is one Forward release's API. The 26.12 line is Forward 26.12.0-02: its
models and generated methods come from that release's description, plus the
[unpublished routes](https://forwardnetworks.github.io/forward-python-sdk/unpublished/) the release serves. Nothing is kept for
earlier releases, so upgrading to a later line can break callers. It has not been
checked against a running Forward 26.12 server: behaviour described as seen live
was seen on earlier releases. The NQE data model (`forward_sdk.nqe.enums` and the
typed queries) was not updated for 26.12.

`N` is not Forward's patch number. The number does not say that every Forward
patch was tested. It does not say anything about other Forward releases.

To stay within a line, require `forward-sdk==26.12.*`. Releases before 26.11.0
are numbered `0.1.N`. A requirement without an upper bound, such as
`forward-sdk>=0.1.45`, will accept `26.x` releases, and a later line can contain
breaking changes.

### What a public name is

Public names are what a program can use without writing a leading underscore:
the SDK's modules whose import names have no leading underscore, what those
modules offer, both clients, and everything reached from any of these. That
includes a client's services, objects nested in them such as `client.nqe.repo`,
and the objects that calls return, with their methods, properties, fields and
enum members, including those a class gets from a library the SDK depends on.

These are not covered:

- a name with a leading underscore;
- a name a module only imports for its own use;
- the contents of a value the SDK declares no type for, such as one declared
  `Any` or a plain mapping.

### What stays the same within a line

A later release in the same line does not:

- remove or rename a public name;
- change what a public name refers to;
- change a signature so that a call that was valid stops being valid;
- change the declared type of a return value, property or field so that code
  using what the old type offered stops working.

Allowing `None` where it was not allowed before is such a change. This covers
generated names, including numbered ones.

A bug fix that keeps these rules may ship in any release of the line. A fix that
cannot waits for a later line.

These rules forbid some changes. From the release after 26.11.0, every other
change that alters what working code can observe, bug fixes included, has a
changelog entry that begins **Behaviour change:**.

A change these rules forbid waits for the first release of a later line, and its
changelog entry begins **Breaking:**. Fixes are not promised for a line once a
later line has been released.

### Generated code

Forward's published API description is updated only in the first release of a
line. Within a line, `spec/unpublished.yaml`, a generator or the locked version
of a tool a generator uses changes only if the regenerated code keeps these
rules. The promise is about the SDK's names and calls, not about what a Forward
server does.

## Requirements

Python 3.10 or newer.

## Licence

Fair Core License 1.0 with an Apache 2.0 future licence (FCL-1.0-ALv2, see
[LICENSE](https://github.com/forwardnetworks/forward-python-sdk/blob/main/LICENSE)). It is source-available, not open source: you can use,
modify and redistribute the SDK for any purpose except a competing commercial
product or service. You may not move, change, disable or circumvent license key
functionality, or modify code the license key protects to use the protected
functionality without a valid key or to remove that functionality. Each release
becomes available under the Apache License 2.0 two years after it is published. Releases up to and including
0.1.41 remain available under the MIT License. See [NOTICE](https://github.com/forwardnetworks/forward-python-sdk/blob/main/NOTICE).

## Source

- `src/forward_sdk/__init__.py`
- `src/forward_sdk/_sync/client.py`
- `src/forward_sdk/_async/client.py`
- `src/forward_sdk/config.py`
- `pyproject.toml`
- `src/forward_sdk/_version.py`
- `spec/SPEC_SOURCE.json`
- `spec/forward-openapi.yaml`
- `spec/unpublished.yaml`
- `LICENSE`
- `NOTICE`
