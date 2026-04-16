from fastapi import Depends, HTTPException
import jwt

SECRET = "secretkey"


def get_current_user(token: str):

    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        return payload

    except:
        raise HTTPException(401, "Invalid token")


def require_hr(user=Depends(get_current_user)):
    if user["role"] != "hr":
        raise HTTPException(403, "HR only")
    return user