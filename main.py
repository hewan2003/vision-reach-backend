import logging
import uuid
from datetime import datetime, timezone

import storage
from config import ALLOWED_ORIGINS, DR_SPACE, GLAUCOMA_SPACE, HF_TOKEN
from db.crud import fetch_prediction, insert_prediction, is_admin, update_ground_truth
from db.engine import async_session
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from inference import (
    cleanup_tmp,
    parse_classification,
    run_gradio_predict,
    save_upload_to_tmp,
    write_bytes_to_tmp,
)
from jwt_auth import require_user
from labels import DR_LABEL_TO_CLASS, GLAUCOMA_LABEL_TO_CLASS
from models import Assessment, DrPredictResponse, FeedbackPayload, GlaucomaPredictResponse
from recommendations import dr_recommendation, glaucoma_recommendation
from report import build_dr_report_base64, build_glaucoma_report_base64

logger = logging.getLogger("visionreach")

app = FastAPI(title="VisionReach Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    allow_credentials=False,
)


def _new_patient_id() -> str:
    return f"VR-{uuid.uuid4().hex[:4].upper()}"


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%d-%m-%Y")


async def _persist_prediction(
    *,
    user_id: str,
    scan_type: str,
    class_index: int,
    label: str,
    confidence: float,
    recommendation: str,
    outcome: str,
    patient_id: str,
    exam_date: str,
    tmp_path: str,
    content_type: str,
) -> str | None:
    """Upload the scan image and insert a predictions row. Failures are
    logged and swallowed rather than raised, so a persistence hiccup never
    breaks the user-facing scan result -- this is a deliberate
    availability-over-strict-audit tradeoff; revisit if audit completeness
    ever matters more than uptime for these endpoints."""
    try:
        prediction_id = str(uuid.uuid4())
        with open(tmp_path, "rb") as f:
            image_bytes = f.read()
        image_path = storage.upload_scan_image(user_id, prediction_id, image_bytes, content_type)
        async with async_session() as session:
            await insert_prediction(
                session,
                id=prediction_id,
                user_id=user_id,
                scan_type=scan_type,
                class_index=class_index,
                label=label,
                confidence=confidence,
                recommendation=recommendation,
                outcome=outcome,
                patient_id=patient_id,
                exam_date=exam_date,
                image_path=image_path,
                image_content_type=content_type,
            )
        return prediction_id
    except Exception:
        logger.exception("Failed to persist prediction for user %s", user_id)
        return None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict/dr", response_model=DrPredictResponse, response_model_by_alias=True)
async def predict_dr(file: UploadFile = File(...), user_id: str = Depends(require_user)):
    content_type = file.content_type
    tmp_path = await save_upload_to_tmp(file)
    try:
        raw = run_gradio_predict(DR_SPACE, HF_TOKEN, tmp_path)
        class_index, label, confidence = parse_classification(raw, DR_LABEL_TO_CLASS)
        recommendation = dr_recommendation(class_index)
        patient_id = _new_patient_id()
        exam_date = _today()
        outcome = "Diabetic Retinopathy detected." if class_index > 0 else "No DR detected."
        report_base64 = build_dr_report_base64(
            tmp_path, class_index, label, confidence, recommendation, patient_id, exam_date
        )
        prediction_id = await _persist_prediction(
            user_id=user_id,
            scan_type="dr",
            class_index=class_index,
            label=label,
            confidence=confidence,
            recommendation=recommendation,
            outcome=outcome,
            patient_id=patient_id,
            exam_date=exam_date,
            tmp_path=tmp_path,
            content_type=content_type,
        )
    finally:
        cleanup_tmp(tmp_path)

    return DrPredictResponse(
        dr=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=recommendation,
        report_base64=report_base64,
        prediction_id=prediction_id,
    )


@app.post("/predict/glaucoma", response_model=GlaucomaPredictResponse, response_model_by_alias=True)
async def predict_glaucoma(file: UploadFile = File(...), user_id: str = Depends(require_user)):
    content_type = file.content_type
    tmp_path = await save_upload_to_tmp(file)
    try:
        raw = run_gradio_predict(GLAUCOMA_SPACE, HF_TOKEN, tmp_path)
        class_index, label, confidence = parse_classification(raw, GLAUCOMA_LABEL_TO_CLASS)
        recommendation = glaucoma_recommendation(class_index)
        patient_id = _new_patient_id()
        exam_date = _today()
        outcome = "Glaucoma detected." if class_index == 1 else "No Glaucoma detected."
        report_base64 = build_glaucoma_report_base64(
            tmp_path, class_index, label, confidence, recommendation, patient_id, exam_date
        )
        prediction_id = await _persist_prediction(
            user_id=user_id,
            scan_type="glaucoma",
            class_index=class_index,
            label=label,
            confidence=confidence,
            recommendation=recommendation,
            outcome=outcome,
            patient_id=patient_id,
            exam_date=exam_date,
            tmp_path=tmp_path,
            content_type=content_type,
        )
    finally:
        cleanup_tmp(tmp_path)

    return GlaucomaPredictResponse(
        glaucoma=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=recommendation,
        report_base64=report_base64,
        prediction_id=prediction_id,
    )


@app.get("/predictions/{prediction_id}/report")
async def get_report(prediction_id: str, user_id: str = Depends(require_user)):
    async with async_session() as session:
        row = await fetch_prediction(session, prediction_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        if str(row.user_id) != user_id and not await is_admin(session, user_id):
            raise HTTPException(status_code=404, detail="Not found")

        scan_type = row.scan_type
        class_index = row.class_index
        label = row.label
        confidence = float(row.confidence)
        recommendation = row.recommendation
        patient_id = row.patient_id
        exam_date = row.exam_date
        image_path = row.image_path

    image_bytes = storage.download_image(image_path)
    tmp_path = write_bytes_to_tmp(image_bytes)
    try:
        if scan_type == "dr":
            report_base64 = build_dr_report_base64(
                tmp_path, class_index, label, confidence, recommendation, patient_id, exam_date
            )
        else:
            report_base64 = build_glaucoma_report_base64(
                tmp_path, class_index, label, confidence, recommendation, patient_id, exam_date
            )
    finally:
        cleanup_tmp(tmp_path)

    return {"report_base64": report_base64}


@app.post("/predictions/{prediction_id}/feedback")
async def submit_feedback(
    prediction_id: str, payload: FeedbackPayload, user_id: str = Depends(require_user)
):
    """Optional clinician feedback: the actual diagnosis for a scan, used
    later to evaluate/retrain the model. Only the scan's own owner may
    submit this (not admins, not other users)."""
    async with async_session() as session:
        row = await fetch_prediction(session, prediction_id)
        if row is None or str(row.user_id) != user_id:
            raise HTTPException(status_code=404, detail="Not found")

        max_class = 4 if row.scan_type == "dr" else 1
        if not (0 <= payload.ground_truth_class_index <= max_class):
            raise HTTPException(
                status_code=400,
                detail=f"ground_truth_class_index must be between 0 and {max_class} for this scan type",
            )

        await update_ground_truth(session, prediction_id, user_id, payload.ground_truth_class_index)

    return {"ok": True}
