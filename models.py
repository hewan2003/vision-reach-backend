from pydantic import BaseModel, ConfigDict, Field


class Assessment(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    class_: int = Field(alias="class")
    label: str
    confidence: float


class DrPredictResponse(BaseModel):
    dr: Assessment
    recommendation: str
    report_base64: str
    prediction_id: str | None = None


class GlaucomaPredictResponse(BaseModel):
    glaucoma: Assessment
    recommendation: str
    report_base64: str
    prediction_id: str | None = None


class FeedbackPayload(BaseModel):
    # Same scale as Assessment.class_: 0-4 for dr, 0-1 for glaucoma.
    ground_truth_class_index: int
