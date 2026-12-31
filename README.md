# InfraSight – Assignment 3 (Frontend Prototype)

InfraSight is an infrastructure defect reporting platform. This assignment is a complete, frontend-only prototype built with **HTML, CSS and vanilla JavaScript**. Users can submit and track complaints; staff can view, search, filter and update them. There is no backend and no AI model – all data is simulated and stored in the browser.

## How to run

1. Keep all files in the folder structure shown below.
2. Open `index.html` in any modern browser (Chrome, Edge, Firefox, Safari). Double-clicking the file is enough – no server or installation is needed.
3. Use the navigation bar to move between **Home**, **Report a Defect**, **Track Complaints** and the **Staff Portal** (`staff.html`).

## File structure

```
InfraSight/
├── index.html        Home, User Portal (complaint form + tracking)
├── staff.html        Staff Portal (dashboard, list, details, status update)
├── css/
│   └── style.css     Shared styles for both portals
├── js/
│   └── script.js     All behaviour: validation, preview, storage, search, filters
├── assets/           (empty – reserved for images/icons)
├── screenshots/      User Portal, Staff Portal and status-update screenshots
└── README.md
```

HTML, CSS and JavaScript are kept in separate files. No frameworks or libraries are used (no React, Vue, Angular, Bootstrap or Tailwind).

## Features

### User Portal (`index.html`)
- **Home and navigation** with the InfraSight name, a short introduction and links to both portals.
- **Complaint form** with name, location, defect type (Spalling, Stagnant water, Paint peeling, Cracked tiles), description and photo upload. Required fields are marked with `*`.
- **Validation** with clear messages for empty or too-short fields; only image files (under 5 MB) are accepted.
- **Image preview** before submission, with a "Remove photo" button.
- **Complaint ID generation** (e.g. `INF-106`) and a confirmation message after submitting.
- **Tracking table** showing ID, defect, location, date, priority and status, with **search by ID**, a **status filter** and **Clear filters**.
- **Empty-state message** when nothing matches.

### Staff Portal (`staff.html`)
- **Dashboard cards** for total, pending, in-progress and resolved complaints. The numbers are calculated from the stored records, not hardcoded.
- **Complaint list** with search (ID, location, description) and filters for **category**, **priority** and **status**, plus **Clear filters**.
- **Detail view** with description, location, reporter, date, category, priority, status and the uploaded image (a small thumbnail).
- **Status update** between Pending, In Progress and Resolved. The change refreshes the staff list, the dashboard counts and the User Portal tracking view.
- **Reset demo data** button to restore the five sample records.

### Design and accessibility
- Consistent look across both portals, built on the styled form from Assignment 2.
- Responsive layout: tables turn into stacked cards on narrow screens.
- Every form control has an associated `<label>`; errors are announced with `role="alert"`; visible keyboard-focus outlines are used on all interactive elements.
- Status labels (Pending, In Progress, Resolved) and priority labels (Low, Medium, High) are colour-coded **and** written as text.

## Sample data

Five sample complaints (INF-101 to INF-105) are created in JavaScript the first time the site is opened, matching the assignment table. Their categories and priorities are **sample values, not AI predictions**. New complaints receive a simple placeholder mapping by defect type (for example Spalling → Structural / High) so they can appear in the dashboard; this will later be replaced by a real model.

## localStorage limitations

- Data is saved with `localStorage` under the key `infrasight_complaints_v1`, so it **survives page refreshes in the same browser**.
- It is **not a shared database**: other users, other browsers and other devices will not see your complaints. Clearing site data or using a private window removes them.
- Photos are **not uploaded to any server**. Only a small compressed thumbnail is kept in localStorage so staff can see an image in the detail view; if storage is full the complaint is saved without the image.
- Sample complaints have no photo, so the detail view shows a "No image available" message for them.
- Browsers limit localStorage to roughly 5 MB, which is plenty for this demo.
- If you open the files directly from disk (`file://`), some browsers treat each file path as its own storage area; both pages live in the same folder, so they share data normally.

## Testing checklist

| Check | Result |
|---|---|
| Empty form shows validation messages | Pass |
| Image selection displays a preview | Pass |
| Valid submission generates an ID and appears in the list | Pass |
| Record remains after refreshing the same browser | Pass |
| Search and filters return correct records | Pass |
| Status updates change the user view and dashboard counts | Pass |
| Layout works on a narrow/mobile screen | Pass |

# InfraSight — Assignment 5: Computer Vision, YOLO Training & Flask Integration

InfraSight is a campus infrastructure defect reporting and management web application.
- **Assignments 1–3:** User Portal and Staff Portal frontend (`HTML`, `CSS`, `JavaScript`).
- **Assignment 4:** Flask backend, REST APIs, safe image uploads, and SQLite database (`infrasight.db`).
- **Assignment 5:** Computer-vision defect detection using a fine-tuned **YOLOv8n** model connected directly to Flask.

---

## 1. Setup & Run Instructions

1. **Create and activate a virtual environment** (Windows PowerShell):
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   pip install -r requirements.txt
   InfraSight/models/best.pt
   python app.py

Source: BD3 Dataset — https://github.com/Praveenkottari/BD3-Dataset (downloaded via Kaggle link in README)

Licence: CC BY-NC-SA 4.0

Annotation Tool: Roboflow (manual bounding-box annotation exported in YOLOv8 format)

Dataset Split: 70% Train / 20% Validation / 10% Test (358 total annotated images)

Class Note: Per instructor guidance, Stagnant water is not present in the BD3 dataset and was omitted from model training and detection. Training and evaluation use the defect classes available in the dataset.

Limitations
Limited dataset size & class coverage: Training used 358 images from the BD3 dataset, which does not include Stagnant water, limiting generalization to unseen campus defects and lighting conditions.

Visual pattern confusion: Poor lighting, shadows, small/distant defects, or textured backgrounds (e.g., stains or rough concrete) can lead to missed detections or lower confidence scores.

Flask Integration & Database Design
Model loaded once at startup: detector.py calls load_model_once() when imported by Flask, keeping best.pt in memory across requests.

Linked analyses table: Model predictions (predicted_class, confidence, bbox_json, annotated_image, model_version, analysis_source, status, error_message, analyzed_at) are stored in a separate SQLite analyses table linked to complaints via complaint_code.

Graceful error handling: Invalid/unreadable images, images with no detections above threshold (conf=0.25), missing weights, and inference errors are caught and returned as structured JSON without crashing the server.

Sample Output: Submitting a Spalling image produced INF-109 | AI: Spalling (55.6% conf) [YOLO AI model inference], with the annotated bounding-box image saved under uploads/ and displayed in the Staff Portal detail panel.