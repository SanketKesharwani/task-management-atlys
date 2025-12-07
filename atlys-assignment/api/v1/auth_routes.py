from fastapi import APIRouter, Depends, status
from services.auth_service import AuthService
from schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    UserResponse
)
from utils.auth_dependencies import get_auth_service, get_current_user
from models.user_model import User

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    service: AuthService = Depends(get_auth_service)
) -> UserResponse:
    """
    Register a new user.
    """
    return service.register_user(user_data)


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: UserLogin,
    service: AuthService = Depends(get_auth_service)
) -> TokenResponse:
    """
    Authenticate user and receive access & refresh tokens.
    """
    return service.login_user(login_data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service)
) -> TokenResponse:
    """
    Refresh access token using refresh token.
    """
    return service.refresh_access_token(token_data.refresh_token)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    token_data: RefreshTokenRequest,
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service)
) -> dict:
    """
    Logout user by revoking refresh token.
    """
    return service.logout_user(token_data.refresh_token)