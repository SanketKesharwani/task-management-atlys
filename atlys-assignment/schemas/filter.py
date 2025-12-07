from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from models import TaskStatus, TaskPriority


class DateRangeFilter(BaseModel):
    """Date range filter"""
    start: Optional[datetime] = Field(None, description="Start date (inclusive)")
    end: Optional[datetime] = Field(None, description="End date (inclusive)")


class TaskFilter(BaseModel):
    """Advanced task filter with AND/OR logic support"""
    # Status filters
    status: Optional[List[TaskStatus]] = Field(None, description="Filter by status (OR logic)")
    status_not: Optional[List[TaskStatus]] = Field(None, description="Exclude statuses (OR logic)")
    
    # Priority filters
    priority: Optional[List[TaskPriority]] = Field(None, description="Filter by priority (OR logic)")
    priority_not: Optional[List[TaskPriority]] = Field(None, description="Exclude priorities (OR logic)")
    
    # Assignee filters
    assignee_id: Optional[List[int]] = Field(None, description="Filter by assignee IDs (OR logic)")
    assignee_id_not: Optional[List[int]] = Field(None, description="Exclude assignee IDs (OR logic)")
    unassigned: Optional[bool] = Field(None, description="Filter for unassigned tasks")
    
    # Tag filters
    tag_ids: Optional[List[int]] = Field(None, description="Filter by tag IDs (OR logic - task has any of these tags)")
    tag_ids_all: Optional[List[int]] = Field(None, description="Filter by tag IDs (AND logic - task has all of these tags)")
    tag_ids_not: Optional[List[int]] = Field(None, description="Exclude tag IDs (OR logic)")
    
    # Date filters
    due_date_range: Optional[DateRangeFilter] = Field(None, description="Filter by due date range")
    due_date_before: Optional[datetime] = Field(None, description="Tasks due before this date")
    due_date_after: Optional[datetime] = Field(None, description="Tasks due after this date")
    overdue_only: Optional[bool] = Field(None, description="Show only overdue tasks (due_date < now and status != DONE)")
    
    created_date_range: Optional[DateRangeFilter] = Field(None, description="Filter by creation date range")
    updated_date_range: Optional[DateRangeFilter] = Field(None, description="Filter by update date range")
    
    # Text search
    search: Optional[str] = Field(None, description="Search in title and description")
    
    # Dependency filters
    has_dependencies: Optional[bool] = Field(None, description="Filter tasks that have dependencies")
    is_blocked_by: Optional[List[int]] = Field(None, description="Filter tasks blocked by these task IDs")
    blocks: Optional[List[int]] = Field(None, description="Filter tasks that block these task IDs")
    
    # Pagination
    skip: int = Field(0, ge=0, description="Number of records to skip")
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of records to return")
    
    # Sorting
    sort_by: Optional[Literal["created_at", "updated_at", "due_date", "priority", "status", "title"]] = Field(
        "created_at", description="Field to sort by"
    )
    sort_order: Optional[Literal["asc", "desc"]] = Field("desc", description="Sort order")
    
    # Logic operator for combining filter conditions
    logic: Literal["AND", "OR"] = Field("AND", description="Logic operator for combining filter groups")


class TaskFilterRequest(BaseModel):
    """Request schema for task filtering"""
    filters: TaskFilter = Field(..., description="Filter criteria")
    logic: Literal["AND", "OR"] = Field("AND", description="Logic operator for combining filter groups")

