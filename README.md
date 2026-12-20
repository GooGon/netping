# NetPing 0.1.0

CLI pemantauan jaringan untuk Debian 12, Python 3.11 dan XFCE Terminal.
Di terminal interaktif, NetPing menjalankan dashboard curses dan mengirim
ping berulang ke target pilihan. Jika stdin atau stdout bukan terminal,
CLI hanya memvalidasi konfigurasi dan mencetak daftar target tanpa probe.
Grafik, penulisan CSV dan instalasi belum tersedia.

## Jalankan dari akar proyek

```sh
PYTHONPATH=src python3 -B -m netping --help
PYTHONPATH=src python3 -B -m netping --version
PYTHONPATH=src python3 -B -m netping
PYTHONPATH=src python3 -B -m netping -g -i 0.5 -t 2 --history 90 example.org 1.1.1.1
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

Gunakan standard library saja. Opsi `-B` mencegah cache bytecode di NTFS.
Kode keluar 0 berarti bantuan, versi, validasi atau sesi selesai normal. Kesalahan argumen
menghasilkan kode 2 dan pesan di stderr.

## Dashboard Tahap 6

Status **APPROVED** oleh Project Owner.

Gunakan XFCE Terminal 117×8 atau lebih besar. Minimum 100×8. Jika ukuran
kurang, perbesar jendela. Monitoring tetap berjalan ketika pesan minimum
ditampilkan. Tiga target bawaan muat dalam delapan baris tanpa scroll.

| Tombol | Fungsi |
|---|---|
| P | Bekukan tampilan atau kembali ke data langsung. Probe dan statistik terus berjalan. |
| V | Ganti tampilan utama dan detail, termasuk ketika dijeda. |
| R | Mulai statistik baru untuk semua target, termasuk saat dijeda. Uptime aplikasi tidak berubah. |
| Q atau Ctrl+C | Hentikan monitoring dan tampilkan ringkasan terbaru per target. |
| PgUp / PgDn | Pindah halaman jika target manual melebihi kapasitas layar. |

Tombol huruf menerima kapital dan huruf kecil. NOW, MIN, AVG, MAX dan
JITTER dalam ms. LOSS menunjukkan kehilangan paket sesi, OUT jumlah
gangguan dan DOWNTIME total durasinya. Tampilan detail memuat jumlah
eligible, diterima, hilang, LOSS60 untuk maksimal 60 probe eligible,
CURRENT untuk durasi gangguan aktif dan LONGEST untuk gangguan terlama.
Tanda `-` berarti data belum tersedia, `<1` berarti kurang dari satu ms,
`~` menandai nama terpotong dan deret `>` menandai angka terlalu lebar.
Gunakan `--no-color` untuk tampilan monokrom.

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

## Monitoring Tahap 5

Status **APPROVED** oleh Project Owner.

Contoh ini mengirim ping nyata selama lima detik ke gateway dinamis dan
dua target internet bawaan. Hanya nomor target dan hitungan yang dicetak.

```sh
PYTHONPATH=src python3 -B - <<'PY'
import asyncio
from netping.config import Config
from netping.monitor import Monitor

async def main():
    async with Monitor(Config()) as monitor:
        await asyncio.sleep(5)
        view = monitor.snapshot()
        if view.waiting:
            print("Gateway WAITING")
        for number, target in enumerate(view.targets, 1):
            print(number, target.received_count, target.lost_count)

asyncio.run(main())
PY
```

Untuk target pilihan gunakan `Config(hosts=("example.org",), interval=2)`.
Tambahkan `gateway=True` untuk menyertakan gateway dinamis atau berikan
`gateway_ip` untuk gateway manual. Monitoring berjalan selama blok
`async with` aktif. Keluar dari blok menunggu pembersihan task.
