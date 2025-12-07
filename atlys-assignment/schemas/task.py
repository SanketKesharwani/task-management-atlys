from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from models import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    """Base schema for task with common fields"""
    title: str = Field(..., min_length=1, max_length=255, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    status: Optional[TaskStatus] = Field(TaskStatus.TODO, description="Task status")
    priority: Optional[TaskPriority] = Field(TaskPriority.LOW, description="Task priority")
    due_date: Optional[datetime] = Field(None, description="Task due date")
    assignee_id: Optional[int] = Field(None, description="User ID assigned to this task")
    parent_task_id: Optional[int] = Field(None, description="Parent task ID for subtasks")
    tag_ids: Optional[List[int]] = Field(default_factory=list, description="List of tag IDs")
    depends_on_task_ids: Optional[List[int]] = Field(default_factory=list, description="List of task IDs this task depends on")
    collaborator_ids: Optional[List[int]] = Field(default_factory=list, description="List of user IDs assigned as collaborators to this task")

    @field_validator('title')
    @classmethod
    def validate_title(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()


class TaskCreate(TaskBase):
    """Schema for creating a new task"""
    pass


class TaskUpdate(BaseModel):
    """Schema for updating a task (all fields optional)"""
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    status: Optional[TaskStatus] = Field(None, description="Task status")
    priority: Optional[TaskPriority] = Field(None, description="Task priority")
    due_date: Optional[datetime] = Field(None, description="Task due date")
    assignee_id: Optional[int] = Field(None, description="User ID assigned to this task")
    parent_task_id: Optional[int] = Field(None, description="Parent task ID for subtasks")
    tag_ids: Optional[List[int]] = Field(None, description="List of tag IDs")
    depends_on_task_ids: Optional[List[int]] = Field(None, description="List of task IDs this task depends on")
    collaborator_ids: Optional[List[int]] = Field(None, description="List of user IDs assigned as collaborators to this task")

    @field_validator('title')
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and (not v or not v.strip()):
            raise ValueError("Title cannot be empty")
        return v.strip() if v else None


class TaskBulkUpdateItem(BaseModel):
    """Schema for a single task update in bulk operation"""
    id: int = Field(..., description="Task ID to update")
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    parent_task_id: Optional[int] = None

    @field_validator('title')
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and (not v or not v.strip()):
            raise ValueError("Title cannot be empty")
        return v.strip() if v else None


class TaskBulkUpdate(BaseModel):
    """Schema for bulk updating multiple tasks"""
    tasks: List[TaskBulkUpdateItem] = Field(..., min_length=1, description="List of tasks to update")

    @field_validator('tasks')
    @classmethod
    def validate_tasks(cls, v: List[TaskBulkUpdateItem]) -> List[TaskBulkUpdateItem]:
        if not v:
            raise ValueError("At least one task must be provided for bulk update")
        # Check for duplicate IDs
        task_ids = [task.id for task in v]
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("Duplicate task IDs found in bulk update")
        return v


class TagResponse(BaseModel):
    """Schema for tag response"""
    id: int
    name: str
    color: Optional[str]
    
    class Config:
        from_attributes = True


class CollaboratorResponse(BaseModel):
    """Schema for collaborator response"""
    id: int
    name: str
    email: str
    
    class Config:
        from_attributes = True


class TaskResponse(TaskBase):
    """Schema for task response"""
    id: int
    created_at: datetime
    updated_at: datetime
    assignee_name: Optional[str] = Field(None, description="Assignee name")
    tags: List[TagResponse] = Field(default_factory=list, description="Task tags")
    depends_on: List[int] = Field(default_factory=list, description="Task IDs this task depends on")
    blocks: List[int] = Field(default_factory=list, description="Task IDs that depend on this task")
    collaborators: List[CollaboratorResponse] = Field(default_factory=list, description="Users assigned as collaborators")

    class Config:
        from_attributes = True


class BulkUpdateResponse(BaseModel):
    """Schema for bulk update response"""
    updated_count: int = Field(..., description="Number of tasks successfully updated")
    failed_count: int = Field(..., description="Number of tasks that failed to update")
    failed_task_ids: List[int] = Field(default_factory=list, description="List of task IDs that failed to update")