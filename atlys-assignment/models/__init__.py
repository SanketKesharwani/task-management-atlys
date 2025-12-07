from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

# Import models to make them available
from models.user_model import User, task_collaborators
from models.task_model import Task, TaskStatus, TaskPriority, Tag, task_tags, task_dependencies
from models.auth_model import Role, Permission, RefreshToken, user_roles, role_permissions

__all__ = [
    "Base", 
    "User", 
    "Task", 
    "TaskStatus", 
    "TaskPriority", 
    "task_collaborators",
    "Tag",
    "task_tags",
    "task_dependencies",
    "Role",
    "Permission",
    "RefreshToken",
    "user_roles",
    "role_permissions"
]

