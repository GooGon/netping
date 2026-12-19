# Panduan Git dan GitHub untuk Project Owner NetPing

**Menyetujui fitur, memilih file, menyimpan versi lokal dan mengirim versi
ke GitHub adalah empat keputusan berbeda.** Misalnya, hasil uji backend
dapat diterima meskipun versi itu belum dikirim ke GitHub.

## Di mana perubahan tersimpan?

Git mencatat riwayat proyek di komputer. GitHub menyediakan tempat untuk
menyimpan salinan riwayat secara daring dan meninjaunya bersama orang yang
memiliki akses. Repository lokal bisa memiliki versi yang belum ada di
repository remote. Jika komputer rusak sebelum ada salinan lain, commit
lokal saja belum menjamin pemulihan.

| Istilah | Arti dalam review |
|---|---|
| Working tree | File yang sedang dikerjakan di folder proyek. Perubahan di sini belum tentu masuk versi berikutnya. |
| Staging area atau index | Daftar file dan isi yang dipilih untuk commit berikutnya. Jika sebuah file diedit lagi, versi yang dipilih bisa berbeda dari versi di folder. |
| Commit | Rekaman versi lokal berdasarkan isi staging, disertai pesan dan identitas penulis. |
| Commit hash | Nomor identifikasi versi, misalnya `f78769e`. Gunakan untuk mencocokkan versi yang disetujui dengan hasil akhir. |
| Branch | Jalur pengembangan. NetPing saat ini menggunakan `main` sebagai jalur utama. |
| Remote origin | Nama singkat lokal untuk tujuan sinkronisasi. Periksa tujuan sebelum mengirim. |
| Push | Mengirim commit lokal ke remote. Push pertama dapat membawa seluruh riwayat sebelumnya, termasuk file yang sudah dihapus dari versi terbaru. |
| Fetch | Mengambil informasi dan riwayat dari remote tanpa menggabungkannya ke file kerja. Data lokal tentang remote diperbarui. |
| Pull | Mengambil lalu mengintegrasikan perubahan dari remote. File kerja dan riwayat bisa berubah. Minta review sebelum melanjutkan jika ada perbedaan. |

## Alur keputusan bersama ChatGPT dan Codex

1. Project Owner menjelaskan kebutuhan dan kriteria penerimaan melalui ChatGPT.
   Sepakati ruang lingkup dan hal yang belum boleh disentuh.
2. Codex memeriksa keadaan awal, membaca [AGENTS.md](../AGENTS.md), lalu
   mengerjakan ruang lingkup yang disetujui. AGENTS.md memuat instruksi
   kerja untuk agen. Git sendiri tidak menegakkan persetujuan tersebut.
3. Codex menjalankan pengujian, memeriksa perubahan dan melaporkan hasil,
   risiko serta bagian yang belum teruji. Project Owner meninjau hasilnya.
4. Setelah pemeriksaan keamanan, setujui staging dengan menyebut file yang
   boleh dipilih. Periksa kembali isi pilihan, termasuk file baru.
5. Setujui commit lokal dengan pesan yang jelas. Cocokkan hash dan daftar
   file setelah commit. Contoh persetujuan yang terbatas adalah
   “Setujui commit lokal untuk daftar yang telah ditinjau. Jangan push.”
6. Untuk push, verifikasi repository tujuan, label **Private**, branch,
   identitas penulis yang akan ikut terkirim dan seluruh commit yang belum
   ada di remote. Berikan izin push tersendiri dengan menyebut tujuan,
   branch dan hash terakhir. Jika ada perubahan baru, tinjau ulang.
7. Publikasi, release, tag, otomatisasi GitHub dan tahap pengembangan
   berikutnya memerlukan persetujuan masing-masing.

### Cara membaca pesan commit

Conventional Commits memakai jenis perubahan di awal pesan berbahasa
Inggris. Contohnya `feat: add probe parser` untuk fitur, `fix: handle empty
output` untuk perbaikan, `docs: explain review steps` untuk dokumentasi,
dan `chore: update project rules` untuk pemeliharaan proyek.

## Pemeriksaan lokal yang aman

Jalankan dari folder proyek. Perintah berikut tidak mengirim data ke GitHub.
Tinjau hasil di layar sendiri. Hindari membagikan keluaran mentah yang
memuat data pribadi, isi file sensitif atau identitas penulis.

| Perintah | Pertanyaan yang dijawab |
|---|---|
| `git status --short --branch` | Branch mana yang aktif dan file apa yang berubah? |
| `git remote` | Apakah nama tujuan origin sudah ada? |
| `git log --oneline -5` | Apa saja lima commit lokal terbaru? |
| `git ls-files` | File apa yang sudah tercatat dalam index? |
| `git diff --stat` | File tercatat mana yang berubah di luar staging? |
| `git diff --cached --name-status` | Apa yang akan ditambahkan, diubah atau dihapus pada commit berikutnya? |
| `git diff --cached` | Apa isi perubahan yang sudah dipilih? Periksa setelah nama file dinilai aman. |
| `git diff --check` dan `git diff --cached --check` | Apakah ada masalah spasi atau penanda konflik pada perubahan yang diperiksa? |
| `git check-ignore -v -- sample.log` | Aturan mana yang mengabaikan nama contoh ini? |

Pada status singkat, kolom pertama menunjukkan staging dan kolom kedua
menunjukkan perubahan di folder kerja. `??` berarti file baru belum dilacak,
` M` berarti ada edit yang belum dipilih, dan `AM` berarti file baru sudah
dipilih lalu diedit lagi. Jika hanya baris branch yang tampil, Git tidak
melaporkan perubahan lokal. Hal itu belum membuktikan push sudah berhasil.

### Pemeriksaan keamanan sebelum staging

- Cocokkan setiap nama file dengan ruang lingkup. File baru bertanda `??`
  belum tercakup dalam diff biasa. Periksa dokumentasi, data uji dan riwayat
  untuk memastikan tidak ada rahasia atau rincian jaringan pribadi.
- [Aturan .gitignore](../.gitignore) membantu Git melewati file lokal baru.
  File yang sudah dilacak dan riwayat lama tetap tersimpan. Contoh
  `.env.example` hanya boleh berisi nilai rekaan. Simpan contoh log untuk
  pengujian sebagai teks sintetis berekstensi `.txt`. Pola `/*.csv` hanya
  mencakup CSV di akar proyek. Periksa CSV dalam subfolder secara manual.
  Lihat [panduan resmi Git](https://git-scm.com/docs/gitignore).
- Bila menemukan indikasi rahasia, hentikan staging, commit dan push.
  Laporkan kategori dan lokasi saja. Jangan membuka direktori kredensial,
  menyalin kunci, atau menulis ulang riwayat. Project Owner menentukan
  penanganan berikutnya.

## Jika terjadi kendala

**Commit gagal.** Periksa status dan log terlebih dahulu. Pastikan apakah
commit sudah terbentuk dan apakah pilihan file masih utuh. Jika identitas
belum tersedia, minta Project Owner memeriksa identitas Git secara pribadi.
Jika sandbox menolak penulisan, laporkan dan gunakan pemeriksaan lokal di
XFCE Terminal. Jangan staging ulang secara massal.

**Push gagal.** Periksa hash lokal dan riwayat di GitHub sebelum mengulang.
Jika remote memiliki perubahan lain, hentikan dan minta review. Setelah
izin akses jaringan, `git fetch origin` dapat digunakan untuk membandingkan
riwayat dengan `git log --oneline --left-right main...origin/main` jika
branch remote sudah ada. Jangan langsung melakukan pull atau force push.

**SSH agent belum aktif.** Agent membantu proses autentikasi SSH. Untuk
remote SSH, Project Owner dapat menjalankan `ssh-add -l` di XFCE Terminal
secara pribadi. Jika terminal tidak terhubung ke agent, buka terminal pada
sesi pengguna yang biasa dipakai untuk GitHub. Jika tetap tidak tersedia,
Project Owner dapat memulai agent sementara untuk sesi terminal itu dengan
`eval "$(ssh-agent -s)"` lalu memeriksa kembali. Agent yang aktif bisa saja
belum memiliki identitas. Dalam kondisi itu, hentikan dan minta pemilik
mengelola autentikasi secara pribadi. Codex tidak membuka kunci privat.

Jika akses jaringan disetujui, pemilik dapat menguji koneksi melalui
`ssh -T git@github.com` di terminal langsung tanpa mengirim commit. Cocokkan
sidik jari server dengan panduan resmi sebelum menerima host baru. Hentikan
jika berbeda. Jangan mengubah konfigurasi sistem untuk melewati sandbox.
Lihat [panduan autentikasi SSH](https://docs.github.com/en/authentication/troubleshooting-ssh/error-permission-denied-publickey)
dan [uji koneksi GitHub](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection).

**Hindari tindakan destruktif.** Reset paksa bisa membuang edit lokal,
pembersihan Git bisa menghapus file yang belum tercatat, dan force push
bisa menimpa riwayat tim. Ketiganya dilarang di NetPing. Bila hasil tidak
sesuai, pertahankan kondisi saat ini dan laporkan perbedaannya.

## Membaca GitHub setelah push yang disetujui

Buka repository tujuan, pastikan label **Private**, pilih branch `main`
dan buka daftar commit. Cocokkan hash terbaru, urutan pesan, dan daftar
file dengan laporan lokal. Buka perubahan commit untuk memeriksa contoh
file yang disetujui. Jika hash berbeda atau file hilang, catat perbedaannya
dan hentikan pengiriman lanjutan. Tanda pemeriksaan otomatis, jika ada,
hanya menjelaskan pengujian yang dikonfigurasi. Gunakan juga laporan
regresi lokal untuk keputusan penerimaan.
