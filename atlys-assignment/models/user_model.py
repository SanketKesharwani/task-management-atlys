from sqlalchemy import Column, Integer, String, DateTime, Table, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from models import Base
from datetime import datetime

# Association table for many-to-many relationship between tasks and users (collaborators)
# This is defined here to avoid circular imports
task_collaborators = Table(
    'task_collaborators',
    Base.metadata,
    Column('task_id', Integer, ForeignKey('tasks.id'), primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True)
)


class User(Base):
    """User model for team members with authentication"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to tasks where user is a collaborator
    collaborated_tasks = relationship(
        "Task",
        secondary=task_collaborators,
        back_populates="collaborators"
    )
    
    # Many-to-many relationship with roles
    roles = relationship(
        "Role",
        secondary="user_roles",
        back_populates="users"
    )
    
    # Relationship to refresh tokens
    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan"
    )


