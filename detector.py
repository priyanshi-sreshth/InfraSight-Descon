import os
import json
import uuid
import cv2
from ultralytics import YOLO

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "best.pt")

_model = None
_model_error = None


def load_model_once():
    """Load the trained YOLO model once when Flask starts."""
    global _model, _model_error
    if _model is not None or _model_error is not None:
        return
    if not os.path.exists(MODEL_PATH):
        _model_error = f"Model weights not found at {MODEL_PATH}."
        return
    try:
        _model = YOLO(MODEL_PATH)
    except Exception as exc:
        _model_error = str(exc)


load_model_once()


def run_defect_detection(image_path: str, output_dir: str, conf_threshold: float = 0.25) -> dict:
    """
    Runs YOLO inference on a saved complaint image.
    Detection is NOT structural diagnosis; confidence is NOT maintenance priority.
    """
    if _model is None:
        return {
            "status": "unavailable",
            "analysis_source": "Model unavailable (not an AI prediction)",
            "model_version": None,
            "predicted_class": None,
            "confidence": None,
            "detections": [],
            "bbox_json": json.dumps([]),
            "annotated_image": None,
            "error_message": _model_error or "YOLO model failed to load.",
        }

    img = cv2.imread(image_path)
    if img is None:
        return {
            "status": "invalid_image",
            "analysis_source": "Invalid image file",
            "model_version": os.path.basename(MODEL_PATH),
            "predicted_class": None,
            "confidence": None,
            "detections": [],
            "bbox_json": json.dumps([]),
            "annotated_image": None,
            "error_message": "Could not decode uploaded image.",
        }

    try:
        results = _model.predict(source=image_path, conf=conf_threshold, verbose=False)
        result = results[0]
        names = result.names

        detections = []
        for box in result.boxes:
            cls_id = int(box.cls[0].item())
            conf = round(float(box.conf[0].item()), 4)
            x1, y1, x2, y2 = [round(float(v), 2) for v in box.xyxy[0].tolist()]
            detections.append({
                "class_id": cls_id,
                "class_name": names.get(cls_id, str(cls_id)),
                "confidence": conf,
                "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
            })

        if not detections:
            return {
                "status": "no_detection",
                "analysis_source": "YOLO model (no defect detected)",
                "model_version": os.path.basename(MODEL_PATH),
                "predicted_class": "None detected",
                "confidence": 0.0,
                "detections": [],
                "bbox_json": json.dumps([]),
                "annotated_image": None,
                "error_message": None,
            }

        detections.sort(key=lambda d: d["confidence"], reverse=True)
        top = detections[0]

        annotated_name = f"pred_{uuid.uuid4().hex}.jpg"
        annotated_path = os.path.join(output_dir, annotated_name)
        cv2.imwrite(annotated_path, result.plot())

        return {
            "status": "ok",
            "analysis_source": "YOLO AI model inference",
            "model_version": os.path.basename(MODEL_PATH),
            "predicted_class": top["class_name"],
            "confidence": top["confidence"],
            "detections": detections,
            "bbox_json": json.dumps(detections),
            "annotated_image": annotated_name,
            "error_message": None,
        }
    except Exception as exc:
        return {
            "status": "error",
            "analysis_source": "Inference error",
            "model_version": os.path.basename(MODEL_PATH),
            "predicted_class": None,
            "confidence": None,
            "detections": [],
            "bbox_json": json.dumps([]),
            "annotated_image": None,
            "error_message": str(exc),
        }