import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import JSON, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
engine = create_engine(os.environ['DATABASE_URL'])

class Base(DeclarativeBase):
    pass

class Prediction(Base):
    __tablename__ = 'predictions'
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    probability: Mapped[float]
    risk: Mapped[str]
    inputs: Mapped[dict] = mapped_column(JSON)
    factors: Mapped[list] = mapped_column(JSON)

Base.metadata.create_all(engine)
