from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep
from src.database import get_connection

router = APIRouter(prefix="/admin", tags=["admin"])


def _require_admin(user: UserInDB):
    if user.tipo != "admin":
        raise HTTPException(status_code=403, detail="admin_required")


@router.get("/users")
def list_users(user: UserInDB = Depends(get_current_user_dep), limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    _require_admin(user)
    with get_connection() as conn:
        rows = conn.execute("SELECT id, email, nombre, tipo, telefono, provincia_id, created_at FROM usuarios ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    return [dict(r) for r in rows]


@router.get("/audit-log")
def list_audit_log(user: UserInDB = Depends(get_current_user_dep), limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    _require_admin(user)
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    return [dict(r) for r in rows]


@router.get("/matches/{match_id}/history")
def match_history(match_id: int, user: UserInDB = Depends(get_current_user_dep)):
    _require_admin(user)
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM match_status_history WHERE match_id = ? ORDER BY id ASC", (match_id,)).fetchall()
    return [dict(r) for r in rows]