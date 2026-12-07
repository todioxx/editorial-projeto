from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    author: str = Field(default="", max_length=180)


class BookMetadata(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    author: str = Field(min_length=1, max_length=180)
    subtitle: str = Field(default="", max_length=240)
    year: str = Field(default="", max_length=20)
    preface: str = Field(default="", max_length=100000)
    genre: str = Field(default="", max_length=240)
    edition_note: str = Field(default="", max_length=4000)
    audience: str = Field(default="", max_length=500)
    organization: str = Field(default="Projeto Editorial", max_length=180)
    edition_date: str = Field(default="", max_length=40)
