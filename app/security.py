import os
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from .db import get_db
from .models import User
SECRET=os.getenv('SECRET_KEY','development-only-change-me')
ALGO='HS256'
pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
def hash_password(p): return pwd.hash(p)
def verify_password(p,h): return pwd.verify(p,h)
def make_token(uid): return jwt.encode({'sub':str(uid),'exp':datetime.now(timezone.utc)+timedelta(days=7)},SECRET,algorithm=ALGO)
def current_user(authorization: str|None=Header(default=None), db:Session=Depends(get_db)):
    if not authorization or not authorization.lower().startswith('bearer '): raise HTTPException(401,'Bearer token required')
    try: uid=int(jwt.decode(authorization.split(' ',1)[1],SECRET,algorithms=[ALGO])['sub'])
    except (JWTError,ValueError,KeyError): raise HTTPException(401,'Invalid or expired token')
    user=db.get(User,uid)
    if not user: raise HTTPException(401,'Unknown user')
    return user
