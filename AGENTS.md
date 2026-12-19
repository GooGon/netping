# Aturan kerja NetPing

- Baca README.md, docs/architecture.md dan docs/roadmap.md sebelum bekerja.
  Ikuti tahap yang disetujui pengguna. Berhenti untuk review setelah Tahap 2.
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
