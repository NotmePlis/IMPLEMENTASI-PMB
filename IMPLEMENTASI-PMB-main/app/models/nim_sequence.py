from sqlalchemy import Column, Integer, String, CheckConstraint
from app.database import Base


class NIMSequence(Base):
    __tablename__ = "nim_sequence"
    prefix = Column(String(7), primary_key=True)
    last_number = Column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("last_number BETWEEN 0 AND 9999", name="ck_sequence_range"),)
