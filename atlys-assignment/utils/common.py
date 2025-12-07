from typing import Dict, Any, Optional, TYPE_CHECKING, Callable, TypeVar
from fastapi import HTTPException, status
import time

if TYPE_CHECKING:
    from repository.task_repository import TaskRepository

T = TypeVar('T')


def filter_none_values(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Filter out None values from a dictionary.
    Useful for update operations where we only want to update provided fields.
    """
    return {k: v for k, v in data.items() if v is not None}


def validate_parent_task(repository: "TaskRepository", task_id: int, parent_task_id: Optional[int]) -> None:
    """
    Validate that parent task exists and doesn't create circular references.
    
    Args:
        repository: TaskRepository instance
        task_id: Current task ID
        parent_task_id: Parent task ID to validate
        
    Raises:
        HTTPException: If parent task doesn't exist or creates circular reference
    """
    if parent_task_id is None:
        return
    
    if parent_task_id == task_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task cannot be its own parent"
        )
    
    # Check if parent task exists using repository with lock for concurrency safety
    parent_task = repository.get_by_id(parent_task_id, for_update=True)
    if not parent_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parent task with ID {parent_task_id} not found"
        )
    
    # Check for circular reference (prevent task from being parent of its own ancestor)
    # Use lock for concurrency safety
    current_task = repository.get_by_id(task_id, for_update=True)
    if current_task:
        # Check if the parent_task_id is a descendant of current_task
        def is_descendant(parent_id: int, child_id: int) -> bool:
            """Check if child_id is a descendant of parent_id"""
            child = repository.get_by_id(child_id, for_update=True)
            if not child or not child.parent_task_id:
                return False
            if child.parent_task_id == parent_id:
                return True
            return is_descendant(parent_id, child.parent_task_id)
        
        if is_descendant(task_id, parent_task_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Circular reference detected: cannot set a descendant as parent"
            )


def handle_db_exception(e: Exception) -> None:
    """
    Handle database exceptions and convert to appropriate HTTP exceptions.
    
    Args:
        e: Exception to handle
        
    Raises:
        HTTPException: Appropriate HTTP exception based on error type
    """
    from sqlalchemy.exc import IntegrityError
    
    if isinstance(e, IntegrityError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database integrity error: Invalid data provided"
        )
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Internal server error: {str(e)}"
    )


class ConcurrencyException(Exception):
    """Exception raised when optimistic locking conflict occurs"""
    pass


def retry_on_concurrency_conflict(
    func: Callable[[], T],
    max_retries: int = 3,
    retry_delay: float = 0.1
) -> T:
    """
    Retry a function on concurrency conflicts (optimistic locking).
    
    Args:
        func: Function to retry
        max_retries: Maximum number of retry attempts
        retry_delay: Delay between retries in seconds
        
    Returns:
        Result of the function
        
    Raises:
        ConcurrencyException: If max retries exceeded
        HTTPException: If other errors occur
    """
    for attempt in range(max_retries):
        try:
            return func()
        except ConcurrencyException:
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                continue
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Operation failed due to concurrent modification. Please retry."
                )
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Operation failed due to concurrent modification. Please retry."
    )
