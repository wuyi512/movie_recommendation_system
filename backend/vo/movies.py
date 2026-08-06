from pydantic import BaseModel
from .tags import Tags


class Movies(BaseModel):
    id: int
    title: str
    director: str
    actor: str
    img_url: str
    tags: list[Tags]