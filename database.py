import os
import json
import sqlite3
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "infrasight.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

ALLOWED_STATUSES = {"Pending", "In Progress", "Resolved"}

SEED_COMPLAINTS = [
    (
        "INF-101",
        "Aarav Sharma",
        "Block A, Ground Floor Pillars",
        "Spalling",
        "Concrete flaking off near the main load-bearing column exposing rusted rebar.",
        None,
        "Structural",
        "High",
        0.91,
        "Demo / placeholder analysis",
        "Pending",
        "2026-12-10 09:15:00",
    ),
    (
        "INF-102",
        "Meera Nair",
        "Academic Block C, Courtyard Drain",
        "Stagnant water",
        "Water pooling near the walkway entrance after rain due to clogged drainage grate.",
        None,
        "Functional",
        "Medium",
        0.84,
        "Demo / placeholder analysis",
        "In Progress",
        "2026-12-11 11:30:00",
    ),
    (
        "INF-103",
        "Rohan Verma",
        "Library Reading Hall, East Wall",
        "Paint peeling",
        "Dampness caused exterior paint layers to blister and peel near the window frame.",
        None,
        "Performance",
        "Low",
        0.78,
        "Demo / placeholder analysis",
        "Resolved",
        "2026-12-12 14:45:00",
    ),
    (
        "INF-104",
        "Ananya Gupta",
        "Cafeteria Corridor, Near West Exit",
        "Cracked tiles",
        "Four ceramic floor tiles are cracked and loose, creating a tripping hazard.",
        None,
        "Functional",
        "Medium",
        0.86,
        "Demo / placeholder analysis",
        "Pending",
        "2026-12-13 10:20:00",
    ),
    (
        "INF-105",
        "Kabir Singh",
        "Workshop Building, North Stairwell",
        "Spalling",
        "Chunks of concrete chipped off from the underside of the first-floor landing slab.",
        None,
        "Structural",
        "High",
        0.91,
        "Demo / placeholder analysis",
        "In Progress",
        "2026-12-14 16:05:00",
    ),
]

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create the complaints table from schema.sql and seed initial sample rows if empty."""
    with get_connection() as conn:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())

        count = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO complaints (
                    complaint_code, name, location, defect_type, description,
                    image_filename, category, priority, confidence,
                    analysis_source, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                SEED_COMPLAINTS,
            )
            conn.commit()

def generate_next_complaint_code(conn) -> str:
    rows = conn.execute("SELECT complaint_code FROM complaints").fetchall()
    max_num = 100
    for row in rows:
        code = row["complaint_code"]
        if code and code.upper().startswith("INF-"):
            try:
                num = int(code.split("-", 1)[1])
                if num > max_num:
                    max_num = num
            except ValueError:
                continue
    return f"INF-{max_num + 1}"


def row_to_dict(row) -> dict:
    if row is None:
        return None
    image_filename = row["image_filename"]
    return {
        "id": row["complaint_code"],
        "db_id": row["id"],
        "complaint_code": row["complaint_code"],
        "name": row["name"],
        "location": row["location"],
        "defect": row["defect_type"],
        "defect_type": row["defect_type"],
        "description": row["description"],
        "image_filename": image_filename,
        "image_url": f"/uploads/{image_filename}" if image_filename else "",
        "category": row["category"],
        "priority": row["priority"],
        "confidence": row["confidence"],
        "analysis_source": row["analysis_source"],
        "status": row["status"],
        "date": row["created_at"].split(" ")[0],
        "created_at": row["created_at"],
    }

def insert_complaint(
    name: str,
    location: str,
    defect_type: str,
    description: str,
    image_filename: str | None,
    analysis: dict,
) -> dict:
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        complaint_code = generate_next_complaint_code(conn)
        conn.execute(
            """
            INSERT INTO complaints (
                complaint_code, name, location, defect_type, description,
                image_filename, category, priority, confidence,
                analysis_source, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_code,
                name,
                location,
                defect_type,
                description,
                image_filename,
                analysis["category"],
                analysis["priority"],
                analysis["confidence"],
                analysis["analysis_source"],
                "Pending",
                created_at,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM complaints WHERE complaint_code = ?",
            (complaint_code,),
        ).fetchone()
        return row_to_dict(row)


def fetch_complaints(status=None, category=None, priority=None, search=None) -> list[dict]:
    query = "SELECT * FROM complaints WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)
    if category:
        query += " AND category = ?"
        params.append(category)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    if search:
        query += " AND (LOWER(complaint_code) LIKE ? OR LOWER(location) LIKE ? OR LOWER(description) LIKE ? OR LOWER(defect_type) LIKE ?)"
        like_term = f"%{search.lower()}%"
        params.extend([like_term, like_term, like_term, like_term])

    query += " ORDER BY id DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [row_to_dict(r) for r in rows]


def fetch_complaint_by_code(complaint_code: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE UPPER(complaint_code) = UPPER(?)",
            (complaint_code,),
        ).fetchone()
        return row_to_dict(row)


def update_complaint_status(complaint_code: str, new_status: str) -> dict | None:
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE complaints SET status = ? WHERE UPPER(complaint_code) = UPPER(?)",
            (new_status, complaint_code),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT * FROM complaints WHERE UPPER(complaint_code) = UPPER(?)",
            (complaint_code,),
        ).fetchone()
        return row_to_dict(row)

def insert_analysis(complaint_code: str, analysis: dict):
    """Save a YOLO prediction record separately from maintenance priority."""
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO analyses (
            complaint_code, predicted_class, confidence, bbox_json,
            annotated_image, model_version, analysis_source, status,
            error_message, analyzed_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            complaint_code,
            analysis.get("predicted_class"),
            analysis.get("confidence"),
            analysis.get("bbox_json", "[]"),
            analysis.get("annotated_image"),
            analysis.get("model_version"),
            analysis.get("analysis_source", "YOLO AI model inference"),
            analysis.get("status", "ok"),
            analysis.get("error_message"),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    conn.commit()
    conn.close()


def fetch_latest_analysis(complaint_code: str):
    """Return the latest linked AI analysis for a complaint, or None."""
    conn = get_connection()
    row = conn.execute(
        """
        SELECT * FROM analyses
        WHERE complaint_code = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (complaint_code,),
    ).fetchone()
    conn.close()
    if row is None:
        return None

    data = dict(row)
    try:
        data["detections"] = json.loads(data.get("bbox_json") or "[]")
    except (TypeError, ValueError):
        data["detections"] = []
    data["annotated_image_url"] = (
        f"/uploads/{data['annotated_image']}" if data.get("annotated_image") else None
    )
    return data