import os
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

engine = create_engine(
    os.getenv("DATABASE_URL", "postgresql+psycopg://bam:bam_local@localhost:5438/bam"),
    pool_pre_ping=True,
)
Session = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


class Record(Base):
    __tablename__ = "records"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    kind: Mapped[str] = mapped_column(String, index=True)
    data: Mapped[dict] = mapped_column(JSON)
    created: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


def save(id, kind, data):
    with Session.begin() as s:
        s.merge(Record(id=id, kind=kind, data=data))


def get(id):
    with Session() as s:
        row = s.get(Record, id)
        return row.data if row else None


def listing(kind):
    with Session() as s:
        return [
            {**r.data, "id": r.id}
            for r in s.query(Record).filter_by(kind=kind).order_by(Record.created.desc())
        ]
