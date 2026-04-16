from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
import jwt
import datetime

from database import SessionLocal
from model import User   # your SQLAlchemy model

router = APIRouter()

SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(data: LoginRequest):

    db: Session = SessionLocal()

    user = (
        db.query(User)
        .filter(User.username == data.username)
        .first()
    )

    db.close()

    if not user or user.password != data.password:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    token = jwt.encode(
        {
            "username": user.username,
            "role": user.role,
            "exp": datetime.datetime.utcnow()
            + datetime.timedelta(hours=8),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    return {
        "access_token": token,
        "role": user.role,
        "username": user.username
    }