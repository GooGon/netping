# Keputusan arsitektur NetPing

Debian 12, Python 3.11 dan XFCE Terminal merupakan target utama. Standard
library menjaga instalasi ringan dan mendukung distribusi zipapp tunggal.

## Fondasi aktif

`__main__.py → cli.parse_args() → config.Config`. Versi berasal dari
`__init__.py`. Argparse menangani opsi campuran, bantuan dan kesalahan.
Config berupa dataclass beku dengan slots dan tuple host. Validasi terpusat
tidak memerlukan DNS, ping atau curses. Gateway dinamis direpresentasikan
dengan gateway aktif tanpa gateway_ip. Alamat aktual baru dicari saat runtime.
Keluarga 0 berarti otomatis. Aturan pemilihan target ada di README.

## Alur runtime yang direncanakan

1. `__main__.py` memanggil `ui/screen.py` untuk event loop, curses.wrapper dan shutdown. `models.py`
   memuat hasil bertipe, timestamp aktual dan status per target.
2. `gateway.py` membaca rute default via ip route sesuai keluarga dan metrik,
   dengan fallback /proc/net/route untuk IPv4. Periksa ulang gateway dan
   interface secara berkala serta setelah reconnect. Jika belum ada rute,
   tampilkan WAITING dan coba lagi. Pisahkan statistik saat identitas gateway
   atau interface berubah. Jangan menerapkan hasil lama ke rute baru.
3. `monitor.py` menjadwalkan task asyncio independen per target memakai
   jam monotonik. Batasi subprocess, hindari probe tumpang tindih per host
   dan lewati jadwal yang terlewat tanpa mengirim rentetan ping.
4. `ping.py` menjalankan satu ping Linux per probe dengan argumen terpisah,
   tanpa shell, locale C khusus child, batas waktu dan cleanup subprocess.
   Pisahkan balasan, timeout ICMP, unreachable, DNS, permission, pembatasan
   sandbox terkonfirmasi dan error lokal. EPERM saja tidak membuktikan sandbox.
   Jangan anggap proses gagal dimulai atau dibatalkan sebagai paket hilang.
5. `stats.py` menghitung statistik per target sesuai kontrak Tahap 4
   di bawah. Jendela loss 60 sampel eligible terpisah dari histori grafik.
6. Tampilan dapat menunjukkan UNKNOWN, ONLINE, TIMEOUT dan OFFLINE.
   Outage dimulai pada kegagalan eligible pertama. OFFLINE mengikuti
   ambang konfigurasi. Tetap coba saat offline dan pulih pada balasan pertama.
7. `ui/screen.py`, `layout.py`, `colors.py` dan `graph.py` menangani curses,
   resize, scroll, warna, fallback ASCII dan mode minimal. Grafik per host
   naik skala segera dan turun bertahap atau memakai skala tetap. Tampilkan
   celah timeout, bukan RTT nol. Gunakan timestamp aktual untuk sumbu waktu.
   Batasi refresh hingga 5 FPS dan hindari busy loop. P membekukan tampilan
   saja, R mereset statistik. Q/q dan Ctrl+C menghentikan task, membersihkan
   child, menutup log dan memulihkan terminal sebelum ringkasan sesi.
8. `csvlog.py` opsional memakai UTF-8, timestamp ISO 8601 berzona, header
   tunggal, append kompatibel dan flush berkala. Error log tidak menghentikan
   monitoring.

## Distribusi

Buat zipapp dari src dengan entry point netping.__main__:main dan interpreter
Python 3.11 yang sesuai. Uji di dalam proyek sebelum instalasi. Installer
memeriksa konflik, uninstaller hanya menghapus artefak yang dikenali.
Salin executable mandiri ke ~/.local/bin/netping setelah izin. Hindari symlink
ke HDD NTFS agar aplikasi tetap dapat berjalan saat volume dilepas.

## Ultra-wide Compact untuk dashboard permanen

Pada konfigurasi dua monitor, XFCE Terminal **117×8** merupakan target
desain utama. Mode ini tersedia mulai 100 kolom dan 8 baris. Pada tinggi
8 baris dengan lebar yang memenuhi batas, pilih mode ini secara otomatis.
Pada ukuran lain pilih layout yang muat berdasarkan lebar dan tinggi.

Konsep grafik Tahap 7 dengan data ilustratif dan RTT dalam milidetik. Tiga target
bawaan terlihat bersamaan tanpa scrolling. Setiap target memakai satu baris.

```text
NetPing   Status       Kini     Avg     Max  Jitter    Loss   Riwayat RTT (ms)
Gateway   ONLINE        3.2     3.3     4.0     0.5    0.0%   ▃▂▃▄▃▂▃▂▃▄▃▂▃▂▃▄▃▂▃▂▃▄▃▂▃▂▃▄▃▂▃▂▃▄▃▂
1.1.1.1   ONLINE       47.1    46.2    54.2     9.6    0.0%   ▃▄▅▃▅▆▅▄▃▄▅▃▅▆▅▄▃▄▅▃▅▆▅▄▃▄▅▃▅▆▅▄▃▄▅▃
8.8.8.8   TIMEOUT        --    83.2   129.8    28.3    1.7%   ▃▂▃▆▃▄▅▃▃▂▃▆▃▄▅▃▃▂▃▆▃▄▅▃▃▂▃▆▃▄▅▃▃▂▃×
P Jeda   V Mode   R Reset   Q Keluar
```

- Gunakan satu header, tiga baris data dan satu baris pintasan. Hindari
  bingkai, pemisah kosong dan pengisian baris yang tidak diperlukan.
  Loss menunjukkan packet loss sesi. Statistik lengkap tetap tersedia
  melalui tampilan lain atau ringkasan sesi.
- Ukur dalam sel terminal. Batasi nama dan format angka tanpa menghilangkan
  kolom wajib. Alokasikan sisa lebar untuk sparkline horizontal per target.
  Sisakan kolom terakhir agar teks tidak membungkus. Sesuaikan jumlah
  titik yang terlihat tanpa mengubah history atau interval pengambilan data.
- Hitung ulang layout segera saat KEY_RESIZE. V menggilir hanya mode yang
  muat. Jika pilihan tidak lagi muat, kembali ke pemilihan otomatis.
  Pertahankan task, statistik, riwayat, status jeda dan logging sepanjang
  perubahan tampilan.
- Pertahankan latar asli terminal dengan warna default curses. Jika tidak
  didukung, gunakan atribut monokrom. Perbarui hanya area yang berubah dan
  gabungkan noutrefresh dengan satu doupdate per frame untuk menghindari
  kedipan. Hindari penghapusan seluruh layar pada setiap sampel.
- Uji layout khusus 117×8, 100×8 dan 120×8, termasuk transisi melewati
  batas minimum. Untuk penggunaan berjam-jam hingga berhari-hari, batasi
  buffer, gunakan kembali task monitoring dan ukur CPU serta RAM jangka panjang.

## Tahap 3 — kontrak satu probe

`await ping_once(target, config)` memvalidasi target melalui Config dan
menjalankan iputils dengan argv terpisah, tanpa shell. Gunakan -n, -c 1,
-W sesuai timeout, -4 atau -6 jika diminta, lalu -- sebelum target.
LC_ALL=C hanya berlaku pada child. Argumen tidak sah menghasilkan ValueError.
CLI memanggil monitor melalui UI. Backend satu probe tidak mengatur jadwal atau status koneksi.

`communicate()` menguras kedua pipe bersamaan. Setelah spawn, watchdog
memberi waktu timeout ditambah satu detik untuk resolusi dan overhead.
Saat terlambat atau dibatalkan, hentikan child yang masih aktif, tuntaskan
pembacaan dan tunggu exit. Pembatalan saat komunikasi diteruskan sebagai
`ProbeCancelled` turunan CancelledError dengan atribut result. Pembatalan
sebelum proses tersedia mengikuti semantik asyncio.

`parse_ping` membaca locale C, ringkasan paket, balasan dan kode keluar.
PingResult beku memuat target, IP jika diketahui, waktu penyelesaian UTC dan
monotonik, status, kode keluar, diagnostik serta bukti pengiriman. Untuk
time<1 ms simpan batas eksklusif pada rtt_upper_bound_ms. RTT tepat tetap
kosong. Jangan mengganti data hilang dengan nol.

| Status | Bukti dan keputusan packet loss |
|---|---|
| SUCCESS | Balasan dengan RTT atau batas RTT, exit 0 dan ringkasan konsisten jika ada. Masuk penyebut, tidak hilang |
| TIMEOUT | Exit 1 dengan indikasi timeout atau watchdog. Hanya hitung hilang jika ringkasan memastikan satu terkirim dan nol diterima |
| UNREACHABLE | Pesan ICMP dari hop dengan icmp_seq membuktikan probe. Hitung hilang jika konsisten. Kegagalan rute lokal sebelum kirim dikecualikan |
| DNS_ERROR | Resolusi gagal, kecualikan |
| PERMISSION_ERROR | Izin ditolak atau EPERM, kecualikan |
| SANDBOX_ERROR | Hanya dengan konfirmasi eksternal eksplisit untuk probe tersebut melalui sandbox_confirmed pada parser, kecualikan |
| LOCAL_ERROR | Spawn gagal, ping hilang, kegagalan I/O, keluaran kosong, asing atau bertentangan, kecualikan |
| CANCELLED | Pembatalan, kecualikan sekalipun pengiriman terbukti |

sent bernilai false bila bukti tidak cukup. Gunakan properti loss_eligible
untuk memilih penyebut. Tahap 4 memisahkan RTT tepat dari batas RTT.

## Tahap 4 — statistik per target

Status **APPROVED** oleh Project Owner.

Buat satu `TargetStats(target, config)` per target. Panggil `update(result)`
untuk setiap PingResult, termasuk saat tampilan dijeda. `snapshot(now)`
menghasilkan StatsSnapshot beku. Berikan waktu monotonik dalam detik
dari jam yang sama dengan probe. `history` mengembalikan tuple PingResult
beku dari yang tertua. `reset()` memulai sesi baru.

| Kebutuhan dan aturan | Kontrak |
|---|---|
| FR-401–404, BR-401–402, 424, 426 | RTT kini mengikuti probe terbaru. Gagal berarti None. SUCCESS dengan time<1 menyimpan batas eksklusif di current_upper_bound_ms. Min, rata-rata (jumlah dibagi banyaknya RTT eksak) dan maks memakai RTT eksak valid saja. Tanpa data nilainya None. |
| FR-405, BR-403, 427 | Jitter dalam ms adalah jumlah selisih absolut dibagi banyaknya pasangan RTT eksak bersebelahan. Kegagalan, error lokal dan batas RTT memutus pasangan. Akumulasi lama tetap ada. Tanpa pasangan hasilnya None. Contoh 10, 20, gagal, 100, 104 menghasilkan (10 + 4) / 2 = 7 ms. |
| FR-406–407, 415, BR-404–406, 422, 425 | Hanya loss_eligible menambah penyebut. SUCCESS termasuk batas RTT dihitung diterima, sisanya hilang. Loss = hilang / eligible × 100% untuk sesi dan 60 probe eligible terakhir secara terpisah. Tanpa penyebut hasilnya None. Tidak ada pembulatan tampilan. |
| FR-408–409, BR-407–409, 417–423 | Awalnya UNKNOWN. SUCCESS eligible menuju UP dan menolkan consecutive_failures. Kegagalan eligible pertama dari UNKNOWN atau UP menuju DOWN dan menambah outage_count sekali. Kegagalan berikutnya tetap DOWN. offline aktif saat consecutive_failures mencapai offline_after. Hasil noneligible hanya memperbarui informasi probe, histori dan kesinambungan RTT. last_status terpisah dari state. |
| FR-410–412, 416, BR-410, 430, 432 | Durasi adalah selisih monotonic_timestamp pemulihan dan kegagalan pertama. Untuk outage aktif gunakan now. Tanpa outage aktif durasi kini nol. Total menjumlahkan episode selesai dan aktif, terlama mengambil maksimum keduanya. Snapshot tidak mengubah sesi. Durasi mengestimasi gangguan berdasarkan observasi. Target berbeda, waktu tidak berhingga atau waktu sebelum observasi terakhir ditolak dengan ValueError sebelum perubahan. Waktu sama diterima. |
| FR-413–414, BR-411–416, 428–429, 431 | Dua deque membatasi histori ke Config.history dan jendela loss ke 60. Sampel tertua keluar saat penuh. Akumulator sesi tetap utuh. Update dan snapshot O(1), salinan histori O(n) sesuai jumlah sampel tersimpan. Reset membersihkan semua penghitung, akumulator, probe, jendela dan outage, kembali UNKNOWN dengan target dan konfigurasi tetap. Modul hanya memakai standard library tanpa jaringan, subprocess atau UI. |

Contoh tujuh observasi pada detik 0–6 dengan kegagalan eligible pada
detik 2–5 memberi loss 4/7 × 100%, satu outage selama 4 detik dan status
akhir UP. Dashboard 117×8 dapat mengambil loss sesi, status dan RTT dari
snapshot serta sparkline dari histori. Tampilkan `-` untuk nilai kosong.

## Tahap 5 — deteksi rute dan monitoring

Status **APPROVED** oleh Project Owner.

- FR-501, FR-512. `await detect_gateway(family)` membaca `ip -4/-6 route
  show default` tanpa shell. Pilih rute via gateway aktif dengan metrik
  terkecil, utamakan IPv4 dalam mode otomatis lalu IPv6. Alamat link-local
  IPv6 menyertakan zona interface. Jika perintah IPv4 gagal, coba
  `/proc/net/route`. Batas komunikasi per perintah dua detik. Rute tanpa
  next hop tidak menyediakan alamat gateway untuk dipantau.
- FR-502–507. `async with Monitor(config) as monitor` memakai event loop
  pemanggil. Target manual mengikuti Config. Satu worker per string target
  unik menunggu ping_once selesai sebelum probe berikutnya. Maksimal 16
  probe bersamaan, di luar pemeriksaan rute. Waktu monotonik mengukur
  selang antarawal probe. Jika durasi mencapai interval, tunggu satu
  interval penuh setelah selesai untuk menghindari rentetan probe.
- FR-508–509. Saat keluar, batalkan worker dan tunggu cleanup backend.
  Kegagalan lokal probe dicatat per target melalui TargetStats. Pembatalan
  task diteruskan tanpa menambah loss. Pemeriksa rute berjalan terpisah
  setiap lima detik setelah pemeriksaan sebelumnya. Tanpa gateway dinamis,
  waiting aktif dan target tetap berjalan. Saat alamat atau interface
  berubah, tunggu penghentian worker gateway lama lalu mulai sesi baru.
  Bila gateway juga target tetap, gunakan satu worker dan ganti sesi
  alamat tersebut saat peran atau rutenya berubah. Target lain tetap utuh.
- FR-510–511. Panggil `monitor.snapshot()` pada loop yang sama untuk
  MonitorSnapshot beku dengan gateway, waiting dan tuple targets berisi
  StatsSnapshot. Gateway yang tersedia berada di depan. Gunakan
  `monitor.history(target)` untuk salinan histori terbatas target aktif.
  `monitor.reset()` mengganti sesi tanpa mengubah jadwal atau konfigurasi.
  Hasil probe yang dimulai sebelum reset diabaikan. UI Tahap 6 memakai API ini.

## Tahap 6 — dashboard curses

Status **APPROVED** oleh Project Owner.

- FR-601–602. Setelah parsing argumen, stdin dan stdout harus berupa
  terminal untuk memulai monitoring. Jalur noninteraktif mempertahankan
  validasi lama. `curses.wrapper` membungkus satu `asyncio.run` dan
  `async with Monitor(config)`. Tidak ada event loop atau probe tambahan.
- FR-603–605. `ui/layout.py` menyusun baris ASCII dari snapshot immutable.
  Pada 100×8, 117×8 dan 120×8 gunakan header, garis, nama kolom, tiga
  target, garis dan pintasan. Sisakan kolom terakhir. Nama target adaptif
  hingga 32 sel. Spesifikasi kolom terpisah dari penulisan curses agar
  dapat diperluas pada Tahap 7. Status probe lokal didahulukan agar
  kesalahan lokal terlihat meskipun penghitung OFFLINE tetap tersimpan.
  Tanpa rute tampilkan WAITING, sebelum probe pertama UNKNOWN.
- FR-606–610. `ui/screen.py` membaca tombol tanpa blocking setiap 200 ms,
  terpisah dari interval probe. P menahan snapshot dan uptime di layar.
  V memilih ringkasan atau detail jika ukuran cukup. R memanggil reset
  lalu mengambil snapshot baru walau dijeda. Periksa ukuran setiap siklus
  dan saat KEY_RESIZE. Bila terlalu kecil, tampilkan pesan minimum dan
  tetap layani P, R dan Q. Halaman tambahan berlaku untuk banyak target.
- FR-611–612. Q atau SIGINT mengambil snapshot terkini termasuk outage
  aktif, keluar dari konteks monitor, lalu mengembalikan terminal sebelum
  mencetak ringkasan. Wrapper juga memulihkan terminal jika terjadi exception.
  Gunakan warna hijau untuk ONLINE, merah untuk OFFLINE, kuning untuk
  kegagalan, sian untuk status awal. Latar memakai -1 dengan fallback
  monokrom. Hanya baris berubah yang digambar ulang, satu doupdate per
  frame berubah. Penghapusan layar penuh hanya saat inisialisasi atau resize.
