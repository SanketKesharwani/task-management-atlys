from typing import List
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from fastapi import HTTPException, status
from repository import AuthRepository
from schemas import (
    UserRegister,
    UserLogin,
    TokenResponse,
    UserResponse
)
from core.config import settings
from models import User
from utils import PasswordService, create_access_token, create_refresh_token, decode_token


class AuthService:
    """
    Service layer for authentication and authorization business logic.
    """
    
    def __init__(self, db: Session, password_service: PasswordService):
        """
        Initialize service with database session, repository and password service for password operations.
        
        Args:
            db: Database session
            password_service: PasswordService instance for password hashing and validation
        """
        self.db = db
        self.repository = AuthRepository(db)
        self.password_service = password_service
    
    def register_user(self, user_data: UserRegister) -> UserResponse:
        """
        Register a new user.
        
        Args:
            user_data: User registration data
            
        Returns:
            Created user response
            
        Raises:
            HTTPException: If user already exists or validation fails
        """
        try:
            # Check if user already exists
            existing_user = self.repository.get_user_by_email(user_data.email)
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User with this email already exists"
                )
            
            # Hash password
            hashed_password = self.password_service.hash_password(user_data.password)
            
            # Create user
            user = self.repository.create_user(
                email=user_data.email,
                name=user_data.name,
                hashed_password=hashed_password
            )
            
            # Assign role (from user_data, defaults to "User" if not provided)
            role_name = getattr(user_data, 'role', 'User')
            role = self.repository.get_role_by_name(role_name)
            if not role:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Role '{role_name}' does not exist in the system. Please ensure roles are initialized."
                )
            self.repository.assign_role_to_user(user, role)
            
            # Commit transaction
            self.db.commit()
            self.db.refresh(user)
            
            # Get user roles
            role_names = self.repository.get_user_role_names(user)
            
            # Create UserResponse from user model and add roles
            user_dict = {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "roles": role_names,
                "created_at": user.created_at
            }
            return UserResponse.model_validate(user_dict)
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Registration failed: {str(e)}"
            )
    
    def login_user(self, login_data: UserLogin) -> TokenResponse:
        """
        Authenticate user and generate tokens.
        
        Args:
            login_data: User login credentials
            
        Returns:
            Token response with access and refresh tokens
            
        Raises:
            HTTPException: If credentials are invalid
        """
        try:
            # Get user by email
            user = self.repository.get_user_by_email(login_data.email)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password"
                )
            
            # Check if user is active
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is inactive"
                )
            
            # Verify password
            if not self.password_service.verify_password(login_data.password, user.hashed_password):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password"
                )
            
            # Get user roles and permissions
            role_names = self.repository.get_user_role_names(user)
            permissions = self.repository.get_user_permissions(user)
            
            # Create tokens
            access_token = create_access_token(
                subject=user.id,
                roles=role_names,
                permissions=permissions if permissions else None
            )
            
            refresh_token_str = create_refresh_token(subject=user.id)
            
            # Store refresh token in database
            expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
            self.repository.create_refresh_token(
                user=user,
                token=refresh_token_str,
                expires_at=expires_at
            )
            
            # Commit transaction
            self.db.commit()
            
            return TokenResponse(
                access_token=access_token,
                refresh_token=refresh_token_str,
                token_type="bearer",
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Login failed: {str(e)}"
            )
    
    def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """
        Refresh access token using refresh token.
        Implements token rotation for security.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            New token response
            
        Raises:
            HTTPException: If refresh token is invalid or revoked
        """
        try:
            # Decode and validate refresh token
            payload = decode_token(refresh_token, token_type="refresh")
            user_id = int(payload.get("sub"))
            
            # Check if refresh token exists in database and is not revoked
            db_token = self.repository.get_refresh_token(refresh_token)
            if not db_token:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
            
            # Check if token is expired
            if db_token.expires_at < datetime.utcnow():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Refresh token has expired"
                )
            
            # Get user
            user = self.repository.get_user_by_id(user_id)
            if not user or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found or inactive"
                )
            
            # Revoke old refresh token (token rotation)
            self.repository.revoke_refresh_token(db_token)
            
            # Get user roles and permissions
            role_names = self.repository.get_user_role_names(user)
            permissions = self.repository.get_user_permissions(user)
            
            # Create new tokens
            access_token = create_access_token(
                subject=user.id,
                roles=role_names,
                permissions=permissions if permissions else None
            )
            
            new_refresh_token_str = create_refresh_token(subject=user.id)
            
            # Store new refresh token
            expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
            self.repository.create_refresh_token(
                user=user,
                token=new_refresh_token_str,
                expires_at=expires_at
            )
            
            # Commit transaction
            self.db.commit()
            
            return TokenResponse(
                access_token=access_token,
                refresh_token=new_refresh_token_str,
                token_type="bearer",
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token refresh failed: {str(e)}"
            )
    
    def logout_user(self, refresh_token: str) -> dict:
        """
        Logout user by revoking refresh token.
        
        Args:
            refresh_token: Refresh token to revoke
            
        Returns:
            Success message
        """
        try:
            db_token = self.repository.get_refresh_token(refresh_token)
            if db_token:
                self.repository.revoke_refresh_token(db_token)
                self.db.commit()
            
            return {"message": "Logged out successfully"}
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Logout failed: {str(e)}"
            )
    
    def get_current_user(self, user_id: int) -> User:
        """
        Get current user by ID.
        
        Args:
            user_id: User ID from token
            
        Returns:
            User object
            
        Raises:
            HTTPException: If user not found or inactive
        """
        user = self.repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        return user
    
    def has_role(self, user: User, role_name: str) -> bool:
        """
        Check if user has a specific role.
        
        Args:
            user: User object
            role_name: Role name to check
            
        Returns:
            True if user has the role, False otherwise
        """
        role_names = self.repository.get_user_role_names(user)
        return role_name in role_names
    
    def has_permission(self, user: User, permission: str) -> bool:
        """
        Check if user has a specific permission.
        
        Args:
            user: User object
            permission: Permission string (format: "resource:action")
            
        Returns:
            True if user has the permission, False otherwise
        """
        permissions = self.repository.get_user_permissions(user)
        return permission in permissions
    
    def has_any_role(self, user: User, role_names: List[str]) -> bool:
        """
        Check if user has any of the specified roles.
        
        Args:
            user: User object
            role_names: List of role names to check
            
        Returns:
            True if user has any of the roles, False otherwise
        """
        user_roles = self.repository.get_user_role_names(user)
        return any(role in user_roles for role in role_names)
    
    def has_any_permission(self, user: User, permissions: List[str]) -> bool:
        """
        Check if user has any of the specified permissions.
        
        Args:
            user: User object
            permissions: List of permission strings to check
            
        Returns:
            True if user has any of the permissions, False otherwise
        """
        user_permissions = self.repository.get_user_permissions(user)
        return any(perm in user_permissions for perm in permissions)
