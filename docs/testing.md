# NetPing verification history

Use Debian 12 and Python 3.11. Run these commands in sequence from the
project root. Stop the series if the watchdog fires.

```sh
PYTHONPATH=src timeout --kill-after=3s 30s python3 -B -m unittest discover -s tests -v
python3 -B build.py
env -u PYTHONPATH python3 -B dist/netping.pyz --help
env -u PYTHONPATH python3 -B dist/netping.pyz --version
```

## Automated results for the 0.1.0 release candidate

The initial candidate baseline passed 77/77 in 2.533 seconds. The final
regression for that build passed 87/87 in 3.508 seconds, exit 0, with no
failures, errors, skips, or external timeouts. Because of NP-001, the full
regression ran outside the sandbox with approval. Synthetic tests covered
widths of 100, 117, and 120 columns at 8 rows, scaling, failure markers,
encoding, CSV, a full queue, I/O errors, repeat builds, and installation conflicts.

The zipapp ran without `PYTHONPATH` from a temporary directory inside the
project. Two curses sessions in a Linux pseudoterminal used three live
targets. Unicode mode logged 21 successful probes. While the display was
paused, the number of readable CSV rows increased from 7 to 15. Monochrome
ASCII mode with export disabled added no rows. Tests covered P, V, R,
resizing to 100×8, 95×7, 120×8, and 117×8, and the session summary.
Q and SIGINT both returned exit code 0 and restored terminal attributes.
Temporary CSV files were removed automatically. Installation and removal
were also tested with a temporary `HOME` under `dist`, including running
the copied executable. No permanent installation took place.

## Short performance profile

The dashboard ran from source with three live targets, a one-second
interval, 60 samples of history, CSV disabled, and a 117×8 pseudoterminal.
CPU usage was calculated by dividing `process_time` by elapsed monotonic
time. Measurements used Linux `ru_maxrss` and sampled `/proc` and
`asyncio.all_tasks` approximately once a second. CPU and resident set size
(RSS) cover the application process only, excluding children. Exit latency
was measured from sending Q until the process ended.

| Metric | Result |
|---|---|
| Dashboard runtime | 64.824 seconds |
| Replies per target in dashboard order | 65, 63, 63 |
| Mean CPU usage as a percentage of one core | 1.96% |
| First and last sampled RSS | 21.88 MiB each |
| Peak RSS | 23.77 MiB |
| Maximum observed tasks / descriptors / child processes | 14 / 13 / 3 |
| After shutdown | 1 measurement task, 7 descriptors as at startup, 0 children |
| Exit | 52.6 ms, terminal restored |

The short run met the initial targets and showed no sustained resource
growth. Periodic sampling can miss spikes. These measurements do not
establish stability over 24 hours or multiple days.

## Final UAT checklist for XFCE Terminal

- Run the package as described in the README at 117×8, 100×8, and 120×8.
  Check all three target rows, number readability, transparency, colors,
  and flicker.
- Verify the default 0–200 ms scale and 160 ms yellow threshold without
  arguments. Try `--scale 100` for an 80 ms threshold and compare with
  `--ascii --no-color`. Test DETAIL, pause, resume, reset, and resizing
  below the minimum.
- Use a new CSV file in a private location. Confirm that new rows appear
  while paused, unavailable fields are empty, and reopening the file does
  not duplicate the header.
- Test Q and Ctrl+C separately. Verify the summary and terminal restoration.
- Before claiming long-term stability, repeat the test over 24 hours and
  multiple days. Track CPU, RSS, descriptors, tasks, and child processes.

## Braille visual revision

Use synthetic samples for all targets to test color placement at 100×8,
117×8, and 120×8. Check normal RTTs, the exact 80% threshold, eligible
and ineligible timeouts, lost packets, local errors, and RTT upper bounds.
Also test a color change with unchanged bar height, ASCII, and monochrome.

The final regression for the Braille bar revision passed 90/90 in 3.474 seconds.

## NetPing 1.0.0 release verification

The Project Owner approved final visual UAT. The English localization
regression passed 92/92 in 3.500 seconds. The 1.0.0 release regression
passed 92/92 in 3.533 seconds with exit code 0. Two independent builds
produced identical 46,325-byte zipapps, including the MIT License.
The checksum verification passed. The earlier performance data and
endurance testing limits above still apply.
