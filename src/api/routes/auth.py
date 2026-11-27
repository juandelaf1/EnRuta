from fastapi import APIRouter, Depends, HTTPException

from src.api.auth import (
    UserCreate,
    UserInDB,
    authenticate_user,
    create_access_token,
    create_user,
)
from src.api.deps import get_current_user_dep
from src.api.models import (
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from src.api.rate_limit import rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
def register(
    data: UserRegister,
    _rl: None = Depends(rate_limit("ENRUTA_AUTH_RATE_LIMIT", "10/minute")),
):
    user = create_user(UserCreate(**data.model_dump()))
    token = create_access_token({"sub": str(user.id), "email": user.email, "tipo": user.tipo, "tv": getattr(user, "token_version", 0) or 0})
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user.id, email=user.email, nombre=user.nombre,
            tipo=user.tipo, telefono=user.telefono, provincia_id=user.provincia_id
        )
    )


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    _rl: None = Depends(rate_limit("ENRUTA_AUTH_RATE_LIMIT", "10/minute")),
):
    user = authenticate_user(data.email, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    token = create_access_token({"sub": str(user.id), "email": user.email, "tipo": user.tipo, "tv": getattr(user, "token_version", 0) or 0})
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user.id, email=user.email, nombre=user.nombre,
            tipo=user.tipo, telefono=user.telefono, provincia_id=user.provincia_id
        )
    )


@router.get("/me", response_model=UserResponse)
def me(user: UserInDB = Depends(get_current_user_dep)):
    return UserResponse(
        id=user.id, email=user.email, nombre=user.nombre,
        tipo=user.tipo, telefono=user.telefono, provincia_id=user.provincia_id
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(user: UserInDB = Depends(get_current_user_dep)):
    token = create_access_token({"sub": str(user.id), "email": user.email, "tipo": user.tipo, "tv": getattr(user, "token_version", 0) or 0})
    return TokenResponse(
        access_token=token,
        user=UserResponse(
            id=user.id, email=user.email, nombre=user.nombre,
            tipo=user.tipo, telefono=user.telefono, provincia_id=user.provincia_id
        ),
    )


@router.post("/logout")
def logout(user: UserInDB = Depends(get_current_user_dep)):
    from src.database import get_connection
    with get_connection() as conn:
        conn.execute(
            "UPDATE usuarios SET token_version = COALESCE(token_version, 0) + 1 WHERE id = ?",
            (user.id,),
        )
    return {"ok": True}
