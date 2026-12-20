# NetPing v1.0.0

NetPing is a lightweight Linux terminal dashboard for monitoring latency,
packet loss, and outages across multiple targets in real time. It detects
the default gateway automatically and works in XFCE Terminal windows as
small as 100×8, with 117×8 as the primary layout.

- Track round-trip time, jitter, session and rolling loss, and downtime.
- View Braille or ASCII sparklines with a default range of 0–200 ms.
- Press P to pause the display, V to switch views, R to reset statistics,
  and Q to quit. Probes and optional CSV logging continue while paused.

## Getting started

On Debian 12, use Python 3.11 with curses, iputils ping, and iproute2.
Download both assets to the same directory and verify the checksum before
running the zipapp. No pip packages or sudo access are required.

```sh
sha256sum -c netping.pyz.sha256
python3 -B netping.pyz
```

SHA-256 for `netping.pyz`

```text
8071bf41d9ab9a892b233fbd0cfa6ba590714793db9842c65ac2a09aa243c3d5
```

## Known issues and limitations

NP-001 remains **OPEN**. An asynchronous test stalled in a sandbox.
The historical root cause remains unconfirmed. The 24-hour and multi-day
endurance tests are outstanding. CSV files do not rotate automatically
and may contain private network addresses.

NetPing is distributed under the MIT License.
See the [user guide](https://github.com/GooGon/netping/blob/v1.0.0/README.md)
and [verification results](https://github.com/GooGon/netping/blob/v1.0.0/docs/testing.md).
