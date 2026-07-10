import os
import tempfile
import uuid

from fastapi import HTTPException, UploadFile
from gradio_client import Client, handle_file

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/tiff", "image/jpg"}
GRADIO_TIMEOUT_SECONDS = 55  # stay under Vercel's 60s maxDuration with margin


async def save_upload_to_tmp(file: UploadFile) -> str:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file upload")

    suffix = os.path.splitext(file.filename or "")[1] or ".jpg"
    tmp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4().hex}{suffix}")
    with open(tmp_path, "wb") as f:
        f.write(contents)

    return tmp_path


def run_gradio_predict(space: str, token: str, image_path: str) -> dict:
    try:
        client = Client(space, token=token, httpx_kwargs={"timeout": GRADIO_TIMEOUT_SECONDS})
        result = client.predict(handle_file(image_path), api_name="/predict")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Model service unavailable: {e}")

    if not isinstance(result, dict) or "label" not in result or "confidences" not in result:
        raise HTTPException(status_code=502, detail="Unexpected response shape from model service")

    return result


def parse_classification(result: dict, label_to_class: dict) -> tuple[int, str, float]:
    winning_label = result["label"]

    if winning_label not in label_to_class:
        raise HTTPException(status_code=502, detail=f"Unknown label returned by model: {winning_label}")

    class_index = label_to_class[winning_label]

    confidence = next(
        (c["confidence"] for c in result["confidences"] if c.get("label") == winning_label),
        None,
    )
    if confidence is None:
        raise HTTPException(status_code=502, detail="Could not find confidence for predicted label")

    return class_index, winning_label, float(confidence)


def cleanup_tmp(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


async def classify_image(file: UploadFile, space: str, token: str, label_to_class: dict) -> tuple[int, str, float]:
    tmp_path = await save_upload_to_tmp(file)
    try:
        raw = run_gradio_predict(space, token, tmp_path)
        return parse_classification(raw, label_to_class)
    finally:
        cleanup_tmp(tmp_path)
