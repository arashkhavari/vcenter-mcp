"""Read-only MCP server for VMware vCenter inventory."""
from __future__ import annotations

import os
import ssl
from datetime import datetime, timedelta, timezone
from typing import Any

from mcp.server.fastmcp import FastMCP
from pyVim.connect import SmartConnect, Disconnect
from pyVmomi import vim

mcp = FastMCP("vcenter-readonly")


def _connect():
    host = os.environ.get("VCENTER_HOST")
    user = os.environ.get("VCENTER_USER")
    password = os.environ.get("VCENTER_PASSWORD")
    if not all((host, user, password)):
        raise RuntimeError("Set VCENTER_HOST, VCENTER_USER and VCENTER_PASSWORD in the MCP environment")
    port = int(os.environ.get("VCENTER_PORT", "443"))
    verify = os.environ.get("VCENTER_VERIFY_TLS", "false").strip().lower() in {"1", "true", "yes", "on"}
    context = ssl.create_default_context() if verify else ssl._create_unverified_context()
    si = SmartConnect(host=host, user=user, pwd=password, port=port, sslContext=context)
    return si, si.RetrieveContent()


def _vm_record(vm: vim.VirtualMachine) -> dict[str, Any]:
    summary = vm.summary
    config = summary.config
    runtime = summary.runtime
    guest = summary.guest
    storage = summary.storage
    ips: list[str] = []
    if guest and guest.ipAddress:
        ips.append(guest.ipAddress)
    if vm.guest and vm.guest.net:
        for nic in vm.guest.net:
            for ip in nic.ipAddress or []:
                if ip not in ips:
                    ips.append(ip)
    return {
        "name": config.name if config else vm.name,
        "moid": vm._moId,
        "power_state": str(runtime.powerState) if runtime else "unknown",
        "cpu_count": config.numCpu if config else None,
        "memory_mb": config.memorySizeMB if config else None,
        "storage_used_bytes": storage.committed if storage else None,
        "storage_provisioned_bytes": storage.uncommitted + storage.committed if storage else None,
        "ips": ips,
        "guest_os": config.guestFullName if config else None,
    }


def _all_vms(content):
    view = content.viewManager.CreateContainerView(content.rootFolder, [vim.VirtualMachine], True)
    try:
        return [_vm_record(vm) for vm in view.view]
    finally:
        view.Destroy()


@mcp.tool()
def list_vms() -> list[dict[str, Any]]:
    """List all virtual machines and their power state, resources and guest IPs."""
    si, content = _connect()
    try:
        return _all_vms(content)
    finally:
        Disconnect(si)


@mcp.tool()
def search_vms(name: str) -> list[dict[str, Any]]:
    """Find virtual machines whose names contain the supplied text (case-insensitive)."""
    if not name.strip():
        raise ValueError("name must not be empty")
    si, content = _connect()
    try:
        needle = name.casefold()
        return [vm for vm in _all_vms(content) if needle in vm["name"].casefold()]
    finally:
        Disconnect(si)


@mcp.tool()
def get_vm(name: str) -> dict[str, Any] | None:
    """Return details for an exact VM name, or null when no exact match exists."""
    if not name.strip():
        raise ValueError("name must not be empty")
    si, content = _connect()
    try:
        matches = [vm for vm in _all_vms(content) if vm["name"].casefold() == name.casefold()]
        if len(matches) > 1:
            raise ValueError("More than one VM has this name; use search_vms and identify the intended VM")
        return matches[0] if matches else None
    finally:
        Disconnect(si)



@mcp.tool()
def list_events(hours: int = 24, limit: int = 100, severity: str = "all") -> list[dict[str, Any]]:
    """List recent vCenter events. severity: all, info, warning, or error; maximum 500 events."""
    if not 1 <= hours <= 8760 or not 1 <= limit <= 500:
        raise ValueError("hours must be 1..8760 and limit must be 1..500")
    if severity not in {"all", "info", "warning", "error"}:
        raise ValueError("severity must be all, info, warning, or error")
    si, content = _connect()
    try:
        spec = vim.event.EventFilterSpec(
            time=vim.event.EventFilterSpec.ByTime(beginTime=datetime.now(timezone.utc) - timedelta(hours=hours)),
            maxCount=limit,
        )
        if severity != "all":
            spec.category = [severity]
        events = content.eventManager.QueryEvents(filter=spec)
        return [{
            "key": event.key, "time": event.createdTime.isoformat(),
            "type": event.__class__.__name__, "message": event.fullFormattedMessage,
            "user": event.userName,
            "entity": {kind: getattr(getattr(event, kind, None), "name", None)
                       for kind in ("vm", "host", "computeResource", "datacenter", "ds")},
        } for event in sorted(events, key=lambda event: event.createdTime, reverse=True)]
    finally:
        Disconnect(si)


@mcp.tool()
def list_alarms(severity: str = "all") -> list[dict[str, Any]]:
    """List currently triggered vCenter alarms. severity: all, yellow, or red."""
    if severity not in {"all", "yellow", "red"}:
        raise ValueError("severity must be all, yellow, or red")
    si, content = _connect()
    try:
        view = content.viewManager.CreateContainerView(content.rootFolder, [vim.ManagedEntity], True)
        try:
            result = []
            seen = set()
            for entity in [content.rootFolder, *view.view]:
                for state in entity.triggeredAlarmState or []:
                    if state.key in seen or str(state.overallStatus) not in {"red", "yellow"}:
                        continue
                    seen.add(state.key)
                    if severity != "all" and str(state.overallStatus) != severity:
                        continue
                    result.append({"name": state.alarm.info.name, "status": str(state.overallStatus),
                                   "entity": state.entity.name, "entity_id": state.entity._moId,
                                   "time": state.time.isoformat() if state.time else None,
                                   "acknowledged": state.acknowledged})
            return result
        finally:
            view.Destroy()
    finally:
        Disconnect(si)


@mcp.tool()
def list_vsan_datastores() -> list[dict[str, Any]]:
    """List vSAN datastore capacity and free space in bytes as reported by vCenter."""
    si, content = _connect()
    try:
        view = content.viewManager.CreateContainerView(content.rootFolder, [vim.Datastore], True)
        try:
            result = []
            for datastore in view.view:
                summary = datastore.summary
                if summary.type.lower() != "vsan":
                    continue
                result.append({"name": summary.name, "id": datastore._moId,
                               "capacity_bytes": summary.capacity, "free_bytes": summary.freeSpace,
                               "used_bytes": summary.capacity - summary.freeSpace,
                               "uncommitted_bytes": summary.uncommitted, "accessible": summary.accessible})
            return result
        finally:
            view.Destroy()
    finally:
        Disconnect(si)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
