# NetPing 0.1.0

CLI pemantauan jaringan untuk Debian 12, Python 3.11 dan XFCE Terminal.
CLI Tahap 2 tetap memvalidasi konfigurasi dan menampilkan target. Backend
Tahap 3 dapat dipanggil terpisah untuk satu probe. Deteksi rute, monitoring
berulang, antarmuka curses, penulisan CSV dan instalasi belum tersedia.

## Jalankan dari akar proyek

```sh
PYTHONPATH=src python3 -B -m netping --help
PYTHONPATH=src python3 -B -m netping --version
PYTHONPATH=src python3 -B -m netping
PYTHONPATH=src python3 -B -m netping -g -i 0.5 -t 2 --history 90 example.org 1.1.1.1
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

Gunakan standard library saja. Opsi `-B` mencegah cache bytecode di NTFS.
Kode keluar 0 berarti bantuan, versi atau validasi berhasil. Kesalahan argumen
menghasilkan kode 2 dan pesan di stderr.

## Target dan opsi

Tanpa target, NetPing memilih gateway dinamis, Cloudflare (1.1.1.1) dan
Google (8.8.8.8). Host eksplisit menggantikan seluruh daftar. Gunakan IP atau
hostname ASCII (punycode untuk IDN). Validasi sintaks tidak memeriksa DNS.

| Opsi | Makna konfigurasi |
|---|---|
| `-g`, `--gateway` | Sertakan gateway dinamis. Tanpa host lain hanya gateway |
| `--gateway-ip IP` | Sertakan gateway manual tanpa perlu -g |
| `-4`, `-6` | Paksa keluarga IP. Untuk -6 berikan host atau gateway karena target internet bawaan IPv4 |
| `-i`, `--interval` | Interval positif dalam detik, default 1 |
| `-t`, `--timeout` | Timeout positif dalam detik, default 1 |
| `--history` | Jumlah sampel grafik, default 60 |
| `--offline-after` | Jumlah kegagalan jaringan berturut-turut, default 3 |
| `--csv FILE` | Path log opsional, belum dibuka atau diperiksa aksesnya |
| `--ascii`, `--no-color` | Grafik ASCII dan mode tanpa warna |
| `-h`, `--help`, `-V`, `--version` | Bantuan dan versi |

Instalasi zipapp ke `~/.local/bin/netping` dan uninstall direncanakan pada
Tahap 10–12. Lihat [arsitektur](docs/architecture.md) dan [roadmap](docs/roadmap.md).

## Uji manual Tahap 3

Dari akar proyek di XFCE Terminal, contoh ini mengirim satu ping per alamat
menggunakan iputils. Untuk menguji gateway, ganti salah satu target dengan
alamat gateway aktif dari `ip route show default`. Hostname memerlukan DNS.

```sh
PYTHONPATH=src python3 -B - 127.0.0.1 ::1 1.1.1.1 8.8.8.8 <<'PY'
import asyncio
from netping.cli import parse_args
from netping.ping import ping_once

async def main():
    config = parse_args()
    for target in config.hosts:
        result = await ping_once(target, config)
        print(result, "loss_eligible=", result.loss_eligible)

asyncio.run(main())
PY
```

Periksa status, exit_code, sent dan loss_eligible. Kolom terakhir adalah
properti Python yang dapat dibaca dengan `result.loss_eligible`.
Jika ICMP dibatasi, pertahankan konfigurasi sistem dan catat pesan error.

## Pengelolaan versi

Lihat [panduan Git dan GitHub untuk Project Owner](docs/git-workflow.md)
untuk meninjau perubahan dan membedakan izin staging, commit lokal dan push.

## Statistik Tahap 4

Status **APPROVED** oleh Project Owner.

Contoh Python dari akar proyek dengan data sintetis tanpa akses jaringan.

```sh
PYTHONPATH=src python3 -B - <<'PY'
from netping.config import Config
from netping.models import PingResult, PingStatus
from netping.stats import TargetStats

host = "example.org"
stats = TargetStats(host, Config(hosts=(host,)))
stats.update(PingResult(host, PingStatus.TIMEOUT, sent=True, monotonic_timestamp=2))
s = stats.snapshot(5)
print(s.state.name, s.offline, s.current_outage_s)  # DOWN False 3
stats.reset()
PY
```

Outage dimulai saat kegagalan eligible pertama. Opsi `--offline-after`
mengatur kapan OFFLINE aktif. Error lokal tidak mengubah hitungan kegagalan.
Lihat [kontrak statistik](docs/architecture.md#tahap-4--statistik-per-target).
