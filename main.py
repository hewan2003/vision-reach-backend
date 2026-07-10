from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from config import ALLOWED_ORIGINS, DR_SPACE, GLAUCOMA_SPACE, HF_TOKEN
from inference import classify_image
from labels import DR_LABEL_TO_CLASS, GLAUCOMA_LABEL_TO_CLASS
from models import Assessment, DrPredictResponse, GlaucomaPredictResponse
from recommendations import dr_recommendation, glaucoma_recommendation

app = FastAPI(title="VisionReach Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["POST"],
    allow_headers=["*"],
    allow_credentials=False,
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict/dr", response_model=DrPredictResponse, response_model_by_alias=True)
async def predict_dr(file: UploadFile = File(...)):
    class_index, label, confidence = await classify_image(file, DR_SPACE, HF_TOKEN, DR_LABEL_TO_CLASS)
    return DrPredictResponse(
        dr=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=dr_recommendation(class_index),
    )


@app.post("/predict/glaucoma", response_model=GlaucomaPredictResponse, response_model_by_alias=True)
async def predict_glaucoma(file: UploadFile = File(...)):
    class_index, label, confidence = await classify_image(file, GLAUCOMA_SPACE, HF_TOKEN, GLAUCOMA_LABEL_TO_CLASS)
    return GlaucomaPredictResponse(
        glaucoma=Assessment(class_=class_index, label=label, confidence=confidence),
        recommendation=glaucoma_recommendation(class_index),
    )
