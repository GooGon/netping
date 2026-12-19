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

1. `app.py` mengelola event loop, curses.wrapper dan shutdown. `models.py`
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
5. `stats.py` memperbarui min, rata-rata, maks dan jitter inkremental.
   Jitter adalah rata-rata selisih absolut RTT sukses berurutan, diputus
   oleh sampel gagal. Loss sesi dan rolling hanya memakai probe jaringan
   yang sah. Jendela rolling default 60 sampel terpisah dari history grafik.
   Tanpa penyebut tampilkan --. Simpan riwayat dalam deque terbatas.
6. Status STARTING → ONLINE saat sukses, TIMEOUT saat tanpa balasan,
   OFFLINE setelah ambang gagal jaringan. Tetap coba saat offline dan pulih
   otomatis pada balasan pertama. Hitung satu outage per episode OFFLINE,
   ukur dari kegagalan pertama rangkaian hingga sukses berikutnya dengan
   jam monotonik. Sertakan gangguan aktif dalam total dan durasi terlama
   saat keluar. Pisahkan status kesalahan lokal dari bukti gangguan jaringan.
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

Contoh susunan dengan data ilustratif dan RTT dalam milidetik. Tiga target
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
CLI masih terpisah. Tidak ada scheduler atau perubahan status online/offline.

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
untuk memilih penyebut. Tahap 4 perlu memisahkan RTT tepat dari batas RTT.
