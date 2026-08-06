from pydantic import BaseModel


class Tags(BaseModel):
    id: int
    name: str