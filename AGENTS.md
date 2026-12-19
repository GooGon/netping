# Aturan kerja NetPing

- Baca README.md, docs/architecture.md dan docs/roadmap.md sebelum bekerja.
  Ikuti tahap yang disetujui pengguna. Berhenti untuk review setelah Tahap 3.
- Gunakan Python 3.11, standard library, curses, asyncio, Linux iputils ping
  dan zipapp. Jangan pasang dependensi tanpa izin. Jangan gunakan sudo.
- Semua penulisan termasuk fixture, cache, log, build dan pengujian harus
  di dalam proyek kecuali pengguna menyetujui lokasi lain. Jangan timpa
  atau hapus pekerjaan yang ada secara destruktif. Jangan instal executable
  ke ~/.local/bin sebelum persetujuan khusus.
- Jangan mengubah jaringan, DNS, routing, firewall, izin atau capability ICMP,
  driver NVIDIA/Intel, Xorg, DKMS, paket driver, konfigurasi OS, mount atau
  filesystem NTFS, .bashrc maupun .profile. Jangan membuat service systemd.
- Gunakan LF dan path portabel. Hindari symlink dan ketergantungan pada bit
  executable di workspace. Jalankan Python dengan -B.
- Jangan hardcode gateway, alamat lokal atau interface. Gunakan subprocess
  tanpa shell. Simulasikan gangguan dengan mock dan fixture. Pembatasan
  sandbox bukan bukti gangguan jaringan.
- Jalankan dari akar proyek dan laporkan hasil aktual serta batas verifikasi.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## Dashboard permanen di XFCE Terminal

- Jadikan 117×8 target utama Ultra-wide Compact (minimum 100×8).
  Tampilkan ketiga target bawaan tanpa scroll, masing-masing satu baris
  berisi status, RTT kini, rata-rata, maksimum, jitter, packet loss dan
  sparkline horizontal. Ringkas header dan pintasan. Hindari baris tambahan,
  wrapping dan kedipan. Pertahankan latar asli terminal.
- Pilih mode otomatis berdasarkan ukuran dan tangani resize seketika.
  V hanya menggilir mode yang muat. Jangan hentikan monitoring saat berganti mode.
- Pada Tahap 6–7 tambahkan uji layout 117×8, 100×8 dan 120×8.
  Optimalkan CPU dan RAM untuk operasi berjam-jam hingga berhari-hari.
  Verifikasi stabilitas pada Tahap 9 sesuai docs/roadmap.md.

## Tata kelola pengembangan

- Project Owner menetapkan kebutuhan, kriteria penerimaan dan persetujuan
  setiap milestone. Kerjakan hanya ruang lingkup yang disetujui. Pertahankan
  arsitektur dan roadmap. Tunggu persetujuan eksplisit sebelum tahap berikutnya.
- Gunakan bahasa Indonesia yang mudah dipahami Project Owner untuk komunikasi,
  laporan dan penjelasan. Gunakan bahasa Inggris untuk kode sumber, identifier
  dan pesan commit.
- Jalankan unit test dan regression test sebelum meminta review. Dokumentasikan
  keputusan teknis, perubahan, kendala dan keterbatasan. Laporkan hanya hasil
  pengujian yang benar-benar dijalankan.
- Aturan keselamatan sistem di awal dokumen tetap berlaku. Semua perubahan
  harus berada di dalam workspace, termasuk saat menguji dan menyiapkan Git.

## Git lokal

- Gunakan branch utama `main` pada tahap pengembangan ini dan Conventional
  Commits. Periksa `git status` sebelum dan sesudah pekerjaan.
- Sebelum staging, tinjau keamanan setiap file, termasuk file baru. Jangan
  masukkan kredensial atau informasi pribadi. Jika ada indikasi, hentikan
  persiapan commit dan laporkan lokasi serta kategori tanpa menampilkan nilai.
- Tunggu persetujuan staging. Gunakan daftar path eksplisit. Jangan gunakan
  `git add .` tanpa pemeriksaan dan persetujuan khusus.
- Periksa daftar file dan isi `git diff --cached` serta jalankan
  `git diff --cached --check` sebelum commit. Commit hanya dengan persetujuan
  eksplisit Project Owner untuk perubahan yang ditinjau.
- Jangan ubah riwayat commit atau remote tanpa persetujuan. Jangan gunakan
  force push, `git reset --hard` atau `git clean`. Jangan ubah konfigurasi Git global.

## GitHub

- Pertahankan visibilitas Private. Jangan mengubah visibilitas repository.
  Push memerlukan persetujuan eksplisit Project Owner yang terpisah dari commit.
- Jangan membuat release, tag, publikasi package, GitHub Actions atau workflow
  CI/CD tanpa persetujuan.
- Jangan mengakses private key SSH atau menyimpan token maupun kredensial
  dalam kode sumber. Jangan mencoba menghindari pembatasan sandbox.
- Jika sandbox membatasi jaringan atau autentikasi, laporkan keterbatasan dan
  berikan perintah alternatif untuk terminal langsung sesuai izin yang berlaku.
  Lihat [panduan Project Owner](docs/git-workflow.md).
