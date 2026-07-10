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


class GlaucomaPredictResponse(BaseModel):
    glaucoma: Assessment
    recommendation: str
    report_base64: str
