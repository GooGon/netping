# NetPing architecture

NetPing targets Debian 12, Python 3.11, and XFCE Terminal. Using the Python
standard library keeps installation lightweight and allows distribution
as a single zipapp.

## Configuration and entry point

`__main__.py → cli.parse_args() → config.Config`. The version comes from
`__init__.py`. Argparse handles intermixed arguments, help, and errors.
`Config` is a frozen dataclass with slots and a tuple of hosts. Centralized
validation requires no DNS lookups, ping requests, or curses session.
Setting `gateway=True` without a `gateway_ip` enables runtime gateway
detection. Address family 0 selects automatic mode. See the
[README](../README.md#configuration) for target selection.

## Runtime flow

1. `__main__.py` calls `ui/screen.py` to manage the event loop,
   `curses.wrapper`, and shutdown. `models.py` defines typed probe results
   with actual timestamps and per-target status.
2. `gateway.py` reads default routes by address family and metric using
   `ip route`, with `/proc/net/route` as an IPv4 fallback. Recheck the
   gateway and interface periodically and after reconnection. Display
   WAITING and retry if no route is available. Start a separate statistics
   session when the gateway or interface changes. Discard stale results.
3. `monitor.py` schedules independent asyncio tasks using a monotonic clock.
   Limit subprocesses, prevent overlapping probes per host, and skip missed
   intervals to avoid bursts.
4. `ping.py` runs one Linux ping per probe with separate arguments, no shell,
   a child-only C locale, a timeout, and subprocess cleanup. Distinguish
   replies, ICMP timeouts, unreachable destinations, DNS failures, permission
   errors, confirmed sandbox restrictions, and local errors. EPERM alone
   does not prove sandbox interference. Startup failures and cancellations
   do not count as packet loss.
5. `stats.py` maintains per-target statistics under the Phase 4 contract.
   The 60-probe loss window is independent of graph history.
6. The dashboard can show UNKNOWN, ONLINE, TIMEOUT, or OFFLINE. The first
   eligible failure starts an outage. OFFLINE follows the configured
   threshold. Continue probing while offline and recover on the first reply.
7. `ui/screen.py`, `ui/layout.py`, and `ui/graph.py` handle curses, resizing,
   pagination, colors, and sparklines. P pauses only the display. V switches
   views. R starts a new statistics session. Q or Ctrl+C stops workers,
   waits for cleanup, and displays a summary.
8. Optional `csvlog.py` uses UTF-8, ISO 8601 timestamps with time zones, a
   single header, compatible appends, and periodic flushing. Logging errors
   do not stop monitoring.

## Distribution

Build from `src` with `netping.__main__:main` as the entry point and a
suitable Python 3.11 interpreter. Test inside the project before installation.
The installer checks for conflicts. The uninstaller removes only a recognized
artifact. With approval, copy the standalone executable to
`~/.local/bin/netping`. Avoid symlinks to the NTFS drive so the application
continues to run when the volume is unmounted.

## Ultra-wide Compact for continuous monitoring

The primary design target is a **117×8** XFCE Terminal window on a
dual-monitor setup. Ultra-wide Compact requires at least 100 columns and
8 rows. Select it automatically at 8 rows when the width permits.
At other sizes, choose a layout that fits both dimensions.

The header, separator, column labels, three target rows, second separator,
and shortcuts occupy eight rows. Reserve the last column to prevent wrapping.
Adjust names and graph width without changing the interval or history capacity.

- Recalculate the layout immediately on `KEY_RESIZE`. V cycles through views
  that fit. Resume automatic selection when the current view no longer fits.
  Preserve monitoring tasks, statistics, history, pause state, and logging.
- Preserve the terminal background with curses default colors. Fall back to
  monochrome if unsupported. Update only changed areas. Combine
  `noutrefresh` with one `doupdate` per frame to avoid flicker. Avoid
  clearing the full screen on every sample.
- Test 117×8, 100×8, and 120×8, including transitions across the minimum
  size. Bound buffers, reuse monitoring tasks, and measure CPU and memory
  use over hours and days.

## Phase 3 — single-probe contract

`await ping_once(target, config)` validates the target using the configuration
rules and launches iputils with separate arguments and no shell. Use `-n`,
`-c 1`, `-W` with the configured timeout, optional `-4` or `-6`, and `--`
before the target. `LC_ALL=C` applies only to the child. Invalid arguments
raise `ValueError`. The CLI invokes the monitor through the UI. Scheduling
and connection state belong outside the single-probe backend.

`communicate()` drains both pipes concurrently. After spawn, the watchdog
allows the configured timeout plus one second for resolution and overhead.
On timeout or cancellation, terminate any running child, finish reading,
and wait for exit. Cancellation during communication propagates as
`ProbeCancelled`, a subclass of `CancelledError` with a `result` attribute.
Cancellation before a process is available follows asyncio semantics.

`parse_ping` reads C locale output, packet summaries, replies, and exit
codes. The frozen `PingResult` includes the target, IP if known, UTC and
monotonic completion times, status, exit code, diagnostics, and evidence of
transmission. For `time<1 ms`, store the exclusive bound in
`rtt_upper_bound_ms` and leave the exact RTT unset. Never substitute zero
for missing data.

| Status | Evidence and packet loss treatment |
|---|---|
| SUCCESS | Reply with exact RTT or upper bound, exit 0, and a consistent summary if present. Include in the denominator and count as received. |
| TIMEOUT | Exit 1 with timeout evidence, or watchdog expiry. Count as lost only if the summary confirms one packet sent and none received. |
| UNREACHABLE | An ICMP response from a hop with `icmp_seq` demonstrates transmission. Count as lost if consistent. Exclude local routing failures before transmission. |
| DNS_ERROR | Exclude name resolution failures. |
| PERMISSION_ERROR | Exclude permission denial or EPERM. |
| SANDBOX_ERROR | Require explicit external confirmation for that probe via the parser's `sandbox_confirmed` flag. Exclude from loss. |
| LOCAL_ERROR | Exclude spawn failures, missing ping, I/O failures, empty output, and unrecognized or conflicting output. |
| CANCELLED | Exclude even if transmission is confirmed. |

Set `sent` to false when evidence is insufficient. Use `loss_eligible`
to select the denominator. Phase 4 keeps exact RTTs separate from bounds.

## Phase 4 — per-target statistics

**APPROVED** by the Project Owner.

Create one `TargetStats(target, config)` per target. Call `update(result)`
for each `PingResult`, even when the display is paused. `snapshot(now)`
returns a frozen `StatsSnapshot`. Supply seconds from the same monotonic
clock as the probe. `history` returns a tuple of frozen probe results,
oldest first. `reset()` starts a new session.

| Requirements and rules | Contract |
|---|---|
| FR-401–404, BR-401–402, 424, 426 | Current RTT reflects the latest probe. Failure gives `None`. A success with `time<1` sets the exclusive `current_upper_bound_ms`. Minimum, mean (sum divided by count), and maximum use only valid exact RTTs. Without data, each is `None`. |
| FR-405, BR-403, 427 | Jitter in ms is the sum of absolute differences divided by the number of adjacent exact RTT pairs. Failures, local errors, and upper bounds break adjacency but preserve prior totals. No pairs gives `None`. For 10, 20, failure, 100, 104, jitter is (10 + 4) / 2 = 7 ms. |
| FR-406–407, 415, BR-404–406, 422, 425 | Only `loss_eligible` probes enter the denominator. SUCCESS, including an upper bound, counts as received. Other eligible results count as lost. Compute lost / eligible × 100% separately for the session and the last 60 eligible probes. Return `None` for an empty denominator. Leave rounding to the UI. |
| FR-408–409, BR-407–409, 417–423 | Start in UNKNOWN. Eligible success sets UP and clears `consecutive_failures`. The first eligible failure from UNKNOWN or UP sets DOWN and increments `outage_count` once. Further failures keep DOWN. Set `offline` when the streak reaches `offline_after`. Ineligible results affect only probe information, history, and RTT continuity. Keep `last_status` separate from `state`. |
| FR-410–412, 416, BR-410, 430, 432 | Subtract the first failure's `monotonic_timestamp` from the recovery timestamp, or from `now` during an active outage. Current duration is zero when inactive. Total and longest downtime include completed and active outages. Snapshots do not mutate the session. Durations estimate outages from observations. Reject mismatched targets, nonfinite times, and times before the last observation with `ValueError` before mutation. Equal timestamps are valid. |
| FR-413–414, BR-411–416, 428–429, 431 | Two deques cap history at `Config.history` and rolling loss at 60. Eviction removes the oldest sample while retaining session totals. Updates and snapshots take O(1). Copying n retained samples takes O(n). Reset clears counters, accumulators, probes, windows, and outages and restores UNKNOWN while preserving the target and configuration. The module uses only the standard library, with no network, subprocess, or UI operations. |

Seven observations at seconds 0–6 with eligible failures at seconds 2–5
give 4/7 × 100% loss, one four-second outage, and a final state of UP.
The 117×8 dashboard reads session loss, status, and RTT from the snapshot
and builds the sparkline from history. Display `-` for unavailable values.

## Phase 5 — route detection and monitoring

**APPROVED** by the Project Owner.

- **FR-501, FR-512.** `await detect_gateway(family)` runs `ip -4 route show default`
  or its IPv6 equivalent without a shell. Select the active gateway route
  with the lowest metric. Automatic mode tries IPv4 before IPv6.
  IPv6 link-local addresses include the interface zone. If the IPv4
  command fails, try `/proc/net/route`. Allow two seconds for communication
  per command. A route without a next hop provides no gateway address to monitor.
- **FR-502–507.** `async with Monitor(config) as monitor` uses the caller's
  event loop. Manual targets follow `Config`. One worker per unique target
  string waits for `ping_once` before probing again. Limit concurrency to
  16 probes, excluding route checks. Measure intervals between probe starts
  with a monotonic clock. If a probe takes at least one interval, wait a
  full interval after it finishes to prevent bursts.
- **FR-508–509.** Cancel workers on exit and await backend cleanup. Record
  local failures per target through `TargetStats`. Propagate task cancellation
  without counting loss. A separate worker checks routes five seconds after
  each previous check. If no dynamic gateway is available, set `waiting` and
  continue monitoring fixed targets. When the address or interface changes,
  wait for the old gateway worker to stop before starting a new session.
  If the gateway is also a fixed target, share one worker and replace that
  address's session when its role or route changes. Preserve other sessions.
- **FR-510–511.** On the same loop, call `monitor.snapshot()` for a frozen
  `MonitorSnapshot` with `gateway`, `waiting`, and a `targets` tuple of
  `StatsSnapshot` objects. The gateway comes first when available.
  `monitor.history(target)` copies an active target's bounded history.
  `monitor.reset()` replaces sessions without changing scheduling or
  configuration. Discard results from probes started before reset.
  The Phase 6 UI uses this API.

## Phase 6 — curses dashboard

**APPROVED** by the Project Owner.

- **FR-601–602.** After argument parsing, monitoring requires both stdin and
  stdout to be terminals. Noninteractive mode retains validation behavior.
  `curses.wrapper` wraps one `asyncio.run` and `async with Monitor(config)`
  without additional loops or probes.
- **FR-603–605.** Phase 6 introduced ASCII rows from immutable snapshots in
  `ui/layout.py`. At 100×8, 117×8, and 120×8, use a header, separator,
  labels, three targets, separator, and shortcuts. Reserve the last column.
  Target names can occupy up to 32 cells depending on the view. Separate
  column definitions from curses writes to support Phase 7. Prioritize
  local probe errors so they remain visible while preserving the OFFLINE
  counter. Show WAITING without a route and UNKNOWN before the first probe.
- **FR-606–610.** `ui/screen.py` checks for keys without blocking every
  200 ms, independently of probe timing. P freezes the displayed snapshot
  and uptime. V switches between summary and detail when space permits.
  R resets statistics and takes a new snapshot even while paused. Check
  dimensions each cycle and on `KEY_RESIZE`. Below the minimum, display
  the size requirement and keep P, R, and Q active. Paginate large target lists.
- **FR-611–612.** Q or SIGINT captures the latest snapshot, including active
  outages, exits the monitor context, and restores the terminal before
  printing the summary. The wrapper also restores the terminal on exceptions.
  ONLINE is green, OFFLINE red, failures yellow, and initial states cyan.
  Use background color -1 with a monochrome fallback. Redraw only changed
  rows with one `doupdate` per changed frame. Clear the whole screen only
  on initialization or resize.

## Release 1.0.0

The main view shows the newest part of each target's bounded history.
The UI captures history alongside the snapshot for pause and resize.
The fixed range from 0 to `Config.scale` (default 200 ms) uses four
two-column Braille bar heights per exact RTT, or eight ASCII levels.
Values above the scale use the highest level. Use ASCII automatically
if the terminal encoding cannot represent Braille, or when `--ascii` is set.
HISTORY colors each sample independently of target status. Exact RTTs at
or above 80% of the scale are yellow. Eligible failures are red. Other
samples use the default foreground. Preserve the terminal background.
Row comparisons include color to detect threshold changes even when
bar height stays the same. `--no-color` disables colors. DETAIL uses the
actual probe timestamp.

When CSV export is enabled, the monitor sends each accepted result and
its frozen `StatsSnapshot` to `CsvLog` after updating statistics. One writer
thread reads a FIFO queue of at most 1,024 rows. A full queue drops the
incoming row and increments DROP. The header starts with `timestamp`, `sent`,
and `loss_eligible`, followed by `StatsSnapshot` fields in declaration order.
Append checks the header and final line terminator without scanning earlier
rows. The destination must be a regular file. The final path component
cannot be a symlink. An I/O failure disables logging for the session.
After workers stop, the writer has two seconds to drain the queue.
Exceeding that limit displays ERROR and may lose the last rows.

The build includes the MIT License, sorts Python sources, uses fixed ZIP metadata, and places the
entry point at the archive root. The zipapp module adds the Debian
interpreter line. The package excludes caches, tests, Git history, and
monitoring data.
