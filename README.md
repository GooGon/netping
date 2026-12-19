# NetPing 0.1.0

CLI pemantauan jaringan untuk Debian 12, Python 3.11 dan XFCE Terminal.
**Tahap 2 hanya memvalidasi konfigurasi dan menampilkan target.** Belum ada
akses jaringan, deteksi rute, antarmuka curses, penulisan CSV atau instalasi.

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
