# Roadmap NetPing 0.1.0

Tahap 1 selesai dan disetujui. Tahap 2 selesai untuk review. Tahap 3–12
belum dikerjakan. Tunggu persetujuan sebelum memulai Tahap 3.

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
