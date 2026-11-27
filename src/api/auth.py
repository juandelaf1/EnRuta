import os
from datetime import UTC, datetime, timedelta

import bcrypt
from fastapi import HTTPException
from jose import JWTError, jwt
from pydantic import BaseModel

from src.database import get_connection

SECRET_KEY = os.getenv("ENRUTA_SECRET_KEY", "enruta-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = int(os.getenv("ENRUTA_ACCESS_TOKEN_EXPIRE_DAYS", "30"))


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: str
    password: str
    nombre: str
    telefono: str | None = ""
    provincia_id: int = 0
    tipo: str = "transportista"  # transportista | productor | ambos

ALLOWED_USER_TIPOS = {"transportista", "productor", "ambos", "admin"}


class UserOut(BaseModel):
    id: int
    email: str
    nombre: str
    tipo: str
    telefono: str
    provincia_id: int
    token_version: int = 0


class UserInDB(UserOut):
    password_hash: str


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(UTC) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    to_encode.setdefault("tv", 0)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def get_user_by_email(email: str) -> UserInDB | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, nombre, tipo, telefono, provincia_id, token_version, password_hash FROM usuarios WHERE email = ?",
            (email,),
        ).fetchone()
    if row:
        return UserInDB(**dict(row))
    return None


def get_user_by_id(user_id: int) -> UserInDB | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, email, nombre, tipo, telefono, provincia_id, token_version, password_hash FROM usuarios WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row:
        return UserInDB(**dict(row))
    return None


def create_user(data: UserCreate) -> UserInDB:
    if data.tipo not in {"transportista", "productor", "ambos"}:
        raise HTTPException(status_code=400, detail="Tipo de usuario inválido")
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM usuarios WHERE email = ?", (data.email,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email ya registrado")
        conn.execute(
            "INSERT INTO usuarios (email, password_hash, nombre, telefono, provincia_id, tipo) VALUES (?, ?, ?, ?, ?, ?)",
            (data.email, hash_password(data.password), data.nombre, data.telefono, data.provincia_id, data.tipo),
        )
    user = get_user_by_email(data.email)
    if not user:
        raise HTTPException(status_code=500, detail="Error creando usuario")
    return user


def authenticate_user(email: str, password: str) -> UserInDB | None:
    user = get_user_by_email(email)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def get_current_user(token: str) -> UserInDB | None:
    payload = decode_token(token)
    if payload is None:
        return None
    user_id = payload.get("sub")
    if user_id is None:
        return None
    user = get_user_by_id(int(user_id))
    if user is None:
        return None
    token_tv = int(payload.get("tv", 0))
    if token_tv != int(getattr(user, "token_version", 0) or 0):
        return None
    return user
