# vCenter read-only MCP

A local stdio MCP server that lists and searches vCenter VMs. It only exposes read operations.

## Install with uvx

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first, then find the absolute path to `uvx`:

```sh
which uvx
```

To download and prepare the package from GitHub before configuring Codex, run:

```sh
uvx --from git+https://github.com/arashkhavari/vcenter-mcp.git vcenter-mcp </dev/null
```

`uvx` downloads and caches the package and its dependencies. The input redirection closes the server after startup; Codex launches it again when needed.

## Configure Codex

Add the following to `~/.codex/config.toml`. Replace the `command` path with the output of `which uvx` and provide your local connection settings:

```toml
[mcp_servers.vcenter-readonly]
command = "/absolute/path/to/uvx"
args = ["--from", "git+https://github.com/arashkhavari/vcenter-mcp.git", "vcenter-mcp"]

[mcp_servers.vcenter-readonly.env]
VCENTER_HOST = "vcenter.example.local"
VCENTER_PORT = "443"
VCENTER_USER = "readonly-user@vsphere.local"
VCENTER_PASSWORD = "replace-locally"
VCENTER_VERIFY_TLS = "false"
```

Use a hostname or IP address for `VCENTER_HOST`, without `https://`, a path, or a port. Set the port separately; it defaults to `443`. Keep the Codex configuration private: the example stores the password as plain text in that local file. Do not commit credentials.

TLS certificate verification defaults to `false`. Set `VCENTER_VERIFY_TLS` to `true` to validate the vCenter certificate. Prefer validation when a trusted certificate is available.

Restart Codex and open a new chat. VM tools are `list_vms`, `search_vms(name)`, and `get_vm(name)`. Guest IP addresses depend on VMware Tools and may be absent when guest information is unavailable. The project is not yet published on PyPI.

## Connect multiple vCenters

Add a separate MCP server entry in `~/.codex/config.toml` for each vCenter. Give each entry a distinct, descriptive name, and use that same name for its `.env` section. Each entry starts a separate server process with its own connection settings. For example:

```toml
[mcp_servers.vcenter-production]
command = "/absolute/path/to/uvx"
args = ["--from", "git+https://github.com/arashkhavari/vcenter-mcp.git", "vcenter-mcp"]

[mcp_servers.vcenter-production.env]
VCENTER_HOST = "production-vcenter.example.local"
VCENTER_USER = "readonly@vsphere.local"
VCENTER_PASSWORD = "production-password"
VCENTER_VERIFY_TLS = "false"

[mcp_servers.vcenter-lab]
command = "/absolute/path/to/uvx"
args = ["--from", "git+https://github.com/arashkhavari/vcenter-mcp.git", "vcenter-mcp"]

[mcp_servers.vcenter-lab.env]
VCENTER_HOST = "lab-vcenter.example.local"
VCENTER_USER = "readonly@vsphere.local"
VCENTER_PASSWORD = "lab-password"
VCENTER_VERIFY_TLS = "false"
```

Replace the sample values locally. Protect the configuration file because it contains passwords. Restart Codex and open a new chat, then name the intended server in your request, for example: “Use `vcenter-lab` to list VMs.” The server name is a local Codex label, not the vCenter hostname or the Python package name.


## Refresh after a GitHub update

`uvx` caches the package. To fetch the latest GitHub version before restarting Codex, run:

```sh
uvx --refresh --from git+https://github.com/arashkhavari/vcenter-mcp.git vcenter-mcp </dev/null
```

This command refreshes the cached package and closes the server immediately by supplying end-of-file on standard input. The server speaks MCP JSON-RPC over stdio; running it interactively and pressing Enter sends an invalid empty message. Restart Codex and start a new chat to load the refreshed server. If the Git URL is pinned to a commit or tag, change the pin to use a newer version.


## Events, alarms and vSAN capacity

- `list_events(hours=24, limit=100, severity="all")` reads recent vCenter events. `severity` accepts `all`, `info`, `warning`, or `error`; `limit` is at most 500 and `hours` at most 8760. Events depend on vCenter retention and the account permissions.
- `list_alarms(severity="all")` lists currently triggered yellow and red alarms. Use `yellow` or `red` to filter. Historical errors can also be inspected with `list_events(severity="error")`.
- `list_vsan_datastores()` shows vSAN datastore capacity, free space, used space, uncommitted space and accessibility. Sizes are in bytes and are datastore summary figures, not a physical disk or vSAN health report.

These operations only read information visible to the configured account. An empty result does not prove that no issue exists.
