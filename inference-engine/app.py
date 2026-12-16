import json
import os
import platform
import socket
from datetime import datetime, timezone
from threading import Lock

import cv2
import numpy as np
from flask import Flask, jsonify, request

from engine import HybridImageEngine

app = Flask(__name__)

MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "10"))
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

NODE_ROLE = os.environ.get("NODE_ROLE", "primary-jetson").strip()
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
STATS_FILE = os.path.join(DATA_DIR, "stats.json")
MODEL_PATH = os.environ.get(
    "MODEL_PATH",
    os.path.join(os.path.dirname(__file__), "models", "mobilenetv2-12.onnx"),
)
LABELS_PATH = os.environ.get(
    "LABELS_PATH",
    os.path.join(os.path.dirname(__file__), "models", "imagenet_classes.txt"),
)

_stats_lock = Lock()
_engine = None


def get_engine() -> HybridImageEngine:
    global _engine
    if _engine is None:
        _engine = HybridImageEngine(MODEL_PATH, LABELS_PATH)
    return _engine


def read_soc_temp_c():
    for path in (
        "/sys/devices/virtual/thermal/thermal_zone0/temp",
        "/sys/class/thermal/thermal_zone0/temp",
    ):
        if os.path.isfile(path):
            try:
                raw = float(open(path, "r", encoding="utf-8").read().strip())
                return round(raw / 1000.0 if raw > 200 else raw, 1)
            except Exception:
                pass
    return None


def get_system_info():
    return {
        "node_role": NODE_ROLE,
        "hostname": socket.gethostname(),
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "soc_temp_c": read_soc_temp_c(),
    }


def load_stats():
    if not os.path.isfile(STATS_FILE):
        return {"total_requests": 0, "history": []}
    try:
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"total_requests": 0, "history": []}


def append_stat(entry: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    with _stats_lock:
        data = load_stats()
        data["total_requests"] = int(data.get("total_requests", 0)) + 1
        history = data.get("history", [])
        history.insert(0, entry)
        data["history"] = history[:100]
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return data


@app.get("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "sesi-4-hybrid-inference-engine",
        "model_ready": os.path.isfile(MODEL_PATH),
        **get_system_info(),
    }), 200


@app.post("/api/predict")
def predict():
    if "image" not in request.files:
        return jsonify({"error": "Field file 'image' wajib dikirim (multipart/form-data)."}), 400

    file_storage = request.files["image"]
    raw_bytes = file_storage.read()
    if not raw_bytes:
        return jsonify({"error": "File gambar kosong."}), 400

    arr = np.frombuffer(raw_bytes, np.uint8)
    image_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image_bgr is None:
        return jsonify({"error": "Format gambar tidak valid."}), 400

    try:
        eng = get_engine()
        predictions, inference_ms = eng.predict(image_bgr, top_k=3)
    except Exception as exc:
        return jsonify({"error": f"Gagal menjalankan inferensi: {exc}"}), 500

    sys_info = get_system_info()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "filename": file_storage.filename or "upload.jpg",
        "file_size_kb": round(len(raw_bytes) / 1024.0, 1),
        "top1_label": predictions[0]["label"],
        "top1_confidence_pct": predictions[0]["confidence_pct"],
        "inference_ms": inference_ms,
        "node_role": sys_info["node_role"],
        "architecture": sys_info["architecture"],
        "kernel": sys_info["kernel"],
        "soc_temp_c": sys_info["soc_temp_c"],
    }
    stats = append_stat(entry)

    return jsonify({
        "status": "ok",
        "inference_ms": inference_ms,
        "predictions": predictions,
        "server": sys_info,
        "total_requests": stats["total_requests"],
    }), 200


@app.get("/api/stats")
def get_stats():
    with _stats_lock:
        data = load_stats()
    return jsonify({
        "status": "ok",
        "server": get_system_info(),
        **data,
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
