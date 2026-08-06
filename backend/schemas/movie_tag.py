from sqlalchemy import Integer

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class MovieTag(Base):
    __tablename__ = "movie_tags"

    movie_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tag_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    def __repr__(self) -> str:
        return f"<MovieTag(movie_id={self.movie_id}, tag_id={self.tag_id})>"