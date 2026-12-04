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

Restart Codex after saving the configuration. The tools are `list_vms`, `search_vms(name)`, and `get_vm(name)`.

IP addresses are populated from guest information reported by VMware Tools, so they can be absent when Tools is unavailable or the guest has not reported its address.
