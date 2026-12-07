from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    author: str = Field(default="", max_length=180)


class BookMetadata(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    author: str = Field(default="", max_length=180)
    subtitle: str = Field(default="", max_length=240)
    year: str = Field(default="", max_length=20)
    preface: str = Field(default="", max_length=100000)
    genre: str = Field(default="", max_length=240)
    edition_note: str = Field(default="", max_length=4000)
    audience: str = Field(default="", max_length=500)
    organization: str = Field(default="", max_length=180)
    edition_date: str = Field(default="", max_length=40)


class StructureSection(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    kind: str = Field(default="chapter", max_length=32)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(ge=0)
    confidence: float = Field(default=1.0, ge=0, le=1)
    origin: str = Field(default="manual", max_length=20)
    confirmed: bool = True
    line_number: int = Field(default=0, ge=0)


class StructureUpdate(BaseModel):
    sections: list[StructureSection] = Field(default_factory=list)


class EditorContentUpdate(BaseModel):
    text: str = Field(max_length=2000000)
