"""SpiceAI Flask backend.

Serves the PWA shell (index.html/style.css/script.js/manifest/sw/icons) at
root so the same files work on GitHub Pages, plus JSON APIs under /api/.
Prediction is delegated to predict.py (load_model / predict_image) owned by
the ML part of the project; if it or the model is missing, /api/predict
returns a graceful 503 instead of crashing.
"""
import csv
import io
import json
import os
import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone

from flask import Flask, Response, g, jsonify, request, send_file, send_from_directory
from werkzeug.utils import secure_filename

from spice_data import SPICES, SPICE_BY_LABEL

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE, "uploads")
DB_DIR = os.path.join(BASE, "database")
DB_PATH = os.path.join(DB_DIR, "spiceai.db")
REPORTS_DIR = os.path.join(BASE, "reports")
ALLOWED_EXT = {"jpg", "jpeg", "png"}
MAX_BYTES = 8 * 1024 * 1024
UNCERTAIN_MSG = "Unable to identify this spice confidently. Please upload a clearer image."
MODEL_MISSING_MSG = ("Model train cheyyali — python scripts/collect_dataset.py, "
                     "python train.py run cheyyi, leda zip use cheyyi")
MODEL_PATH = os.path.join(BASE, "models", "model.pkl")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_BYTES * 4  # batch headroom; per-file checked below

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(DB_DIR, exist_ok=True)


# ---------------------------------------------------------------- database
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS detections(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_path TEXT, predicted TEXT, confidence REAL,
            top3_json TEXT, processing_ms REAL, created_at TEXT);
        CREATE TABLE IF NOT EXISTS spices(
            id TEXT PRIMARY KEY, label TEXT, name TEXT, scientific_name TEXT,
            common_names_json TEXT, category TEXT, origin TEXT, description TEXT,
            culinary_uses TEXT, storage TEXT, varieties TEXT, appearance TEXT,
            nutrition TEXT, emoji TEXT, color TEXT);
        CREATE TABLE IF NOT EXISTS feedback(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            detection_id INTEGER, correct INTEGER, suggested TEXT,
            verified INTEGER DEFAULT 0, created_at TEXT);
        CREATE TABLE IF NOT EXISTS model_versions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version TEXT, model_type TEXT, accuracy REAL, trained_at TEXT);
    """)
    for s in SPICES:
        conn.execute(
            "INSERT OR REPLACE INTO spices VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (s["id"], s["label"], s["name"], s["scientific_name"],
             json.dumps(s["common_names"]), s["category"], s["origin"],
             s["description"], s["culinary_uses"], s["storage"], s["varieties"],
             s["appearance"], s["nutrition"], s["emoji"], s["color"]))
    conn.commit()
    conn.close()


init_db()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def spice_row_to_dict(row):
    d = dict(row)
    d["common_names"] = json.loads(d.pop("common_names_json") or "{}")
    d["image_url"] = None
    return d


def get_spice(label):
    row = db().execute("SELECT * FROM spices WHERE id=? OR label=?",
                       (label, label)).fetchone()
    if row:
        return spice_row_to_dict(row)
    # Unknown label from the model: return a minimal honest stub.
    return {"id": label, "label": label,
            "name": label.replace("_", " ").title(),
            "scientific_name": None,
            "common_names": {"english": [label], "hindi": None, "telugu": None},
            "category": "both", "origin": None,
            "description": "Not available in curated database.",
            "culinary_uses": None, "storage": None, "varieties": None,
            "appearance": None, "nutrition": "Not available in curated database",
            "emoji": "🌿", "color": "#2e7d32", "image_url": None}


def load_metrics():
    path = os.path.join(REPORTS_DIR, "metrics.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (ValueError, OSError):
        return None


# ------------------------------------------------------------------- CORS
@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,DELETE,OPTIONS"
    return resp


@app.errorhandler(413)
def too_large(_e):
    return jsonify(error="File too large. Maximum size is 8 MB per image."), 413


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return jsonify(error="Not found"), 404
    return send_from_directory(BASE, "index.html")


@app.errorhandler(500)
def server_error(_e):
    return jsonify(error="Internal server error"), 500


# -------------------------------------------------------------- static shell
@app.route("/")
def index():
    return send_from_directory(BASE, "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    allowed = ("style.css", "script.js", "manifest.json", "sw.js")
    if filename in allowed:
        return send_from_directory(BASE, filename)
    if filename.startswith("icons/") and ".." not in filename:
        return send_from_directory(BASE, filename)
    if filename.startswith("uploads/") and ".." not in filename:
        return send_from_directory(BASE, filename)
    if filename.startswith("reports/") and filename.endswith(".png") and ".." not in filename:
        return send_from_directory(BASE, filename)
    return jsonify(error="Not found"), 404


# ------------------------------------------------------------------ predict
_predictor = {"fn": None, "error": None, "tried": False}


def get_predictor():
    if not _predictor["tried"]:
        _predictor["tried"] = True
        try:
            import predict as predict_module
            if hasattr(predict_module, "load_model"):
                predict_module.load_model()
            _predictor["fn"] = predict_module.predict_image
        except Exception as exc:  # model/predict.py not ready yet
            _predictor["error"] = str(exc)
    return _predictor["fn"]


def run_prediction(file_storage):
    """Validate + save one upload, predict, store, return result dict or (dict, status)."""
    name = secure_filename(file_storage.filename or "")
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXT:
        return {"error": "Only JPG, JPEG or PNG images are allowed.",
                "filename": file_storage.filename}, 400
    data = file_storage.read()
    if len(data) > MAX_BYTES:
        return {"error": "File too large. Maximum size is 8 MB per image.",
                "filename": file_storage.filename}, 413
    if not data:
        return {"error": "Empty file.", "filename": file_storage.filename}, 400

    fn = get_predictor()
    if fn is None:
        return {"error": MODEL_MISSING_MSG, "code": "model_missing",
                "model_missing": True, "detail": _predictor["error"]}, 503

    saved_name = f"{datetime.now():%Y%m%d%H%M%S}_{uuid.uuid4().hex[:8]}_{name}"
    path = os.path.join(UPLOAD_DIR, saved_name)
    with open(path, "wb") as fh:
        fh.write(data)

    started = time.time()
    try:
        result = fn(path)
    except Exception as exc:
        return {"error": f"Prediction failed: {exc}"}, 500
    processing_ms = result.get("processing_ms")
    if processing_ms is None:
        processing_ms = round((time.time() - started) * 1000, 1)

    predicted = result.get("predicted")
    confidence = float(result.get("confidence") or 0)
    top3 = result.get("top3") or [{"label": predicted, "confidence": confidence}]
    uncertain = bool(result.get("uncertain", confidence < 0.5))

    cur = db().execute(
        "INSERT INTO detections(image_path,predicted,confidence,top3_json,"
        "processing_ms,created_at) VALUES (?,?,?,?,?,?)",
        (f"uploads/{saved_name}", predicted, confidence, json.dumps(top3),
         processing_ms, now_iso()))
    db().commit()

    return {
        "detection_id": cur.lastrowid,
        "filename": file_storage.filename,
        "image_url": f"/uploads/{saved_name}",
        "predicted": predicted,
        "confidence": confidence,
        "top3": top3,
        "processing_ms": processing_ms,
        "uncertain": uncertain,
        "message": UNCERTAIN_MSG if uncertain else None,
        "model_version": result.get("model_version"),
        "spice": get_spice(predicted) if predicted else None,
    }, 200


@app.route("/api/health")
def health():
    return jsonify(status="ok", app="SpiceAI", spices=len(SPICES),
                   model_trained=os.path.exists(MODEL_PATH))


@app.route("/api/predict", methods=["POST"])
def api_predict():
    file = request.files.get("image") or next(iter(request.files.values()), None)
    if file is None:
        return jsonify(error="No image uploaded. Send multipart field 'image'."), 400
    payload, status = run_prediction(file)
    return jsonify(payload), status


@app.route("/api/predict/batch", methods=["POST"])
def api_predict_batch():
    files = (request.files.getlist("images") or request.files.getlist("files")
             or request.files.getlist("image"))
    if not files:
        return jsonify(error="No images uploaded. Send multipart field 'images'."), 400
    results = []
    for f in files[:20]:
        payload, status = run_prediction(f)
        payload["status"] = status
        results.append(payload)
    return jsonify(results=results, count=len(results))


# ------------------------------------------------------------------- spices
@app.route("/api/spices")
def api_spices():
    q = (request.args.get("q") or "").strip().lower()
    category = (request.args.get("category") or "").strip().lower()
    sort = request.args.get("sort") or "name"
    rows = [spice_row_to_dict(r) for r in db().execute("SELECT * FROM spices")]
    if category and category != "all":
        rows = [r for r in rows if r["category"] == category or r["category"] == "both"]
    if q:
        def matches(r):
            hay = " ".join(str(x) for x in [
                r["name"], r["label"], r["scientific_name"],
                r["common_names"].get("hindi"), r["common_names"].get("telugu"),
                r["description"]]).lower()
            return q in hay
        rows = [r for r in rows if matches(r)]
    if sort == "name_desc":
        rows.sort(key=lambda r: r["name"], reverse=True)
    elif sort == "category":
        rows.sort(key=lambda r: (r["category"], r["name"]))
    else:
        rows.sort(key=lambda r: r["name"])
    return jsonify(spices=rows, count=len(rows))


@app.route("/api/spices/<spice_id>")
def api_spice(spice_id):
    row = db().execute("SELECT * FROM spices WHERE id=? OR label=?",
                       (spice_id, spice_id)).fetchone()
    if not row:
        return jsonify(error="Spice not found"), 404
    return jsonify(spice=spice_row_to_dict(row))


@app.route("/api/spices/<spice_id>/image")
def api_spice_image(spice_id):
    label = secure_filename(spice_id)
    for root in (os.path.join(BASE, "dataset", "train"),
                 os.path.join(BASE, "dataset"),
                 os.path.join(BASE, "data", "train")):
        folder = os.path.join(root, label)
        if os.path.isdir(folder):
            for fname in sorted(os.listdir(folder)):
                if fname.lower().rsplit(".", 1)[-1] in ALLOWED_EXT:
                    return send_from_directory(folder, fname)
    # Fresh clone has no dataset/ images (excluded from GitHub): never 404.
    # Serve a generated deep-green/gold SVG profile card for the spice.
    spice = get_spice(label)
    name = (spice.get("name") or label.replace("_", " ").title())
    emoji = spice.get("emoji") or "🌿"
    color = spice.get("color") or "#d4af37"
    if not re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(color)):
        color = "#d4af37"
    def esc(t):
        return (str(t).replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#06281c"/><stop offset="1" stop-color="#0b3d2a"/>
</linearGradient></defs>
<rect width="800" height="600" fill="url(#g)"/>
<circle cx="400" cy="235" r="130" fill="{color}" opacity="0.22"/>
<circle cx="400" cy="235" r="104" fill="none" stroke="#d4af37" stroke-width="5"/>
<text x="400" y="278" font-size="104" text-anchor="middle">{esc(emoji)}</text>
<text x="400" y="430" font-family="Georgia,serif" font-size="54" fill="#f5eeda" text-anchor="middle">{esc(name)}</text>
<text x="400" y="482" font-family="Arial,sans-serif" font-size="24" fill="#d4af37" text-anchor="middle">SpiceAI</text>
</svg>"""
    return Response(svg, mimetype="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=86400"})


# ------------------------------------------------------------------ history
def detection_dict(row):
    d = dict(row)
    d["top3"] = json.loads(d.pop("top3_json") or "[]")
    d["image_url"] = "/" + d["image_path"] if d.get("image_path") else None
    d["spice_name"] = get_spice(d["predicted"])["name"] if d.get("predicted") else None
    return d


@app.route("/api/history")
def api_history():
    q = (request.args.get("q") or "").strip().lower()
    date = (request.args.get("date") or "").strip()
    sql, params = "SELECT * FROM detections WHERE 1=1", []
    if q:
        sql += " AND LOWER(predicted) LIKE ?"
        params.append(f"%{q}%")
    if date:
        sql += " AND substr(created_at,1,10)=?"
        params.append(date)
    sql += " ORDER BY id DESC LIMIT 500"
    rows = [detection_dict(r) for r in db().execute(sql, params)]
    return jsonify(history=rows, count=len(rows))


@app.route("/api/history/<int:detection_id>", methods=["DELETE"])
def api_history_delete(detection_id):
    cur = db().execute("DELETE FROM detections WHERE id=?", (detection_id,))
    db().commit()
    if cur.rowcount == 0:
        return jsonify(error="Detection not found"), 404
    return jsonify(deleted=detection_id)


@app.route("/api/history/export.csv")
def api_history_csv():
    rows = db().execute("SELECT * FROM detections ORDER BY id DESC")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "predicted", "confidence", "processing_ms",
                     "image_path", "created_at"])
    for r in rows:
        writer.writerow([r["id"], r["predicted"], r["confidence"],
                         r["processing_ms"], r["image_path"], r["created_at"]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=spiceai_history.csv"})


# ------------------------------------------------------- metrics / dashboard
@app.route("/api/model-performance")
def api_model_performance():
    metrics = load_metrics()
    graphs = {name: (f"/reports/{name}.png"
                     if os.path.exists(os.path.join(REPORTS_DIR, name + ".png")) else None)
              for name in ("training_curves", "confusion_matrix", "dataset_distribution")}
    if metrics is None:
        return jsonify(trained=False, message="Model not trained yet.",
                       metrics=None, graphs=graphs)
    return jsonify(trained=True, metrics=metrics, graphs=graphs)


@app.route("/api/dashboard")
def api_dashboard():
    total_spices = db().execute("SELECT COUNT(*) c FROM spices").fetchone()["c"]
    total_predictions = db().execute("SELECT COUNT(*) c FROM detections").fetchone()["c"]
    recent = [detection_dict(r) for r in db().execute(
        "SELECT * FROM detections ORDER BY id DESC LIMIT 5")]
    metrics = load_metrics()
    return jsonify(
        total_spices=total_spices,
        total_predictions=total_predictions,
        accuracy=(metrics or {}).get("accuracy"),
        recent=recent,
        training_status="trained" if metrics else "not trained yet",
        dataset=(metrics or {}).get("dataset_counts"),
        model_type=((metrics or {}).get("training") or {}).get("model_type"),
    )


@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    data = request.get_json(silent=True) or {}
    detection_id = data.get("detection_id")
    if detection_id is None or "correct" not in data:
        return jsonify(error="Send JSON {detection_id, correct, suggested}"), 400
    exists = db().execute("SELECT id FROM detections WHERE id=?",
                          (detection_id,)).fetchone()
    if not exists:
        return jsonify(error="Detection not found"), 404
    cur = db().execute(
        "INSERT INTO feedback(detection_id,correct,suggested,verified,created_at)"
        " VALUES (?,?,?,0,?)",
        (detection_id, 1 if data["correct"] else 0,
         (data.get("suggested") or "").strip() or None, now_iso()))
    db().commit()
    return jsonify(feedback_id=cur.lastrowid, verified=0,
                    message="Thanks! Feedback saved for review.")


# ---------------------------------------------------------------- PDF report
def _pdf_escape(text):
    return str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(lines, jpeg_bytes=None, img_w=0, img_h=0):
    """Minimal one-page PDF (no external deps), optional embedded JPEG."""
    content = ["BT /F1 20 Tf 50 790 Td (SpiceAI Detection Report) Tj ET"]
    y = 750
    for line in lines:
        content.append(f"BT /F1 12 Tf 50 {y} Td ({_pdf_escape(line)}) Tj ET")
        y -= 20
    objects = []
    if jpeg_bytes:
        disp_w = 300
        disp_h = max(1, int(disp_w * img_h / max(1, img_w)))
        content.append(f"q {disp_w} 0 0 {disp_h} 50 {y - disp_h - 10} cm /Im1 Do Q")
    stream = "\n".join(content).encode("latin-1", "replace")

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    resources = b"<< /Font << /F1 4 0 R >>"
    if jpeg_bytes:
        resources += b" /XObject << /Im1 6 0 R >>"
    resources += b" >>"
    objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                   b"/Contents 5 0 R /Resources " + resources + b" >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
                   + stream + b"\nendstream")
    if jpeg_bytes:
        objects.append(b"<< /Type /XObject /Subtype /Image /Width "
                       + str(img_w).encode() + b" /Height " + str(img_h).encode()
                       + b" /ColorSpace /DeviceRGB /BitsPerComponent 8 "
                         b"/Filter /DCTDecode /Length "
                       + str(len(jpeg_bytes)).encode() + b" >>\nstream\n"
                       + jpeg_bytes + b"\nendstream")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF").encode()
    return bytes(out)


@app.route("/api/report/<int:detection_id>")
def api_report(detection_id):
    row = db().execute("SELECT * FROM detections WHERE id=?",
                       (detection_id,)).fetchone()
    if not row:
        return jsonify(error="Detection not found"), 404
    d = detection_dict(row)
    spice = get_spice(d["predicted"]) if d["predicted"] else {}
    lines = [
        f"Detection ID: {d['id']}",
        f"Date (UTC): {d['created_at']}",
        f"Predicted spice: {spice.get('name', d['predicted'])}",
        f"Scientific name: {spice.get('scientific_name') or '-'}",
        f"Confidence: {round((d['confidence'] or 0) * 100, 1)}%",
        f"Processing time: {d['processing_ms']} ms",
        "Top 3 predictions:",
    ]
    for item in d["top3"][:3]:
        lines.append(f"  - {item.get('label')}: "
                     f"{round(float(item.get('confidence') or 0) * 100, 1)}%")
    desc = (spice.get("description") or "")[:220]
    if desc:
        lines += ["", "About:", desc[:110], desc[110:]]

    jpeg, w, h = None, 0, 0
    img_path = os.path.join(BASE, d["image_path"] or "")
    if d["image_path"] and os.path.exists(img_path):
        try:
            from PIL import Image
            img = Image.open(img_path).convert("RGB")
            img.thumbnail((600, 600))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=85)
            jpeg, (w, h) = buf.getvalue(), img.size
        except Exception:
            jpeg = None
    pdf = build_pdf(lines, jpeg, w, h)
    return send_file(io.BytesIO(pdf), mimetype="application/pdf",
                     as_attachment=True,
                     download_name=f"spiceai_report_{detection_id}.pdf")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
