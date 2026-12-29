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
