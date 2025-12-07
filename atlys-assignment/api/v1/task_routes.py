from fastapi import APIRouter, Depends, status, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from core.db import get_db
from services.task_service import TaskService
from services.auth_service import AuthService
from schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskBulkUpdate,
    TaskResponse,
    BulkUpdateResponse
)
from schemas.filter import TaskFilterRequest
from utils.auth_dependencies import (
    get_current_user,
    require_roles,
    get_auth_service
)
from models.user_model import User

router = APIRouter(prefix="/tasks", tags=["tasks"])


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    """
    Dependency injection for TaskService.
    """
    return TaskService(db)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
    auth_service: AuthService = Depends(get_auth_service)
) -> TaskResponse:
    """
    Create a new task.
    Both User and Admin roles can create tasks.
    """
    # Check if user has permission to create tasks
    if not auth_service.has_permission(current_user, "task:create"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Required permission: task:create"
        )
    return service.create_task(task_data)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service)
) -> TaskResponse:
    """
    Get a task by ID.
    """
    
    return service.get_task(task_id)


@router.get("", response_model=List[TaskResponse])
async def get_all_tasks(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service)
) -> List[TaskResponse]:
    """
    Get all tasks with optional filtering and pagination.
    """
    return service.get_all_tasks(skip=skip, limit=limit, status=status, priority=priority)


@router.put("/bulk-update", response_model=BulkUpdateResponse)
async def bulk_update_tasks(
    bulk_update_data: TaskBulkUpdate,
    current_user: User = Depends(require_roles("Admin")),
    service: TaskService = Depends(get_task_service)
) -> BulkUpdateResponse:
    """
    Only Admin role can perform bulk updates.
    """
    return service.bulk_update_tasks(bulk_update_data)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
    auth_service: AuthService = Depends(get_auth_service)
) -> TaskResponse:
    """
    Update an existing task.
    Users can only update tasks where they are the assignee or a collaborator.
    Admins can update any task.
    """
    return service.update_task(task_id, task_data, current_user, auth_service)


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
    auth_service: AuthService = Depends(get_auth_service)
) -> dict:
    """
    Delete a task.
    Users can only delete tasks where they are the assignee or a collaborator.
    Admins can delete any task.
    """
    return service.delete_task(task_id, current_user, auth_service)


@router.post("/filter", response_model=List[TaskResponse])
async def filter_tasks(
    filter_request: TaskFilterRequest,
    current_user: User = Depends(require_roles("Admin")),
    service: TaskService = Depends(get_task_service)
) -> List[TaskResponse]:
    """
    Filter tasks using advanced criteria with AND/OR logic.
    
    Only Admin role can use this endpoint.
    Supports filtering by:
    - Status (multiple with OR logic)
    - Priority (multiple with OR logic)
    - Assignee (multiple with OR logic)
    - Tags (OR or AND logic)
    - Date ranges (due_date, created_at, updated_at)
    - Text search (title and description)
    - Dependencies
    - Overdue tasks
    """
    # Set logic on filter
    filter_request.filters.logic = filter_request.logic
    return service.filter_tasks(filter_request.filters)
