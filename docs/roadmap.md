# NetPing 1.0.0 roadmap

The Project Owner approved Phases 1, 2, and 2.1, the technical implementation
of Phase 3, and Phases 4, 5, and 6. Phases 7–12 reached **RELEASE CANDIDATE —
PENDING FINAL UAT**. The Project Owner subsequently approved the final
visual UAT and authorized user-local installation and public release as 1.0.0.

## Phase 3 acceptance results

All 36 automated tests passed, including 15 Phase 2 regression tests and
21 backend and parser tests. The suite used fixtures, mocks, and local Python
processes without requiring ICMP access.

The Project Owner tested the backend directly in XFCE Terminal outside
the sandbox, without sudo or system configuration changes. All six checks
returned `SUCCESS`, `exit_code=0`, `sent=True`, `loss_eligible=True`,
and `error=None`.

| Target | RTT (ms) |
|---|---:|
| IPv4 loopback | 0.031 |
| IPv6 loopback | 0.036 |
| Active gateway at test time | 3.75 |
| Cloudflare | 63.4 |
| Google | 62.6 |
| Name resolution and ICMP to example.org | 133.0 |

These RTTs are point-in-time measurements. The active gateway served as a
test target. Automatic gateway detection was tested separately in Phase 5.

## Development phases

| Phase | Scope and verification criteria |
|---|---|
| 1 | Environment and design. The user verifies routes and ICMP for all three targets in a local terminal. |
| 2 | Project structure, CLI, Config, version, documentation, and offline unit tests. |
| 3 | iputils backend and parser. Cover success, timeout, unreachable, DNS, permission, confirmed sandbox restrictions, and local errors with fixtures. Test cancellation and cleanup. |
| 4 | RTT, jitter, session loss, and rolling loss over 60 samples. Exclude nonnetwork errors. Test outage count, total downtime, and longest outage using a simulated clock. |
| 5 | Independent asyncio monitoring across hosts, dynamic gateway and interface detection, status, and recovery. Test reconnection, route changes, and isolated timeouts. |
| 6 | Responsive curses UI, colors, resizing, scrolling, R, P to pause or resume the display while monitoring continues, Q/q and Ctrl+C, and per-host summaries on exit. |
| 7 | Braille and ASCII graphs with a configurable fixed scale. Store history in samples. Use actual timestamps for time labels to reflect intervals and pauses. |
| 8 | Optional CSV, appending, flushing, I/O failures, and continued logging while paused. |
| 9 | Integration, a 24-hour test, cleanup, and CPU and memory profiling. Initial targets for three hosts at one-second intervals are below 2% of one core, below 35 MiB of application memory, and normal exit in under 250 ms. |
| 10 | Zipapp-based `install.py` and `uninstall.py`. Test conflicts and safe removal inside the project. |
| 11 | Finalize README, docs/testing.md, and troubleshooting guidance. |
| 12 | After approval, install to `~/.local/bin/netping` and verify the CLI outside the workspace. |

Update documentation and tests at every phase. Record measurements separately
from performance targets. Never change the network to simulate faults.

## Ultra-wide Compact acceptance criteria

The primary target is an always-on 117×8 dashboard in XFCE Terminal.
The minimum is 100 columns by 8 rows. Phase 6 introduced the dashboard.
The release candidate includes graphs.

| Phase | Additional work and verification |
|---|---|
| 6 | Select views automatically, handle resize immediately, and let V cycle through views that fit without stopping monitoring. Preserve the terminal background. Test 117×8, 100×8, and 120×8 in `tests/test_layout.py`. Keep the header and shortcuts short and show all three default targets, one per row, without scrolling, wrapping, or extra rows. |
| 7 | At all three sizes, test horizontal sparklines alongside status, current, average and maximum RTT, jitter, and packet loss. Cover timeouts, long names, large values, and ASCII fallback. Check for flicker in XFCE Terminal during updates, resizing, and view changes. |
| 9 | Profile CPU and memory at 117×8 over 24 hours and multiple days. Track memory trends, task and child counts, and sample continuity during resizing and view changes with V. Use the Phase 9 performance targets above. |

## GitHub integration — completed December 20, 2026

- Local commit `c349ce0` contains Phases 2 and 2.1.
- Local commit `f78769e` contains Phase 3 and its acceptance results.
- The third commit contains governance rules and the [Project Owner's guide](git-workflow.md).
  The Project Owner completed the first push and verified the private
  `GooGon/netping` repository in XFCE Terminal and a browser.
- At verification, `main`, `origin/main`, and the GitHub branch pointed to
  `2362a22ab44677b5ab8baaed777002e6f0853984`. The local check before this
  record showed three commits, 20 tracked files, a clean working tree,
  zero ahead, and zero behind. The investigation did not contact the server again.

## NP-001 — Potential intermittent asynchronous test hang

The initial investigation was **COMPLETED** on December 20, 2026.
The Project Owner **APPROVED** the findings within the scope of those tests.

| Field | Initial assessment |
|---|---|
| Defect status | OPEN |
| Severity | MEDIUM (provisional) |
| Reproducibility | NOT REPRODUCED |
| Root cause | UNKNOWN |
| Resolution | UNRESOLVED |

The initial session before the governance commit stopped reporting results
during the timeout test. Two reruns passed in 1.850 and 1.859 seconds.
The original session had still not returned an exit status when checked.
That did not establish whether the Python process was still running.

### Sequential tests at 2362a22

Each run used a fresh Python process with `PYTHONPATH=src`, `-B`, and
`unittest -v`. An external supervisor used `Popen.communicate` with a
12-second limit per run. A monotonic clock measured seconds from just
before launch through output collection. No earlier processes were stopped.
A and D used `discover -s tests`. C ran `test_cancel_reaps_child` followed
by `test_timeout_independent_and_reaped` in `tests.test_ping.BackendTests`.

Baseline A passed 36/36 in 2.0451 seconds. Read each pair of columns
top to bottom, in order C01–C10, C11–C20, then D01–D10.

| C | Seconds | C | Seconds | D | Seconds |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.4896 | 11 | 1.4985 | 1 | 2.1079 |
| 2 | 1.4993 | 12 | 1.4937 | 2 | 2.0084 |
| 3 | 1.4865 | 13 | 1.4889 | 3 | 2.0219 |
| 4 | 1.4856 | 14 | 1.4958 | 4 | 2.0073 |
| 5 | 1.5171 | 15 | 1.4952 | 5 | 2.0294 |
| 6 | 1.4919 | 16 | 1.4918 | 6 | 2.0113 |
| 7 | 1.5041 | 17 | 1.4874 | 7 | 2.0259 |
| 8 | 1.4865 | 18 | 1.4953 | 8 | 2.0365 |
| 9 | 1.4932 | 19 | 1.4994 | 9 | 2.0732 |
| 10 | 1.4970 | 20 | 1.4874 | 10 | 2.0002 |

| Group | Runs | Min | Mean | Max |
|---|---:|---:|---:|---:|
| C, two focused tests | 20 | 1.4856 | 1.4942 | 1.5171 |
| D, repeated regression | 10 | 2.0002 | 2.0322 | 2.1079 |
| A and D, all regression runs | 11 | 2.0002 | 2.0334 | 2.1079 |
| All runs | 31 | 1.4856 | 1.6855 | 2.1079 |

All 31 runs passed with exit code 0, totaling 436 passing cases including
repetitions. There were zero failures, errors, skips, external timeouts,
or observed hangs. The reviewed output showed no pending tasks, unclosed
resources, or tracebacks. Simulated timeouts were expected. Workspace checks
before and after the series showed no Python test processes or NetPing
children. Process visibility was limited to the sandbox. Long-term memory
and descriptor usage were not measured.

### Findings and decisions

- In `src/netping/ping.py`, the watchdog starts after spawn. The test allows
  0.25 seconds plus a one-second grace period. `shield` protects pipe reads.
  On timeout or cancellation, cleanup stops the child if needed, awaits the
  reader, and calls `wait()`. Spawn and cleanup have no independent deadlines.
- In `tests/test_ping.py`, the local child sleeps for 30 seconds. The start
  signal has a three-second limit, but the final task wait has no test-level
  timeout. The ordering of child exit, pipe EOF, cancellation, and event loop
  shutdown warrants further study. `IsolatedAsyncioTestCase` closes the runner
  after each test. Both tests check the child's return code. `PingResult`
  retains no process handle.
- The initial investigation found no evidence identifying a race, orphaned
  process, leak, sandbox effect, or missing runner output as the cause.
  No stack trace was available for the earlier incident. Fresh processes
  do not test resource accumulation within a single long monitoring session.

### NP-001 risk controls

The initial Phase 4 decision was **CONDITIONAL GO**. The recurrence update
below records the subsequent decision.

- Limit Phase 4 to statistics and outage tracking. Use synthetic `PingResult`
  objects for statistics tests. Changes to the asynchronous backend require
  separate approval.
- Use an external timeout for regression tests. If NP-001 recurs, stop the
  series and collect diagnostics without personal data. Where available,
  record stacks, spawn timing, EOF, wait state, task status, and loop shutdown.
- Reassess NP-001 before Phase 5 integration. During Phase 9, measure
  long-term stability and check for memory, descriptor, task, and child
  process leaks within one long session.

## NP-001 — recurrence update

The sandbox baseline reached the 12-second external timeout (exit 124).
The investigation reopened. Diagnostics identified EPERM on the asyncio
self-pipe in the sandbox. Evidence strongly suggests an environmental
factor, but the historical root cause remains UNKNOWN. NP-001 is
**OPEN — Known Issue**, provisionally HIGH and UNRESOLVED. Further
investigation is paused. The Project Owner reported 36/36 passing in
1.893 seconds in XFCE Terminal (exit 0) and authorized Phase 4.
The Phase 3 backend remained unchanged.

## Phase 4 — APPROVED

The [statistics contract](architecture.md#phase-4--per-target-statistics)
reflects the Project Owner's decisions on jitter gaps and the OFFLINE threshold.

| Acceptance criteria | Evidence |
|---|---|
| AC-401–404, 410, 414 | RTT, interrupted jitter sequences, RTT bounds, session and rolling loss over 60 samples, and exclusion of local errors. |
| AC-405–409, 415 | Monotonic time with a fixed wall clock, active and completed outages, repeated snapshots, and the OFFLINE threshold. |
| AC-411–413 | Isolation, reset, and 10,000 probes with history capacity 3, rolling window 60, 7,500 received, 2,500 lost, and mean RTT 2 ms. |
| AC-416–417 | Focused tests passed 14/14 in 0.089 seconds in the sandbox. The authorized full regression outside the sandbox passed 50/50 in 1.950 seconds, including 15 Phase 2 and 21 Phase 3 tests. Exit 0 with no failures, errors, skips, or external timeouts. |
| AC-418–421 | Standard library only, backend preserved, data available for 117×8. Rendering was scheduled for Phases 6–7 and long-term memory profiling for Phase 9. Phase 5 had not started at the Phase 4 review. |

## Phase 5 — APPROVED

FR-501–512 are available through the Python API. See the
[monitoring architecture](architecture.md#phase-5--route-detection-and-monitoring).
The existing CLI, backend, and statistics remained unchanged.

| Criteria | Verification |
|---|---|
| 1–3 | A 3.6-second Debian 12 smoke test detected the same gateway twice. The gateway and both internet targets each received four replies with no loss. Mocks covered manual and duplicate targets. |
| 4–8 | Tests covered statistics isolation, timeouts, slow probes, intervals, cancellation, and local errors. No other asyncio tasks remained after the smoke test. |
| 9–10 | Simulated route loss, reconnection, interface change during a probe, snapshots, and reset during a probe. |
| 11–12 | Baseline 50/50 in 1.935 seconds. Focused tests 14/14 in 0.200 seconds. Final regression 64/64 in 2.112 seconds, exit 0. |

NP-001 remained **OPEN — Known Issue**. Regression and smoke tests ran
outside the sandbox with approval. No further investigation took place.
IPv6 routing and fallback tests used synthetic data. Long-term stability
testing was scheduled for Phase 9. Phase 6 had not started at review time.

## Phase 6 — APPROVED

The CLI and UI package implement FR-601–612. See the
[dashboard contract](architecture.md#phase-6--curses-dashboard).

| Verification | Result |
|---|---|
| Baseline regression | 64/64 passed in 2.146 seconds. |
| Layout and UI | 13/13 passed in 0.082 seconds. Coverage included 100×8, 117×8, 120×8, screen boundaries, manual targets, pause, reset, view switching, resizing, colors, and shutdown. |
| Final regression | 77/77 passed in 2.542 seconds, exit 0. |
| Linux pseudoterminal | Real curses with `TERM=xterm-256color` and synthetic gateway and probes. Tested three targets, P, V, R, resizing down to 95×7 and back, Q, and SIGINT. Both exit paths printed a summary, returned 0, and restored terminal attributes. |

NP-001 remained **OPEN — Known Issue**. The full regression ran outside
the sandbox with approval. Phase 7 had not started at the Phase 6 review.

### Phase 6 UAT in XFCE Terminal

The Project Owner approved Phase 6 after testing the dashboard directly.
The 117×8 layout, background transparency, status colors, readability,
real-time monitoring, P, V, R, Q, and live resizing passed UAT. The Project
Owner found no visual or functional blockers.

The session summary, terminal restoration, and handling of windows below
the minimum size passed automated tests. These three items were not
verified separately during the hands-on UAT.

## Phases 7–12 — release preparation

| Phase | Results and acceptance limits |
|---|---|
| 7 | Fixed-scale Braille bars and ASCII sparklines per the latest decision. The Project Owner approved final visual UAT in XFCE Terminal. Default range 0–200 ms. |
| 8 | Optional CSV with append, flushing, error reporting, and a bounded queue. |
| 9 | Short Debian profile completed. The 24-hour and multi-day tests remain outstanding. |
| 10 | Standalone zipapp build and local installer and uninstaller. |
| 11 | User and developer guides, troubleshooting, and release notes. |
| 12 | The Project Owner authorized installation, tagging, and public distribution of 1.0.0 under the MIT License after security review. |

See [test results](testing.md). NP-001 remains **OPEN — Known Issue**.
