"""Read Linux default routes without changing network settings."""

import asyncio
from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Gateway:
    address: str
    interface: str


def _best_route(output: str, family: int) -> Gateway | None:
    best = None
    lowest = float("inf")
    for line in output.splitlines():
        words = line.split()
        if words[:1] != ["default"] or "linkdown" in words or "dead" in words:
            continue
        try:
            address = ip_address(words[words.index("via") + 1])
            interface = words[words.index("dev") + 1]
            metric = int(words[words.index("metric") + 1]) if "metric" in words else 0
        except (ValueError, IndexError):
            continue
        if address.version != family or address.is_unspecified or not 0 <= metric < lowest:
            continue
        target = str(address)
        if family == 6 and address.is_link_local and not address.scope_id:
            target += "%" + interface
        best = Gateway(target, interface)
        lowest = metric
    return best


def _proc_route(output: str) -> Gateway | None:
    routes = []
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 8 or fields[1] != "00000000" or fields[7] != "00000000":
            continue
        try:
            flags = int(fields[3], 16)
            address = ip_address(bytes.fromhex(fields[2])[::-1])
            metric = int(fields[6])
        except ValueError:
            continue
        if (flags & 3 == 3 and not flags & 0x200 and address.version == 4
                and not address.is_unspecified and metric >= 0):
            routes.append((metric, Gateway(str(address), fields[0])))
    return min(routes, key=lambda item: item[0])[1] if routes else None


async def _read_routes(family: int) -> str:
    proc = await asyncio.create_subprocess_exec(
        "ip", f"-{family}", "route", "show", "default",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    reader = asyncio.create_task(proc.communicate())
    try:
        out, _ = await asyncio.wait_for(asyncio.shield(reader), 2)
    finally:
        if proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        try:
            await reader
        finally:
            await proc.wait()
    if proc.returncode:
        raise OSError("Route query failed")
    return out.decode(errors="replace")


async def detect_gateway(family: int = 0) -> Gateway | None:
    """Prefer IPv4 in automatic mode. Use procfs if the IPv4 command fails."""
    for version in ((4, 6) if family == 0 else (family,)):
        try:
            route = _best_route(await _read_routes(version), version)
        except OSError:
            if version != 4:
                continue
            try:
                route = _proc_route(Path("/proc/net/route").read_text(errors="replace"))
            except OSError:
                continue
        if route is not None:
            return route
    return None
