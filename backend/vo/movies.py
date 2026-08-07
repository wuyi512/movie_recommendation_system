from typing import Optional

from pydantic import BaseModel, Field
from .tags import Tags


class Movies(BaseModel):
    id: int
    title: str
    director: str
    actor: str
    img_path: Optional[str]
    tags: Optional[list[Tags]] = []
    description: Optional[str] = None
    summary: Optional[str] = None
