# NetPing 1.0.0

NetPing is a lightweight Linux terminal dashboard for monitoring latency,
packet loss, and outages across multiple targets in real time.

NetPing is distributed under the [MIT License](LICENSE). See the
[1.0.0 release notes](docs/release-notes.md) for known limitations.

By default, NetPing pings the detected gateway, Cloudflare (1.1.1.1), and
Google (8.8.8.8). Only monitor targets you have permission to probe.

## Quick start

The primary platform is Debian 12 with Python 3.11, curses, `ping` from
iputils, and `ip` from iproute2. No pip packages or sudo access are required.
Use a UTF-8 terminal at least 100 columns wide and 8 rows high. The dashboard
is designed for a 117×8 XFCE Terminal window.

If you downloaded both release assets, verify them in the same directory
before running the application.

```sh
sha256sum -c netping.pyz.sha256
python3 -B netping.pyz
```

To build from source, run these commands from the project root.

```sh
python3 -B build.py
python3 -B dist/netping.pyz --version
python3 -B dist/netping.pyz
```

Press **Q** to exit. The zipapp contains the application code and runs
without `PYTHONPATH`. If either standard input or standard output is not a
terminal, NetPing validates the configuration and prints the target list
without sending probes or writing a CSV file.

## Configuration

```sh
python3 -B dist/netping.pyz -g -i 2 --scale 50 example.org
python3 -B dist/netping.pyz --ascii --no-color --history 90
python3 -B dist/netping.pyz --csv session.csv
```

Explicit hosts replace the default targets. Use IP addresses or ASCII
hostnames, including Punycode for internationalized names. Invalid arguments
produce exit code 2.

| Option | Behavior |
|---|---|
| `-g`, `--gateway` | Include the detected gateway. With no other hosts, monitor only the gateway. |
| `--gateway-ip IP` | Specify a gateway address without needing `-g`. |
| `-4`, `-6` | Force IPv4 or IPv6. For IPv6, specify a host or gateway. |
| `-i`, `--interval` | Positive probe interval in seconds. Default 1. |
| `-t`, `--timeout` | Positive ping timeout in seconds. Default 1. |
| `--history` | Number of samples retained per target. Default 60. |
| `--scale MS` | Fixed upper limit of the RTT graph. Default 200 ms. |
| `--offline-after` | Consecutive eligible failures required for OFFLINE. Default 3. |
| `--csv FILE` | Append one row for each probe result accepted by the statistics module. |
| `--ascii`, `--no-color` | Use ASCII sparklines or disable colors. |
| `-h`, `--help`, `-V`, `--version` | Show help or the version number. |

## Reading the dashboard

| Key | Action |
|---|---|
| P | Pause or resume the display. Probes and CSV logging continue. |
| V | Switch between RTT and DETAIL, even while paused. |
| R | Reset statistics and history for all targets. Uptime and existing CSV rows are preserved. |
| PgUp / PgDn | Change pages when the target list exceeds the available rows. |
| Q or Ctrl+C | Stop monitoring, restore the terminal, and print the session summary. |

Letter keys work in either case. NOW, MIN, AVG, MAX, and JITTER are in
milliseconds. A dash (`-`) means no value is available. An RTT of `<1`
means the reply took less than 1 ms. Jitter is the mean absolute difference
between adjacent exact round-trip times (RTTs). Failures, local errors,
and upper bounds break the sequence.

LOSS is the percentage of eligible probes lost. Only probes with sufficient
evidence of transmission and an eligible status count. OUT counts outages.
An outage starts with the first eligible failure and ends on the next
successful reply. DOWNTIME includes any ongoing outage. OFFLINE appears
when consecutive eligible failures reach the configured threshold.
Local errors leave packet loss and the failure streak unchanged.

DETAIL shows eligible, received, and lost counts, LOSS60 for the last
60 eligible probes or fewer, CURRENT and LONGEST outage durations, and
LAST UTC for the latest probe time. A trailing `~` marks a truncated name.
A series of `>` characters indicates that a number does not fit.

### HISTORY sparkline

Each cell represents one probe, with the newest on the right. Spacing shows
sample order. Slow probes can change the actual time between samples.
The terminal width determines how much history is visible. Each exact RTT
uses one Braille bar with two columns of dots. Values above the scale use
the tallest bar without changing the underlying statistics.

Normal RTTs use the terminal's default foreground. RTTs at or above 80%
of the scale appear in yellow (160 ms by default). Lost packets (`T` or `X`)
appear in red. Local errors (`!`) and timeouts without sufficient
transmission evidence (`t`) retain the default foreground.

| Symbol | Meaning |
|---|---|
| `⣀⣤⣶⣿` | Four Braille bar heights from low to high |
| `.:-=+*#@` | Eight levels in ASCII mode |
| `<` | Reply with an RTT upper bound |
| `T` / `t` | Timeout counted as lost / timeout without sufficient transmission evidence |
| `X` | Eligible network failure other than a timeout |
| `!` | Local error or ineligible unreachable result |
| `?` | Cancelled probe or unavailable RTT |
| Space | No sample yet |

### CSV export

Enable export with `--csv`. Use one process per local file. NetPing writes
comma-separated UTF-8 data with a single header and ISO 8601 timestamps
including the time zone. Each row records the target, probe status,
transmission evidence, connection state, exact RTT or upper bound, jitter,
packet loss, and outage statistics. Empty fields mean unavailable values.
Resetting statistics preserves existing rows. The writer flushes roughly
once a second and on normal exit. Files do not rotate automatically.

CSV files may contain private addresses. Store them in a private location
and keep monitoring data out of Git.

## User-local installation

After building from source, run these commands from
the project root without sudo.

```sh
python3 -B install.py
~/.local/bin/netping --version
~/.local/bin/netping
```

The installer copies the standalone zipapp and refuses to overwrite existing
files. Running `netping` without arguments uses a 0–200 ms scale.
Use `netping --scale 100` to override it for one session. Use the full path
if the directory is not on your `PATH`.

To uninstall, run this command from the project root using the same source version.

```sh
python3 -B uninstall.py
```

The uninstaller removes only a matching executable and leaves log files intact.

## Troubleshooting

- **WAITING** means NetPing has not detected a gateway. Other targets continue
  running. Check the active route or specify a gateway manually. **UNKNOWN**
  means the target is still awaiting data.
- For permission or DNS errors, check that `ping` is available and run it
  directly in a terminal. Sandbox restrictions alone do not establish an outage.
- Enlarge the window if the minimum-size message appears. Use `--ascii` if
  the font lacks Braille glyphs or renders them at the wrong width. Use
  `--no-color` if colors are hard to read. The terminal profile controls transparency.
- **CSV ERROR** means writing failed or did not finish. Check the directory,
  available space, header, and last row. Choose a new file and restart.
  **CSV DROP** reports how many rows the full queue could not accept.
- **NP-001 remains open.** Asyncio tests have stalled in the sandbox.
  Use an authorized Debian terminal for direct verification.

## Development

```sh
PYTHONPATH=src python3 -B -m netping
PYTHONPATH=src timeout --kill-after=3s 30s python3 -B -m unittest discover -s tests -v
```

See the [architecture](docs/architecture.md), [roadmap](docs/roadmap.md),
[test results and UAT checklist](docs/testing.md), [release notes](docs/release-notes.md),
and [Git workflow](docs/git-workflow.md).
