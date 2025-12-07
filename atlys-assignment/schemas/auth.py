from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime

# Lazy import to avoid circular dependency
_password_service = None

def _get_password_service():
    """Lazy initialization of password service to avoid circular imports"""
    global _password_service
    if _password_service is None:
        from utils.password import PasswordService
        _password_service = PasswordService()
    return _password_service


class UserRegister(BaseModel):
    """Schema for user registration"""
    email: EmailStr = Field(..., description="User email address")
    name: str = Field(..., min_length=1, max_length=255, description="User full name")
    password: str = Field(..., min_length=8, description="User password")
    role: str = Field(default="User", description="User role: 'User' or 'Admin'")
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        password_service = _get_password_service()
        is_valid, error_msg = password_service.validate_password_strength(v)
        if not is_valid:
            raise ValueError(error_msg)
        return v
    
    @field_validator('role')
    @classmethod
    def validate_role(cls, v: str) -> str:
        allowed_roles = ["User", "Admin"]
        if v not in allowed_roles:
            raise ValueError(f"Role must be one of: {', '.join(allowed_roles)}")
        return v


class UserLogin(BaseModel):
    """Schema for user login"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class TokenResponse(BaseModel):
    """Schema for token response"""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Access token expiration time in seconds")


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request"""
    refresh_token: str = Field(..., description="Refresh token")


class UserResponse(BaseModel):
    """Schema for user response"""
    id: int
    email: str
    name: str
    is_active: bool
    is_verified: bool
    roles: List[str] = Field(default_factory=list, description="User roles")
    created_at: datetime
    
    class Config:
        from_attributes = True