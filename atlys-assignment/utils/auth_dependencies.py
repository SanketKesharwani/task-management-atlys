from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from core.db import get_db
from models import User
# Lazy imports to avoid circular dependencies
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from services import AuthService
    from utils.password import PasswordService

# HTTP Bearer token security scheme
security = HTTPBearer()


def get_password_service():
    """
    Dependency to get PasswordService instance.
    """
    from utils.password import PasswordService
    return PasswordService()


def get_auth_service(
    db: Session = Depends(get_db),
    password_service = Depends(get_password_service)
):
    """
    Dependency to get AuthService instance.
    """
    from services import AuthService
    return AuthService(db, password_service)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service = Depends(get_auth_service)
) -> User:
    """
    Dependency to get current authenticated user from JWT token.
    """
    from utils.jwt import decode_token
    token = credentials.credentials
    try:
        # Decode and validate token
        payload = decode_token(token, token_type="access")
        user_id = int(payload.get("sub"))
        
        # Get user
        user = auth_service.get_current_user(user_id)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}"
        )


def require_roles(*required_roles: str):
    """
    Dependency factory to require specific roles.
    
    Usage:
        @router.get("/admin")
        async def admin_route(user: User = Depends(require_roles("Admin"))):
            ...
    
    Args:
        *required_roles: Variable number of role names
        
    Returns:
        Dependency function
    """
    def role_checker(
        current_user: User = Depends(get_current_user),
        auth_service = Depends(get_auth_service)
    ) -> User:
        """
        Check if user has any of the required roles.
        
        Raises:
            HTTPException: If user doesn't have required roles
        """
        if not auth_service.has_any_role(current_user, list(required_roles)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(required_roles)}"
            )
        return current_user
    
    return role_checker


def require_permission(permission: str):
    """
    Dependency factory to require specific permission.
    
    Usage:
        @router.put("/tasks/{id}")
        async def update_task(
            id: int,
            user: User = Depends(require_permission("task:update"))
        ):
            ...
    
    Args:
        permission: Permission string (format: "resource:action")
        
    Returns:
        Dependency function
    """
    def permission_checker(
        current_user: User = Depends(get_current_user),
        auth_service = Depends(get_auth_service)
    ) -> User:
        """
        Check if user has the required permission.
        
        Raises:
            HTTPException: If user doesn't have required permission
        """
        if not auth_service.has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required permission: {permission}"
            )
        return current_user
    
    return permission_checker