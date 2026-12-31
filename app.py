import os
import uuid
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

import database
from detector import run_defect_detection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
ALLOWED_DEFECTS = {"Spalling", "Stagnant water", "Paint peeling", "Cracked tiles"}
ALLOWED_STATUSES = {"Pending", "In Progress", "Resolved"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB limit

# Initialize SQLite database on startup
database.init_db()


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ===== Page Routes =====

@app.route("/")
@app.route("/index.html")
def index():
    return render_template("index.html")


@app.route("/staff")
@app.route("/staff.html")
def staff():
    return render_template("staff.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    safe_name = os.path.basename(filename)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe_name)


# ===== API Routes =====

@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    name = (request.form.get("name") or "").strip()
    location = (request.form.get("location") or "").strip()
    defect_type = (request.form.get("defect_type") or "").strip()
    description = (request.form.get("description") or "").strip()

    errors = {}
    if len(name) < 2:
        errors["name"] = "Please enter your name (at least 2 characters)."
    if len(location) < 3:
        errors["location"] = "Please enter a specific location (at least 3 characters)."
    if defect_type not in ALLOWED_DEFECTS:
        errors["defect_type"] = "Please select a valid defect type."
    if len(description) < 10:
        errors["description"] = "Please provide a description (at least 10 characters)."

    image_filename = None
    saved_path = None
    photo = request.files.get("defect_photo")
    if photo and photo.filename:
        if not allowed_file(photo.filename):
            errors["defect_photo"] = "Invalid file type. Allowed: png, jpg, jpeg, webp, gif."
        else:
            original_safe = secure_filename(photo.filename)
            ext = original_safe.rsplit(".", 1)[1].lower()
            image_filename = f"{uuid.uuid4().hex}.{ext}"

    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    # Save validated image to disk using safe unique filename
    if image_filename and photo:
        saved_path = os.path.join(app.config["UPLOAD_FOLDER"], image_filename)
        photo.save(saved_path)

    # Run real YOLO model inference on the uploaded image (separate from priority)
    if saved_path:
        analysis = run_defect_detection(saved_path, UPLOAD_FOLDER)
    else:
        analysis = {
            "status": "no_image",
            "analysis_source": "No image uploaded",
            "model_version": None,
            "predicted_class": None,
            "confidence": None,
            "detections": [],
            "bbox_json": "[]",
            "annotated_image": None,
            "error_message": None,
        }

    # Keep complaint priority separate from YOLO confidence
    saved_record = database.insert_complaint(
        name=name,
        location=location,
        defect_type=defect_type,
        description=description,
        image_filename=image_filename,
        analysis={
            "category": "Structural" if defect_type == "Spalling" else "Functional",
            "priority": "Medium",
            "confidence": analysis.get("confidence") or 0.0,
            "analysis_source": analysis.get("analysis_source"),
        },
    )

    # Store prediction separately in the linked analyses table
    if saved_path:
        database.insert_analysis(saved_record["id"], analysis)

    return jsonify(
        {
            "message": "Complaint submitted successfully.",
            "complaint": saved_record,
            "analysis": analysis,
        }
    ), 201


@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    status = (request.args.get("status") or "").strip() or None
    category = (request.args.get("category") or "").strip() or None
    priority = (request.args.get("priority") or "").strip() or None
    search = (request.args.get("search") or "").strip() or None

    records = database.fetch_complaints(
        status=status,
        category=category,
        priority=priority,
        search=search,
    )
    return jsonify({"complaints": records, "count": len(records)}), 200


@app.route("/api/complaints/<complaint_code>", methods=["GET"])
def get_complaint(complaint_code):
    record = database.fetch_complaint_by_code(complaint_code)
    if record is None:
        return jsonify({"error": f"Complaint '{complaint_code}' not found."}), 404

    analysis = database.fetch_latest_analysis(complaint_code)
    if analysis:
        record["analysis"] = analysis

    return jsonify({"complaint": record}), 200


@app.route("/api/complaints/<complaint_code>/status", methods=["PATCH"])
def patch_complaint_status(complaint_code):
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()

    if new_status not in ALLOWED_STATUSES:
        return (
            jsonify(
                {
                    "error": "Invalid status value. Allowed values: Pending, In Progress, Resolved."
                }
            ),
            400,
        )

    updated = database.update_complaint_status(complaint_code, new_status)
    if updated is None:
        return jsonify({"error": f"Complaint '{complaint_code}' not found."}), 404

    return jsonify(
        {
            "message": f"Status updated to '{new_status}'.",
            "complaint": updated,
        }
    ), 200


@app.errorhandler(413)
def file_too_large(_err):
    return jsonify({"error": "Uploaded image exceeds the 5 MB limit."}), 413


if __name__ == "__main__":
    app.run(debug=True)