# Roadmap NetPing 0.1.0

Tahap 1, 2, 2.1 dan implementasi teknis Tahap 3 disetujui oleh Project Owner.
Tahap 4–12 belum dimulai. Tunggu persetujuan Tahap 4.

## Hasil uji penerimaan Tahap 3

Seluruh 36 pengujian otomatis lulus, terdiri dari 15 regresi Tahap 2
dan 21 pengujian backend serta parser. Suite menggunakan fixture, mock
dan proses Python lokal tanpa memerlukan akses ICMP.

Project Owner menguji backend langsung melalui XFCE Terminal di luar
sandbox tanpa sudo atau perubahan konfigurasi sistem. Keenam pemeriksaan
menghasilkan `SUCCESS`, `exit_code=0`, `sent=True`, `loss_eligible=True`
dan `error=None`.

| Target | RTT (ms) |
|---|---:|
| Loopback IPv4 | 0.031 |
| Loopback IPv6 | 0.036 |
| Gateway aktif saat pengujian | 3.75 |
| Cloudflare | 63.4 |
| Google | 62.6 |
| Resolusi nama dan ICMP ke example.org | 133.0 |

RTT di atas adalah hasil pengukuran sesaat. Gateway aktif dipakai sebagai
target uji. Penemuan gateway otomatis tetap dijadwalkan pada Tahap 5.

## Tahapan pengembangan

| Tahap | Cakupan dan kriteria verifikasi |
|---|---|
| 1 | Lingkungan dan rancangan. Pengguna memverifikasi ICMP ketiga target serta rute pada terminal langsung |
| 2 | Struktur, CLI, Config, versi, dokumentasi dan unittest tanpa jaringan |
| 3 | Backend iputils dan parser. Fixture sukses, timeout, unreachable, DNS, izin, sandbox terkonfirmasi dan error lokal. Uji pembatalan dan cleanup |
| 4 | Statistik RTT dan jitter, loss sesi dan rolling 60 sampel. Kecualikan error nonjaringan. Uji outage counter, total downtime dan longest outage dengan jam simulasi |
| 5 | asyncio multi-host independen, gateway dan interface dinamis, status dan recovery. Uji reconnect, perubahan rute dan timeout terisolasi |
| 6 | curses responsif, warna, resize, scroll, R, P pause/resume tampilan sambil monitoring berjalan, Q/q dan Ctrl+C, ringkasan sesi per host setelah keluar |
| 7 | Grafik Unicode/ASCII, auto-scaling dan opsi skala tetap. History dalam sampel, label waktu dari timestamp aktual sesuai interval dan jeda |
| 8 | CSV opsional, append, flush, kegagalan I/O dan kelanjutan logging saat tampilan dijeda |
| 9 | Integrasi, uji 24 jam, cleanup dan profil CPU/RAM. Sasaran awal tiga host interval 1 detik di bawah 2% satu core dan 35 MiB RAM aplikasi, respons keluar normal di bawah 250 ms |
| 10 | install.py dan uninstall.py berbasis zipapp, uji konflik dan uninstall aman di direktori proyek |
| 11 | Finalisasi README, docs/testing.md dan panduan troubleshooting |
| 12 | Setelah persetujuan, instal ke ~/.local/bin/netping dan verifikasi CLI dari luar workspace |

Perbarui dokumen dan pengujian di setiap tahap. Catat hasil aktual secara
terpisah dari sasaran performa. Jangan mengubah jaringan untuk simulasi.

## Kriteria penerimaan Ultra-wide Compact

Dashboard permanen XFCE Terminal 117×8 menjadi target utama. Minimum
100 kolom dan 8 baris. Implementasi menunggu tahap UI.

| Tahap | Pekerjaan dan verifikasi tambahan |
|---|---|
| 6 | Pilih mode otomatis, tangani resize langsung dan sediakan V untuk menggilir mode yang muat tanpa memutus monitoring. Pertahankan latar terminal. Uji layout 117×8, 100×8 dan 120×8 di tests/test_layout.py. Pastikan header dan pintasan ringkas, ketiga target bawaan terlihat tanpa scroll, satu baris per target, tanpa wrapping atau baris berlebih |
| 7 | Pada ketiga ukuran, uji sparkline horizontal bersama status, RTT kini, rata-rata, maksimum, jitter dan packet loss. Uji timeout, nama panjang, nilai besar dan fallback ASCII. Verifikasi tidak ada kedipan di XFCE Terminal saat pembaruan, resize dan pergantian mode |
| 9 | Profilkan CPU dan RAM dashboard 117×8 selama uji 24 jam dan uji beberapa hari. Periksa tren memori, jumlah task dan proses anak, serta kontinuitas sampel saat resize dan V. Gunakan sasaran performa Tahap 9 di atas |

## Checkpoint lokal dan persiapan GitHub

- Tahap 2 dan 2.1 tersimpan dalam commit lokal `c349ce0`.
- Tahap 3 beserta hasil uji penerimaan tersimpan dalam commit lokal `f78769e`.
- Tata kelola Git dan GitHub sedang diselesaikan. [Panduan Project Owner](git-workflow.md)
  disiapkan untuk review sebelum staging dan commit ketiga.
- Push pertama ke repository Private masih menunggu persetujuan tersendiri.
  Tahap 4 belum dimulai dan memerlukan persetujuan eksplisit.
