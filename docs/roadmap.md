# Roadmap NetPing 0.1.0

Tahap 1, 2, 2.1 dan implementasi teknis Tahap 3 disetujui oleh Project Owner.
Tahap 4 **APPROVED**. Tahap 5 **APPROVED**.
Tahap 6 **APPROVED**. Tahap 7–12 belum dimulai.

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
target uji. Penemuan gateway otomatis diuji terpisah pada Tahap 5.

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
100 kolom dan 8 baris. Dashboard dasar tersedia sejak Tahap 6. Grafik menunggu Tahap 7.

| Tahap | Pekerjaan dan verifikasi tambahan |
|---|---|
| 6 | Pilih mode otomatis, tangani resize langsung dan sediakan V untuk menggilir mode yang muat tanpa memutus monitoring. Pertahankan latar terminal. Uji layout 117×8, 100×8 dan 120×8 di tests/test_layout.py. Pastikan header dan pintasan ringkas, ketiga target bawaan terlihat tanpa scroll, satu baris per target, tanpa wrapping atau baris berlebih |
| 7 | Pada ketiga ukuran, uji sparkline horizontal bersama status, RTT kini, rata-rata, maksimum, jitter dan packet loss. Uji timeout, nama panjang, nilai besar dan fallback ASCII. Verifikasi tidak ada kedipan di XFCE Terminal saat pembaruan, resize dan pergantian mode |
| 9 | Profilkan CPU dan RAM dashboard 117×8 selama uji 24 jam dan uji beberapa hari. Periksa tren memori, jumlah task dan proses anak, serta kontinuitas sampel saat resize dan V. Gunakan sasaran performa Tahap 9 di atas |

## Integrasi GitHub — selesai (20 Desember 2026)

- Tahap 2 dan 2.1 tersimpan dalam commit lokal `c349ce0`.
- Tahap 3 beserta hasil uji penerimaan tersimpan dalam commit lokal `f78769e`.
- Tata kelola dan [panduan Project Owner](git-workflow.md) tersimpan dalam
  commit ketiga. Project Owner menyelesaikan push pertama dan memverifikasi
  repository Private `GooGon/netping` melalui XFCE Terminal dan browser.
- Saat verifikasi, `main`, `origin/main` dan branch GitHub menunjuk ke
  `2362a22ab44677b5ab8baaed777002e6f0853984`. Pemeriksaan lokal sebelum
  dokumentasi ini mencatat 3 commit, 20 file tracked, working tree bersih
  serta ahead 0 dan behind 0. Tidak ada akses ulang ke server saat investigasi.

## NP-001 — Potential intermittent asynchronous test hang

Investigasi **COMPLETED** pada 20 Desember 2026. Project Owner menyetujui
hasil investigasi dalam cakupan pengujian ini (**APPROVED**).

| Aspek | Keputusan |
|---|---|
| Status defect | OPEN |
| Severity | MEDIUM (sementara) |
| Reproduksibilitas | NOT REPRODUCED |
| Akar penyebab | UNKNOWN |
| Resolusi | UNRESOLVED |

Sesi awal sebelum commit governance kehilangan hasil akhir saat uji timeout.
Dua pengulangan saat itu lulus dalam 1.850 dan 1.859 detik. Sesi lama masih
belum mengembalikan status keluar ketika diperiksa. Ini tidak membuktikan
proses Python masih berjalan.

### Pengujian berurutan pada 2362a22

Setiap eksekusi memakai proses Python baru dengan PYTHONPATH=src, -B dan
unittest -v. Pengawas eksternal menunggu maksimal 12 detik per eksekusi
melalui Popen.communicate. Durasi dalam detik diukur dengan jam monotonik
dari sebelum peluncuran sampai keluaran terkumpul. Tidak ada proses lama
yang dihentikan. A dan D memakai discover -s tests. C menjalankan
`test_cancel_reaps_child` lalu `test_timeout_independent_and_reaped`
dalam tests.test_ping.BackendTests.

Baseline A lulus 36/36 dalam 2.0451 detik. Tabel dibaca per kelompok kolom
dari atas ke bawah, C01–C10 lalu C11–C20 lalu D01–D10.

| C | Detik | C | Detik | D | Detik |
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

| Kelompok | Eksekusi | Min | Rata-rata | Maks |
|---|---:|---:|---:|---:|
| C, dua uji khusus | 20 | 1.4856 | 1.4942 | 1.5171 |
| D, regresi berulang | 10 | 2.0002 | 2.0322 | 2.1079 |
| A dan D, seluruh regresi | 11 | 2.0002 | 2.0334 | 2.1079 |
| Semua eksekusi | 31 | 1.4856 | 1.6855 | 2.1079 |

Seluruh 31 eksekusi PASS dengan exit code 0, total 436 kasus lulus termasuk
pengulangan. FAIL 0, ERROR 0, SKIP 0, timeout eksternal 0, hang teramati 0.
Tidak ada indikasi task tertunda, resource tidak ditutup atau traceback
pada keluaran yang diperiksa. Timeout simulasi dalam uji merupakan hasil
yang diharapkan. Proses Python uji dan child NetPing tidak terlihat pada
pemeriksaan workspace sebelum maupun sesudah rangkaian. Visibilitas proses
terbatas pada sandbox. Tidak ada pengukuran memori atau deskriptor jangka panjang.

### Temuan dan keputusan

- Dalam src/netping/ping.py, watchdog mulai setelah spawn. Uji memakai
  0.25 detik ditambah toleransi 1 detik. Pembacaan pipe dilindungi shield.
  Saat timeout atau pembatalan, cleanup menghentikan child jika perlu,
  menunggu reader lalu wait(). Spawn dan cleanup tidak punya batas mandiri.
- Dalam tests/test_ping.py, child lokal tidur 30 detik. Sinyal mulai dibatasi
  3 detik, tetapi penantian task akhir tidak dibatasi di tingkat test.
  Perubahan urutan exit child, EOF pipe, pembatalan dan penghentian event
  loop dapat ditelusuri lebih lanjut. IsolatedAsyncioTestCase menutup
  runner per test. Kedua uji memeriksa returncode child. Model PingResult
  tidak menyimpan handle proses.
- Belum ada bukti penyebab spesifik, termasuk race, orphan, kebocoran,
  pengaruh sandbox atau hilangnya pelaporan oleh runner. Tidak ada stack
  trace insiden lama. Pengulangan di proses baru tidak menguji akumulasi
  resource dalam satu sesi monitoring panjang.

### Pengendalian risiko NP-001

Keputusan awal untuk Tahap 4 adalah **CONDITIONAL GO**. Lihat pembaruan
di bawah untuk keputusan setelah gejala muncul kembali.

- Batasi Tahap 4 pada statistik dan pelacakan gangguan (outage tracking).
  Gunakan `PingResult` sintetis untuk pengujian statistik. Perubahan backend
  asynchronous memerlukan persetujuan terpisah.
- Gunakan pengawas timeout eksternal untuk regresi. Jika NP-001 muncul lagi,
  hentikan rangkaian dan kumpulkan diagnostik tanpa data pribadi. Jika tersedia,
  catat stack, waktu spawn, EOF, wait, status task dan penutupan event loop.
- Evaluasi ulang risiko NP-001 sebelum integrasi mesin monitoring Tahap 5.
  Pada Tahap 9, ukur stabilitas jangka panjang dan periksa kebocoran memori,
  deskriptor file, task serta proses anak dalam satu sesi panjang.

## NP-001 — pembaruan setelah gejala berulang

Baseline di sandbox mencapai timeout eksternal 12 detik (exit 124).
Investigasi dibuka kembali. Diagnostik menemukan EPERM pada self-pipe
asyncio di sandbox. Ada indikasi kuat pengaruh lingkungan, tetapi akar
penyebab insiden historis tetap UNKNOWN. NP-001 **OPEN — Known Issue**, HIGH sementara,
UNRESOLVED. Investigasi lanjutan dijeda. Project Owner melaporkan 36/36
lulus dalam 1,893 detik di XFCE Terminal (exit 0) dan mengizinkan Tahap 4.
Backend Tahap 3 dipertahankan.

## Tahap 4 — APPROVED

[Kontrak dan aturan](architecture.md#tahap-4--statistik-per-target)
mengikuti keputusan Project Owner tentang jeda jitter dan ambang OFFLINE.

| Kriteria penerimaan | Bukti |
|---|---|
| AC-401–404, 410, 414 | Uji RTT, jitter terputus, batas RTT, loss sesi dan jendela 60, pengecualian error lokal |
| AC-405–409, 415 | Waktu monotonik sintetis dengan waktu kalender tetap, outage aktif dan selesai, snapshot berulang, ambang OFFLINE |
| AC-411–413 | Isolasi, reset dan 10.000 probe dengan histori 3, rolling 60, 7.500 diterima, 2.500 hilang, rata-rata 2 ms |
| AC-416–417 | Uji khusus 14/14 dalam 0,089 detik di sandbox. Regresi lengkap di luar sandbox dengan izin 50/50 dalam 1,950 detik termasuk 15 tes Tahap 2 dan 21 tes Tahap 3. Exit 0, tanpa kegagalan, error, skip atau timeout eksternal |
| AC-418–421 | Standard library, backend tetap, data untuk 117×8 tersedia. Rendering menunggu Tahap 6–7 dan profil memori jangka panjang menunggu Tahap 9. Tahap 5 belum dimulai saat review Tahap 4 |

## Tahap 5 — APPROVED

Implementasi FR-501–512 tersedia melalui API Python. Lihat
[arsitektur monitoring](architecture.md#tahap-5--deteksi-rute-dan-monitoring).
CLI, backend dan statistik sebelumnya tetap utuh.

| Kriteria | Verifikasi |
|---|---|
| 1–3 | Smoke test Debian 12 selama 3,6 detik mendeteksi gateway yang sama pada dua pemeriksaan. Gateway dan dua target internet masing-masing menerima 4 balasan tanpa loss. Target manual dan duplikat diuji dengan mock. |
| 4–8 | Uji isolasi statistik, timeout, probe lambat, interval, pembatalan dan error lokal. Setelah smoke test tidak ada task asyncio lain yang tersisa. |
| 9–10 | Simulasi rute hilang, reconnect, perubahan interface saat probe aktif, snapshot dan reset saat probe berlangsung. |
| 11–12 | Baseline 50/50 dalam 1,935 detik. Uji khusus 14/14 dalam 0,200 detik. Regresi akhir 64/64 dalam 2,112 detik, exit 0. |

NP-001 tetap **OPEN — Known Issue**. Regresi penuh dan smoke test memakai
izin di luar sandbox. Tidak ada investigasi tambahan. Uji rute IPv6 dan
fallback menggunakan data sintetis. Uji stabilitas jangka panjang menunggu
Tahap 9. Tahap 6 belum dimulai saat review Tahap 5.

## Tahap 6 — APPROVED

FR-601–612 diterapkan melalui CLI dan paket ui. Lihat
[kontrak dashboard](architecture.md#tahap-6--dashboard-curses).

| Verifikasi | Hasil |
|---|---|
| Regresi awal | 64/64 lulus dalam 2,146 detik |
| Layout dan UI | 13/13 lulus dalam 0,082 detik. Cakupan 100×8, 117×8, 120×8, batas layar, target manual, pause, reset, pergantian view, resize, warna dan shutdown |
| Regresi akhir | 77/77 lulus dalam 2,542 detik, exit 0 |
| Terminal semu Linux | Curses asli dengan TERM=xterm-256color, gateway dan probe sintetis. Tiga target, P, V, R, resize hingga 95×7 dan kembali, Q dan SIGINT. Kedua jalur keluar menghasilkan ringkasan, exit 0 dan atribut terminal pulih |

NP-001 tetap **OPEN — Known Issue**. Regresi penuh dijalankan di luar
sandbox dengan izin. Tahap 7 belum dimulai.

### UAT Tahap 6 di XFCE Terminal

Project Owner menyetujui Tahap 6 setelah menguji langsung dashboard.
Tata letak 117×8, transparansi latar, warna status, keterbacaan,
pemantauan waktu nyata, tombol P, V, R dan Q serta perubahan ukuran
terminal saat aplikasi berjalan lulus UAT. Project Owner tidak menemukan
kendala visual atau fungsional yang menghalangi persetujuan.

Ringkasan sesi, pemulihan terminal dan penanganan ukuran di bawah minimum
lulus pengujian otomatis. Ketiganya belum diverifikasi secara terpisah
dalam UAT langsung.
