# Sesi 4 — Starter Code: Hybrid Cloud–Edge AI dengan Failover Otomatis

Folder ini hanya berisi **kode aplikasi mentah** dan **script/folder model AI** (tanpa `Dockerfile`, `docker-compose.yml`, konfigurasi Nginx, maupun `.env`).

## Struktur Folder

```text
sesi-4-hybrid-ai-failover/
├── inference-engine/         # Engine AI (dijalankan di Jetson sebagai Primary & di Azure sebagai Backup)
│   ├── app.py                # Flask API Inferensi + pencatatan statistik persisten
│   ├── engine.py             # Engine ONNX Runtime MobileNetV2 (kompatibel aarch64 & x86_64)
│   ├── requirements.txt      # Dependensi Python (termasuk gunicorn)
│   └── models/
│       └── download_model.py # Unduh MobileNetV2 ONNX & label ImageNet
└── dashboard/                # Aplikasi Dashboard Web (dijalankan di Azure VPS)
    ├── app.py                # Flask Web UI
    ├── templates/
    │   └── index.html        # Antarmuka upload, indikator Primary/Backup, & statistik
    └── requirements.txt      # Dependensi Python (termasuk gunicorn)
```

## Ringkasan Teknis (Baca Kode untuk Detail Lengkap)

1. **Inference Engine (`inference-engine/app.py`)**
   - Kode yang sama digunakan untuk **Primary Edge AI di Jetson** dan **Backup AI di Azure**, dibedakan melalui variabel lingkungan `NODE_ROLE`.
   - WSGI Entrypoint: `app:app`
   - Port default: `5000` (variabel lingkungan: `PORT`)
   - Variabel lingkungan penting:
     - `NODE_ROLE` — penanda peran node, misal `primary-jetson` (di Jetson) atau `backup-azure` (di Azure)
     - `DATA_DIR` — direktori penyimpanan statistik persisten (`stats.json`), default `./data`
     - `MODEL_PATH` — path model MobileNetV2 ONNX, default `./models/mobilenetv2-12.onnx`
     - `LABELS_PATH` — path daftar label ImageNet, default `./models/imagenet_classes.txt`
     - `MAX_UPLOAD_MB` — batas ukuran upload aplikasi dalam MB, default `10`
   - Endpoint:
     - `GET /health` — *healthcheck*
     - `POST /api/predict` — menerima *multipart form-data* field `image`, mengembalikan Top-3 prediksi, `inference_ms`, serta identitas node (`node_role`, `architecture`, `kernel`)
     - `GET /api/stats` — mengembalikan statistik & riwayat inferensi persisten

2. **Dashboard (`dashboard/app.py`)**
   - WSGI Entrypoint: `app:app`
   - Port default: `8000` (variabel lingkungan: `PORT`)
   - Endpoint:
     - `GET /` — halaman utama upload & indikator failover (memanggil `/api/predict` dan `/api/stats` pada origin yang sama, sehingga Nginx di Azure dapat mengarahkan `/api/*` ke `upstream` dengan Jetson sebagai primary dan container backup Azure sebagai `backup`)
     - `GET /health` — *healthcheck*
