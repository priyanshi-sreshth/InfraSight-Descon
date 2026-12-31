CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    defect_type TEXT NOT NULL,
    description TEXT NOT NULL,
    image_filename TEXT,
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    confidence REAL NOT NULL,
    analysis_source TEXT NOT NULL DEFAULT 'Demo / placeholder analysis',
    status TEXT NOT NULL DEFAULT 'Pending',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_code TEXT NOT NULL,
    predicted_class TEXT,
    confidence REAL,
    bbox_json TEXT,
    annotated_image TEXT,
    model_version TEXT,
    analysis_source TEXT NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    analyzed_at TEXT NOT NULL,
    FOREIGN KEY (complaint_code) REFERENCES complaints (complaint_code)
);