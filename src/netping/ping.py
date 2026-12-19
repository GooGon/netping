"""Satu probe iputils dan parser keluaran locale C."""

import asyncio
from ipaddress import ip_address
from math import isfinite
import os
import re

from .config import Config, validate_target
from .models import PingResult, PingStatus as Status

_REPLY = re.compile(
    r"^\d+ bytes from (.+?): .*?icmp_seq=\d+ .*?time([=<])\s*(\d+(?:\.\d+)?)\s*ms\b", re.M
)
_COUNTS = re.compile(r"^(\d{1,9}) packets? transmitted, (\d{1,9}) (?:packets? )?received\b", re.M)
_REMOTE = re.compile(r"^From .+ icmp_seq=\d+ (?:Destination .*unreachable|No route to host)", re.I | re.M)
_GRACE = 1.0


def _address(text: str) -> str | None:
    for token in text.split():
        try:
            return str(ip_address(token.strip("()")))
        except ValueError:
            continue
    return None


def parse_ping(target: str, stdout: str, stderr: str, exit_code: int,
               *, expired: bool = False, sandbox_confirmed: bool = False,
               cancelled: bool = False) -> PingResult:
    """sandbox_confirmed memerlukan konfirmasi eksternal untuk probe ini."""
    reply = _REPLY.search(stdout)
    header = re.search(r"^PING (.+)", stdout, re.M)
    address = _address(header[1].split(")")[0].replace("(", " ")) if header else None
    if address is None:
        address = _address(reply[1]) if reply else _address(target)
    summary = _COUNTS.search(stdout)
    counts = tuple(map(int, summary.groups())) if summary else None
    remote = _REMOTE.search(stdout)
    local_send = re.search(r"ping: (?:sendto|sendmsg|connect|socket):", stderr, re.I)
    sent = bool(reply or remote or (not local_send and counts and counts[0] == 1))
    diagnostic = (stderr.strip() or stdout.strip() or "output kosong")[:512]
    message = (stderr + "\n" + stdout).lower()

    def result(status: Status, error: str | None = None, **kwargs) -> PingResult:
        return PingResult(target, status, address, exit_code, sent, error=error, **kwargs)

    if cancelled:
        return result(Status.CANCELLED, "pemeriksaan dibatalkan")
    if sandbox_confirmed:
        return result(Status.SANDBOX_ERROR, diagnostic)
    if "permission denied" in message or "operation not permitted" in message:
        return result(Status.PERMISSION_ERROR, diagnostic)
    if any(reason in message for reason in (
        "name or service not known", "temporary failure in name resolution",
        "unknown host", "no address associated", "address family for hostname",
    )):
        return result(Status.DNS_ERROR, diagnostic)
    if not remote and ("network is unreachable" in message or "no route to host" in stderr.lower()):
        return PingResult(
            target, Status.UNREACHABLE, address, exit_code, error=diagnostic)
    if local_send:
        return result(Status.LOCAL_ERROR, diagnostic)
    if remote and reply:
        return result(Status.LOCAL_ERROR, "balasan dan unreachable bersamaan")
    if reply and not remote and exit_code == 0 and counts in (None, (1, 1)):
        value = float(reply[3])
        if isfinite(value):
            if reply[2] == "<":
                return result(Status.SUCCESS, rtt_upper_bound_ms=value)
            return result(Status.SUCCESS, rtt_ms=value)
    if not reply and counts in (None, (1, 0)) and (expired or exit_code == 1):
        if remote:
            return result(Status.UNREACHABLE, diagnostic)
        if expired or counts or "timeout" in message or "100% packet loss" in message:
            return result(Status.TIMEOUT, "batas proses terlampaui" if expired else diagnostic)
    return result(Status.LOCAL_ERROR, f"output tidak konsisten atau tidak dikenal: {diagnostic}")


class ProbeCancelled(asyncio.CancelledError):
    """Propagasi pembatalan sambil membawa hasil diagnostik."""

    def __init__(self, result: PingResult):
        self.result = result
        super().__init__(result.error)


async def _stop(process: asyncio.subprocess.Process, reader: asyncio.Task):
    if process.returncode is None:
        try:
            process.kill()
        except ProcessLookupError:
            pass  # Proses selesai sebelum sinyal dikirim.
    try:
        return await reader
    finally:
        await process.wait()


async def ping_once(target: str, config: Config) -> PingResult:
    """Jalankan satu probe. Target tidak sah ditolak sebelum membuat proses."""
    validate_target(target, config.family)
    args = ["ping", "-n", "-c", "1", "-W", str(config.timeout)]
    if config.family:
        args.append(f"-{config.family}")
    args.extend(("--", target))
    try:
        process = await asyncio.create_subprocess_exec(
            *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            env={**os.environ, "LC_ALL": "C"},
        )
    except PermissionError as exc:
        return PingResult(target, Status.PERMISSION_ERROR, error=str(exc))
    except OSError as exc:
        return PingResult(target, Status.LOCAL_ERROR, error=str(exc))

    reader = asyncio.create_task(process.communicate())
    expired = cancelled = False
    try:
        async with asyncio.timeout(config.timeout + _GRACE):
            out, err = await asyncio.shield(reader)
    except (TimeoutError, asyncio.CancelledError, OSError) as exc:
        expired = isinstance(exc, TimeoutError)
        cancelled = isinstance(exc, asyncio.CancelledError)
        cleanup = asyncio.create_task(_stop(process, reader))
        # Pembatalan tambahan tidak boleh membatalkan drain atau wait.
        while True:
            try:
                out, err = await asyncio.shield(cleanup)
                break
            except asyncio.CancelledError:
                if cleanup.cancelled():
                    raise
                cancelled = True
            except OSError as failure:
                if cancelled:
                    raise ProbeCancelled(PingResult(target, Status.CANCELLED,
                                                   exit_code=process.returncode,
                                                   error=str(failure))) from failure
                return PingResult(target, Status.LOCAL_ERROR, exit_code=process.returncode,
                                  error=str(failure))

    result = parse_ping(target, out.decode(errors="replace"), err.decode(errors="replace"),
                        process.returncode, expired=expired, cancelled=cancelled)
    if cancelled:
        raise ProbeCancelled(result)
    return result
