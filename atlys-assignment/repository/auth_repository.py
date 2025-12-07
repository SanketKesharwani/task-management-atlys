from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timedelta
from models import User, Role, Permission, RefreshToken


class AuthRepository:
    """
    Repository layer for authentication and authorization operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    # User operations
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def create_user(self, email: str, name: str, hashed_password: str) -> User:
        """
        Create a new user.
        
        Args:
            email: User email
            name: User name
            hashed_password: Hashed password
            
        Returns:
            Created User object
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            user = User(
                email=email,
                name=name,
                hashed_password=hashed_password
            )
            self.db.add(user)
            self.db.flush()
            return user
        except SQLAlchemyError as e:
            raise e
    
    def update_user_password(self, user: User, hashed_password: str) -> User:
        """Update user password"""
        try:
            user.hashed_password = hashed_password
            user.updated_at = datetime.utcnow()
            self.db.flush()
            return user
        except SQLAlchemyError as e:
            raise e
    
    # Role operations
    def get_role_by_name(self, role_name: str) -> Optional[Role]:
        """Get role by name"""
        return self.db.query(Role).filter(Role.name == role_name).first()
    
    def get_role_by_id(self, role_id: int) -> Optional[Role]:
        """Get role by ID"""
        return self.db.query(Role).filter(Role.id == role_id).first()
    
    def create_role(self, name: str, description: Optional[str] = None) -> Role:
        """Create a new role"""
        try:
            role = Role(name=name, description=description)
            self.db.add(role)
            self.db.flush()
            return role
        except SQLAlchemyError as e:
            raise e
    
    def get_all_roles(self) -> List[Role]:
        """Get all roles"""
        return self.db.query(Role).all()
    
    def assign_role_to_user(self, user: User, role: Role) -> None:
        """Assign a role to a user"""
        try:
            if role not in user.roles:
                user.roles.append(role)
                self.db.flush()
        except SQLAlchemyError as e:
            raise e
    
    def remove_role_from_user(self, user: User, role: Role) -> None:
        """Remove a role from a user"""
        try:
            if role in user.roles:
                user.roles.remove(role)
                self.db.flush()
        except SQLAlchemyError as e:
            raise e
    
    def get_user_roles(self, user: User) -> List[Role]:
        """Get all roles for a user"""
        return user.roles
    
    def get_user_role_names(self, user: User) -> List[str]:
        """Get role names for a user"""
        return [role.name for role in user.roles]
    
    # Permission operations
    def get_permission_by_name(self, permission_name: str) -> Optional[Permission]:
        """Get permission by name"""
        return self.db.query(Permission).filter(Permission.name == permission_name).first()
    
    def create_permission(
        self, 
        name: str, 
        resource: str, 
        action: str, 
        description: Optional[str] = None
    ) -> Permission:
        """Create a new permission"""
        try:
            permission = Permission(
                name=name,
                resource=resource,
                action=action,
                description=description
            )
            self.db.add(permission)
            self.db.flush()
            return permission
        except SQLAlchemyError as e:
            raise e
    
    def assign_permission_to_role(self, role: Role, permission: Permission) -> None:
        """Assign a permission to a role"""
        try:
            if permission not in role.permissions:
                role.permissions.append(permission)
                self.db.flush()
        except SQLAlchemyError as e:
            raise e
    
    def get_role_permissions(self, role: Role) -> List[Permission]:
        """Get all permissions for a role"""
        return role.permissions
    
    def get_user_permissions(self, user: User) -> List[str]:
        """
        Get all permission names for a user (from all their roles).
        
        Args:
            user: User object
            
        Returns:
            List of permission names (format: "resource:action")
        """
        permissions = set()
        for role in user.roles:
            for perm in role.permissions:
                permissions.add(f"{perm.resource}:{perm.action}")
        return list(permissions)
    
    # Refresh token operations
    def create_refresh_token(
        self, 
        user: User, 
        token: str, 
        expires_at: datetime
    ) -> RefreshToken:
        """Create a refresh token"""
        try:
            refresh_token = RefreshToken(
                token=token,
                user_id=user.id,
                expires_at=expires_at
            )
            self.db.add(refresh_token)
            self.db.flush()
            return refresh_token
        except SQLAlchemyError as e:
            raise e
    
    def get_refresh_token(self, token: str) -> Optional[RefreshToken]:
        """Get refresh token by token string"""
        return self.db.query(RefreshToken).filter(
            RefreshToken.token == token,
            RefreshToken.is_revoked == False
        ).first()
    
    def revoke_refresh_token(self, token: RefreshToken) -> None:
        """Revoke a refresh token"""
        try:
            token.is_revoked = True
            token.revoked_at = datetime.utcnow()
            self.db.flush()
        except SQLAlchemyError as e:
            raise e
    
    def cleanup_expired_tokens(self) -> int:
        """
        Delete expired refresh tokens.
        
        Returns:
            Number of tokens deleted
        """
        try:
            now = datetime.utcnow()
            expired_tokens = self.db.query(RefreshToken).filter(
                RefreshToken.expires_at < now
            ).all()
            
            count = len(expired_tokens)
            for token in expired_tokens:
                self.db.delete(token)
            
            self.db.flush()
            return count
        except SQLAlchemyError as e:
            raise e