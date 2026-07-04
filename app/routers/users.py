from fastapi import APIRouter, Depends
from .. import schemas, models
from ..database import get_db
from sqlalchemy.orm import Session

router = APIRouter()

@router.post("/users", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    new_user = models.User(username=user.username)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user