from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import NotFound
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import Message
from app.schemas.history import Comparison, HistoryItem, SavedAnalysis
from app.services import history as svc

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=list[HistoryItem], summary="Your saved analyses, newest first")
def list_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_history(db, user)


@router.get("/compare", response_model=Comparison, summary="Score change between two of your analyses")
def compare(base: int, other: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a, b = svc.get_owned(db, user, base), svc.get_owned(db, user, other)
    if a is None or b is None:
        raise NotFound("One of those analyses was not found.")
    return svc.compare(a, b)


@router.get("/{analysis_id}", response_model=SavedAnalysis)
def get_one(analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = svc.get_owned(db, user, analysis_id)
    if a is None:
        raise NotFound("Analysis not found.")
    return svc.to_saved(a)


@router.delete("/{analysis_id}", response_model=Message)
def delete_one(analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = svc.get_owned(db, user, analysis_id)
    if a is None:
        raise NotFound("Analysis not found.")
    db.delete(a)
    db.commit()
    return Message(message="Deleted.")
