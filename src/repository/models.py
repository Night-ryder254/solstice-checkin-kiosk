from sqlalchemy import Column, String, DateTime, Enum as SQLEnum
from src.repository.db import Base
import enum

class CheckInStatus(str, enum.Enum):
    PENDING = "pending"
    CHECKED_IN = "checked_in"

class CheckIn(Base):
    __tablename__ = "check_ins"

    attendee_id = Column(String, primary_key=True, index=True)
    status = Column(SQLEnum(CheckInStatus), nullable=False, default=CheckInStatus.PENDING)
    print_job_id = Column(String, nullable=True, index=True)
    updated_at = Column(DateTime, nullable=False)

class ProcessedPrintJob(Base):
    __tablename__ = "processed_print_jobs"

    print_job_id = Column(String, primary_key=True, index=True)
    processed_at = Column(DateTime, nullable=False)