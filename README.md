# Ujian Akhir Semester (UAS) — Sesi 4: Implementasi Edge AI Hybrid Cloud–Edge dengan Failover

**Waktu Pengerjaan:** 1 Hari (Perorangan)  
**Target Pengumpulan:** Link Repository GitHub + Laporan Teknis (PDF)

---

## 1. Latar Belakang & Tugas

Kamu diminta membangun layanan **Pengenalan Gambar berbasis Edge AI** berstandar produksi yang tetap sanggup melayani pengguna secara penuh (*zero-downtime*) meskipun koneksi internet laboratorium terputus atau unit Jetson sedang mati:

- **NVIDIA Jetson AGX Xavier (`aarch64`)** di laboratorium berperan sebagai **Primary Edge AI Engine** yang memproses seluruh inferensi gambar pada kondisi normal melalui VPN privat serta mencatat statistik secara persisten.
- **Microsoft Azure VPS (`x86_64`)** berperan sebagai **Dashboard Publik berprotokol HTTPS** sekaligus menjalankan **Backup Inference Engine** lokal dan pembatas trafik (*rate limiting*). Selama Jetson aktif, seluruh proses AI dilayani Jetson; namun begitu Jetson mati atau terputus, gerbang di Azure wajib **otomatis mengalihkan (*failover*) inferensi ke *backup engine* di Azure** tanpa memunculkan error ke pengguna!

Repository *starter* ini hanya berisi kode aplikasi mentah dan model AI-nya—tanpa `Dockerfile`, `docker-compose.yml`, konfigurasi Nginx, maupun `.env`. Baca dulu kode aplikasinya untuk mengetahui port, *endpoint*, dan variabel lingkungan yang dibutuhkan, lalu bangun seluruh infrastrukturnya dari nol.

### Struktur Folder Starter

```text
├── inference-engine/
│   ├── app.py
│   ├── engine.py
│   ├── requirements.txt
│   └── models/
│       ├── download_model.py
│       ├── mobilenetv2-12.onnx
│       └── imagenet_classes.txt
└── dashboard/
    ├── app.py
    ├── requirements.txt
    └── templates/
        └── index.html
```

---

## 2. Target Infrastruktur yang Wajib Dicapai

1. **Inisialisasi Bersih Jetson dari Nol (Tanpa Flashing) & Manajemen Memori Cloud:**
   - Tanpa melakukan *flashing* ulang OS, akses unit Jetson secara *headless* melalui akun lab dasar, lalu lakukan **pembersihan awal (*clean-slate reset*)** dari sisa sesi sebelumnya: hentikan & hapus seluruh *container*/volume Docker lama, reset aturan UFW ke kondisi awal, dan pastikan VPN Tailscale sebelumnya sudah *logout*. Setelah bersih, buat akun pengguna baru **`uas-NIM`** (masukkan ke grup `sudo` dan `docker`), lalu kerjakan seluruh konfigurasi berikutnya menggunakan akun **`uas-NIM`** tersebut.
   - Karena Azure (1 GiB RAM) juga menjalankan *Backup AI Engine*, kamu **wajib** membuat dan mengaktifkan **Linux Swap minimal 2 GB secara permanen** (`/etc/fstab`) agar VM tidak mengalami *Out of Memory* saat mengambil alih beban inferensi.

2. **Keamanan Berlapis (*Zero-Trust*, HTTPS, & Rate Limit):**
   - Matikan login SSH memakai *password* serta matikan login `root` di kedua server (hanya autentikasi *SSH Key* yang boleh diterima; pada Jetson gunakan file konfigurasi *drop-in* seperti `/etc/ssh/sshd_config.d/99-uas.conf` agar mudah dipulihkan di akhir sesi).
   - Amankan domain publik Azure (`uas-nim.<region>.cloudapp.azure.com`) menggunakan **HTTPS (`443/tcp`)** dengan sertifikat SSL *self-signed*, serta alihkan seluruh akses `http://` (port `80`) secara otomatis (`301 Redirect`) ke `https://`.
   - *Firewall* di Azure (NSG & OS) hanya boleh membuka port SSH, HTTP, dan HTTPS.
   - *Firewall* di **Jetson** wajib menerapkan aturan ketat per-IP: trafik HTTP ke Jetson **hanya boleh diizinkan masuk dari alamat IP VPN milik VM Azure saja** (akses HTTP dari perangkat lain di VPN yang sama harus ditolak!). Port aplikasi *backend* di kedua server wajib tertutup rapat dari luar.
   - Pasang **Rate Limiting** pada Nginx di Azure (maksimal 2 permintaan/detik per IP, kelebihan ditolak dengan **`429`**) agar *Backup Engine* di Cloud tidak tumbang saat diserang *spam*.

3. **Standar Produksi Container, Failover, & Persistensi:**
   - Semua *container* dibangun dari satu repository GitHub hasil *fork* milikmu. Di dalam `Dockerfile`, aplikasi Python wajib dijalankan menggunakan *production server* dan berjalan sebagai **user non-root** di dalam *container*.
   - Konfigurasikan *upstream* Nginx di Azure agar memprioritaskan Jetson sebagai *primary* dengan *timeout* deteksi kegagalan yang cepat, dan otomatis beralih ke *backup container* di Azure jika Jetson gagal dihubungi.
   - Pasang konfigurasi *healthcheck*, penyimpanan statistik persisten, *header* publik **`X-UAS-Student: Nama Lengkap - NIM`**, batas unggahan foto minimal **5 MB**, serta pastikan layanan pulih otomatis saat *crash* maupun *reboot*. File `.env`, sertifikat SSL, dan data lokal dilarang masuk ke GitHub.

4. **Penghematan Sumber Daya & Pemulihan Unit Lab di Akhir Sesi:**
   - Setelah seluruh pengujian dan pengambilan bukti selesai: hentikan VM Azure hingga berstatus *deallocated*; sedangkan pada Jetson, hentikan *container* Docker milikmu, hapus file *drop-in* *hardening* SSH (`/etc/ssh/sshd_config.d/99-uas.conf`) lalu *reload* layanan `ssh`, reset UFW agar akses SSH LAN akun lab dasar kembali terbuka untuk sesi berikutnya, serta *logout* VPN Tailscale.

---

## 3. Pengujian & Bukti yang Harus Disajikan di Laporan

Sajikan bukti (*screenshot* beserta analisis teknisnya) untuk seluruh skenario berikut:

1. **Setup Bersih Jetson (`uas-NIM`), Swap Cloud, & SSH Hardening:** Bukti pembersihan awal Jetson (Docker, UFW, dan Tailscale bersih) serta pembuatan/penggunaan akun `uas-NIM` (`id uas-NIM` & `whoami`), bukti Swap 2 GB aktif permanen di Azure (`free -h` & `/etc/fstab`), bukti *container* berjalan sebagai *user non-root*, serta bukti login SSH memakai *password* ditolak di kedua server.
2. **HTTPS Redirect & Kondisi Normal (Primary di Jetson — Upload > 2 MB):** Bukti `http://` dialihkan ke `https://` beserta `X-UAS-Student`, lalu unggah foto **> 2 MB** dari HP (kuota seluler, tanpa VPN) saat Jetson aktif—buktikan inferensi dilayani oleh **Jetson (`aarch64`, kernel `tegra`)**.
3. **Simulasi *Failover* & *Recovery* Otomatis:**
   - Matikan layanan AI atau putus koneksi VPN pada Jetson, lalu unggah foto yang sama lagi dari HP—buktikan web **tetap merespons `200 OK` tanpa error `502`**, dan pemrosesan otomatis diambil alih oleh **Backup di Azure (`x86_64`, kernel `azure`)**!
   - Nyalakan kembali Jetson, lalu buktikan inferensi otomatis kembali ke Jetson (`aarch64`).
4. **Uji Zero-Trust Firewall & Rate Limit (`429`):** Buktikan akses HTTP ke IP VPN Jetson dari **Azure berhasil**, tetapi dari **laptop kamu ditolak *firewall* Jetson**; buktikan pula pengiriman 15 *request* cepat memicu blokir **`429`** serta port *backend* tertutup di kedua server.
5. **Uji Ketahanan (*Reboot*) & Benchmark 3 Kondisi:** Buktikan layanan Jetson kembali `healthy` otomatis setelah *reboot* tanpa kehilangan data statistik, serta bandingkan waktu inferensi (`ms`) untuk foto yang sama pada **VM Azure (`x86_64`)**, **Jetson mode bawaan**, dan **Jetson mode performa penuh** (lengkap dengan `lscpu` & `sudo tegrastats`).
6. **Penutupan & Reset Lab:** Bukti Azure VM berstatus *deallocated*, serta pada Jetson bukti VPN sudah di-*logout* dan akses SSH dasar / UFW telah direset untuk sesi berikutnya.

---

## 4. Pertanyaan Analisis (Wajib Dijawab di Akhir Laporan)

1. Parameter *timeout* dan *retry* apa saja pada konfigurasi *upstream / proxy* Nginx yang menentukan seberapa cepat pengguna dialihkan dari Jetson yang mati ke *Backup Engine* di Azure tanpa harus menunggu puluhan detik?
2. Mengapa tanpa mengaktifkan Swap 2 GB pada VM Azure 1 GiB RAM, mekanisme *failover* ke *Backup AI Engine* sangat berisiko gagal total akibat *OOM Killer* di kernel Linux?
3. Dari perbandingan waktu inferensi (`ms`) di ketiga kondisi (Azure 1 GiB `x86_64` vs Jetson mode bawaan vs Jetson mode performa penuh), kesimpulan arsitektur apa yang dapat kamu tarik mengenai pembagian peran antara Cloud dan Edge?

---

## 5. Bobot Penilaian & Pengumpulan

- **Hardening Infrastruktur (Setup Bersih `uas-NIM`, Swap, Non-Root Docker, SSH, HTTPS Redirect, Zero-Trust Firewall):** 35%
- **Integrasi Hybrid AI, Uji *Failover* → *Recovery* Otomatis, Upload > 2 MB, & Rate Limit (`429`):** 30%
- **Uji Ketahanan (*Reboot*, Persistensi, Healthcheck) & Benchmark 3 Kondisi Inferensi:** 20%
- **Kedalaman Analisis Laporan, Jawaban 3 Pertanyaan, & Penutupan Wajib (*Deallocate* & *Logout*):** 15%

Kumpulkan laporan dalam format **PDF** (cantumkan link repo GitHub di halaman awal) ke Google Drive menggunakan akun students UNNES pada folder **`UAS_Sesi4_NIM_Nama Lengkap`** maksimal **1 hari** setelah sesi dimulai.
