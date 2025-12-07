from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, 
    Enum as SQLEnum, Boolean, Table
)
from sqlalchemy.orm import relationship
from models import Base
from models.user_model import task_collaborators
from datetime import datetime
import enum

# Association table for many-to-many relationship between tasks and tags
task_tags = Table(
    'task_tags',
    Base.metadata,
    Column('task_id', Integer, ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)
)

# Association table for task dependencies (task depends on other tasks)
task_dependencies = Table(
    'task_dependencies',
    Base.metadata,
    Column('task_id', Integer, ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    Column('depends_on_task_id', Integer, ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True)
)

# Enum for task status
class TaskStatus(enum.Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    IN_REVIEW = "IN_REVIEW"
    DONE = "DONE"
    BLOCKED = "BLOCKED"

# Enum for task priority
class TaskPriority(enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class Tag(Base):
    """Tag model for task categorization"""
    __tablename__ = "tags"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    color = Column(String(7), nullable=True)  # Hex color code
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Many-to-many relationship with tasks
    tasks = relationship(
        "Task",
        secondary=task_tags,
        back_populates="tags"
    )


class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.TODO, nullable=False)
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.LOW, nullable=False)
    due_date = Column(DateTime, nullable=True)
    
    # Foreign key for assignee (user who is assigned to the task)
    assignee_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    
    # Foreign key for parent task (for subtasks)
    parent_task_id = Column(Integer, ForeignKey('tasks.id'), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Optimistic locking version field for concurrency control
    version = Column(Integer, default=0, nullable=False)
    
    # Self-referential relationship for subtasks
    parent_task = relationship(
        "Task",
        remote_side=[id],
        backref="subtasks"
    )
    
    # Relationship to assignee
    assignee = relationship(
        "User",
        foreign_keys=[assignee_id],
        backref="assigned_tasks"
    )
    
    # Many-to-many relationship with users (collaborators)
    collaborators = relationship(
        "User",
        secondary=task_collaborators,
        back_populates="collaborated_tasks"
    )
    
    # Many-to-many relationship with tags
    tags = relationship(
        "Tag",
        secondary=task_tags,
        back_populates="tasks"
    )
    
    # Task dependencies: tasks this task depends on (blocked by)
    depends_on = relationship(
        "Task",
        secondary=task_dependencies,
        primaryjoin=id == task_dependencies.c.task_id,
        secondaryjoin=id == task_dependencies.c.depends_on_task_id,
        backref="blocks"
    )