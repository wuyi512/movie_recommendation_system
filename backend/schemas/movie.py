from typing import Optional

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Movie(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rank: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String)
    votes: Mapped[str] = mapped_column(String)
    poster_url: Mapped[str] = mapped_column(String)
    poster_local_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    video_url: Mapped[str] = mapped_column(String)
    meta_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    director: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)
    writers: Mapped[str] = mapped_column(String)
    stars: Mapped[str] = mapped_column(String)
    summary: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<Movie(id={self.id}, title={self.title})>"

