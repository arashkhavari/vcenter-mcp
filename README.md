# vCenter read-only MCP

A local stdio MCP server that lists and searches vCenter VMs. It only exposes read operations.

## Install

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Configure Codex

Add this server to the Codex MCP server configuration, replacing `/absolute/path` with this directory:

```toml
[mcp_servers.vcenter-readonly]
command = "/absolute/path/vcenter-mcp/.venv/bin/python"
args = ["/absolute/path/vcenter-mcp/server.py"]

[mcp_servers.vcenter-readonly.env]
VCENTER_HOST = "vcenter.example.local"
VCENTER_PORT = "443"
VCENTER_USER = "readonly-user@vsphere.local"
VCENTER_PASSWORD = "set-the-password-here"
VCENTER_VERIFY_TLS = "false"
```

The password is supplied by the local MCP process environment, not stored in source code. Keep the Codex configuration and credentials local and private. Set `VCENTER_VERIFY_TLS` to `true` to validate the vCenter certificate; it defaults to `false` as requested. Prefer enabling validation when a trusted certificate is available.

Restart Codex after saving the configuration. VM tools are `list_vms`, `search_vms(name)`, and `get_vm(name)`.

IP addresses include the primary address reported in the VM summary and addresses reported for guest network interfaces, with duplicates removed. These depend on guest information reported by VMware Tools and may be absent when Tools is unavailable or the guest has not reported its addresses.

Set `VCENTER_HOST` to a hostname or IP address only, without `https://`, a path, or a port. Use `VCENTER_PORT` separately if needed (default: `443`).

## Run with uvx from GitHub

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. After pushing a commit containing `pyproject.toml`, Codex can launch the server directly from GitHub without manually creating a virtual environment:

```toml
[mcp_servers.vcenter-readonly]
command = "/absolute/path/to/uvx"
args = ["--from", "git+https://github.com/arashkhavari/vcenter-mcp.git", "vcenter-mcp"]

[mcp_servers.vcenter-readonly.env]
VCENTER_HOST = "vcenter.example.local"
VCENTER_USER = "readonly-user@vsphere.local"
VCENTER_PASSWORD = "replace-locally"
VCENTER_VERIFY_TLS = "false"
```

Find the absolute uvx path with `which uvx`. This fetches and caches code and dependencies locally. Pin a commit or release when configuring the Git URL for reproducible updates. Keep the Codex configuration private; do not commit real passwords. The project is not yet published on PyPI; a future release requires an available package name.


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
