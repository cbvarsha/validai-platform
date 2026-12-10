"""Auth / RBAC via X-User-Role and X-User-Name headers (no external IdP)."""
from fastapi import Depends, Header, HTTPException

VALID_ROLES = ("Author", "QA Reviewer", "Administrator")


class CurrentUser:
    def __init__(self, name: str, role: str):
        self.name = name
        self.role = role

    def __repr__(self) -> str:  # pragma: no cover
        return f"CurrentUser(name={self.name!r}, role={self.role!r})"


def get_current_user(
    x_user_role: str | None = Header(default=None, alias="X-User-Role"),
    x_user_name: str | None = Header(default=None, alias="X-User-Name"),
) -> CurrentUser:
    role = x_user_role or "Author"
    name = x_user_name or "demo-user"
    if role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role: {role!r}. Must be one of {VALID_ROLES}.")
    return CurrentUser(name=name, role=role)


def require_qa_or_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role not in ("QA Reviewer", "Administrator"):
        raise HTTPException(status_code=403, detail="Only QA Reviewer or Administrator may perform this action.")
    return user


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != "Administrator":
        raise HTTPException(status_code=403, detail="Only Administrator may perform this action.")
    return user
