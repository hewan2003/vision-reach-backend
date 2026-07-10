import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from config import ALLOWED_ORIGINS, DR_SPACE, GLAUCOMA_SPACE, HF_TOKEN
from inference import cleanup_tmp, parse_classification, run_gradio_predict, save_upload_to_tmp
from labels import DR_LABEL_TO_CLASS, GLAUCOMA_LABEL_TO_CLASS
from models import Assessment, DrPredictResponse, GlaucomaPredictResponse
from recommendations import dr_recommendation, glaucoma_recommendation
from report import build_dr_report_base64, build_glaucoma_report_base64

app = FastAPI(title="VisionReach Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["POST"],
    allow_headers=["*"],
    allow_credentials=False,
)


def _new_patient_id() -> str:
    return f"VR-{uuid.uuid4().hex[:4].upper()}"


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%d-%m-%Y")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict/dr", response_model=DrPredictResponse, response_model_by_alias=True)
async def predict_dr(file: UploadFile = File(...)):
    tmp_path = await save_upload_to_tmp(file)
    try:
        raw = run_gradio_predict(DR_SPACE, HF_TOKEN, tmp_path)
        class_index, label, confidence = parse_classification(raw, DR_LABEL_TO_CLASS)
        recommendation = dr_recommendation(class_index)
        report_base64 = build_dr_report_base64(
            tmp_path, class_index, label, confidence, recommendation, _new_patient_id(), _today()
        )
    finally:
        cleanup_tmp(tmp_path)

    return DrPredictResponse(
        dr=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=recommendation,
        report_base64=report_base64,
    )


@app.post("/predict/glaucoma", response_model=GlaucomaPredictResponse, response_model_by_alias=True)
async def predict_glaucoma(file: UploadFile = File(...)):
    tmp_path = await save_upload_to_tmp(file)
    try:
        raw = run_gradio_predict(GLAUCOMA_SPACE, HF_TOKEN, tmp_path)
        class_index, label, confidence = parse_classification(raw, GLAUCOMA_LABEL_TO_CLASS)
        recommendation = glaucoma_recommendation(class_index)
        report_base64 = build_glaucoma_report_base64(
            tmp_path, class_index, label, confidence, recommendation, _new_patient_id(), _today()
        )
    finally:
        cleanup_tmp(tmp_path)

    return GlaucomaPredictResponse(
        glaucoma=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=recommendation,
        report_base64=report_base64,
    )
