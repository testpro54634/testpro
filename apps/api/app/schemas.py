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


from typing import Literal
from pydantic import Field, model_validator


class QuestionOptionInput(BaseModel):
    id: str = Field(min_length=1, max_length=24, pattern=r"^[a-zA-Z0-9_-]+$")
    en: str | None = Field(default=None, min_length=1, max_length=2000)
    hi: str | None = Field(default=None, min_length=1, max_length=2000)

    @model_validator(mode="after")
    def require_option_text(self):
        if not self.en and not self.hi:
            raise ValueError("Each option must contain English or Hindi text")
        return self


class QuestionCreateInput(BaseModel):
    exam_id: str
    question_type: Literal["single_choice", "multiple_choice"] = "single_choice"
    language: Literal["en", "hi", "bilingual"] = "bilingual"
    prompt: dict[str, str] = Field(min_length=1)
    options: list[QuestionOptionInput] = Field(min_length=2, max_length=8)
    correct_option_ids: list[str] = Field(min_length=1, max_length=8)
    explanation: dict[str, str] | None = None
    subject: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=120)
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @model_validator(mode="after")
    def validate_question_content(self):
        if not any(value.strip() for value in self.prompt.values()):
            raise ValueError("Question prompt cannot be empty")
        if len({item.id for item in self.options}) != len(self.options):
            raise ValueError("Option IDs must be unique")
        option_ids = {item.id for item in self.options}
        if len(set(self.correct_option_ids)) != len(self.correct_option_ids):
            raise ValueError("Correct option IDs must be unique")
        if not set(self.correct_option_ids).issubset(option_ids):
            raise ValueError("Correct option IDs must refer to an existing option")
        if self.question_type == "single_choice" and len(self.correct_option_ids) != 1:
            raise ValueError("Single-choice questions must have exactly one correct option")
        return self


from datetime import datetime
from decimal import Decimal
from pydantic import Field, model_validator

class TestQuestionInput(BaseModel):
    question_id: str
    position: int = Field(ge=1)
    marks: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    negative_marks: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)

class TestCreateInput(BaseModel):
    exam_id: str
    title: str = Field(min_length=3, max_length=180)
    description: str | None = Field(default=None, max_length=5000)
    duration_minutes: int = Field(gt=0, le=600)
    total_marks: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    negative_marking: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    is_paid: bool = False
    price_paise: int = Field(default=0, ge=0)
    attempt_limit: int | None = Field(default=None, ge=1)
    result_release_mode: Literal["immediate", "scheduled", "manual"] = "immediate"
    result_release_at: datetime | None = None
    answer_key_visible: bool = True
    explanations_visible: bool = True
    available_from: datetime | None = None
    available_until: datetime | None = None
    questions: list[TestQuestionInput] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_schedule_and_items(self):
        if self.is_paid and self.price_paise <= 0:
            raise ValueError("Paid tests must have a positive price")
        if not self.is_paid and self.price_paise != 0:
            raise ValueError("Free tests cannot have a price")
        if self.available_from and self.available_until and self.available_until <= self.available_from:
            raise ValueError("Test end must be after its start")
        if self.result_release_mode == "scheduled" and self.result_release_at is None:
            raise ValueError("Scheduled result release requires a release date and time")
        if self.result_release_mode != "scheduled" and self.result_release_at is not None:
            raise ValueError("A release date is only valid for scheduled release")
        if len({item.question_id for item in self.questions}) != len(self.questions):
            raise ValueError("A question can only appear once in a test")
        if len({item.position for item in self.questions}) != len(self.questions):
            raise ValueError("Question positions must be unique")
        if sum((item.marks for item in self.questions), Decimal("0.00")) != self.total_marks:
            raise ValueError("Question marks must add up exactly to total_marks")
        if any(item.negative_marks != self.negative_marking for item in self.questions):
            raise ValueError("Question negative marks must match the test-level negative_marking")
        return self


class ResultReleaseInput(BaseModel):
    result_release_mode: Literal["immediate", "scheduled", "manual"]
    result_release_at: datetime | None = None
    answer_key_visible: bool = True
    explanations_visible: bool = True

    @model_validator(mode="after")
    def validate_release_time(self):
        if self.result_release_mode == "scheduled" and self.result_release_at is None:
            raise ValueError("Scheduled result release requires a release date and time")
        if self.result_release_mode != "scheduled" and self.result_release_at is not None:
            raise ValueError("A release date is only valid for scheduled release")
        return self
