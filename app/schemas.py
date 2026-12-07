from pydantic import BaseModel, Field

class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    author: str = Field(default="", max_length=180)
