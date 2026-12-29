from pydantic import BaseModel, ConfigDict


class ExamSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    slug: str
    title: str
    category: str
    description: str | None = None


class PublishedTestSummary(BaseModel):
    id: str
    title: str
    description: str | None = None
    duration_minutes: int
    total_marks: int
    is_paid: bool
    price_paise: int
    exam_title: str
    exam_category: str
