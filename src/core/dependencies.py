from fastapi import Depends
from sqlalchemy.orm import Session
from src.repository.db import get_db
from src.repository.checkin_repository import CheckInRepository
from src.core.checkin_service import CheckInService

def get_checkin_service(db: Session = Depends(get_db)) -> CheckInService:
    repo = CheckInRepository(db)
    return CheckInService(repo)