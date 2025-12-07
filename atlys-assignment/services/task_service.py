from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status
from repository import TaskRepository
from services import AuthService
from schemas import (
    TaskCreate, 
    TaskUpdate, 
    TaskBulkUpdate, 
    TaskResponse,
    BulkUpdateResponse,
    TagResponse,
    CollaboratorResponse
)
from schemas import TaskFilter
from models import Task, task_dependencies
from models import User
from utils.common import filter_none_values, validate_parent_task, handle_db_exception


class TaskService:
    """
    Service layer for task business logic.
    """
    
    def __init__(self, db: Session):
        """
        Initialize service with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = TaskRepository(db)
    
    def create_task(self, task_data: TaskCreate) -> TaskResponse:
        """
        Create a new task with business logic validation.
        
        Args:
            task_data: Task creation data
            
        Returns:
            Created task response
            
        Raises:
            HTTPException: If validation fails or database error occurs
        """
        try:
            # Extract tags, dependencies, and collaborators before creating task
            tag_ids = task_data.tag_ids if hasattr(task_data, 'tag_ids') else []
            depends_on_task_ids = task_data.depends_on_task_ids if hasattr(task_data, 'depends_on_task_ids') else []
            collaborator_ids = task_data.collaborator_ids if hasattr(task_data, 'collaborator_ids') else []
            
            # Convert Pydantic model to dict, excluding tags, dependencies, and collaborators
            task_dict = task_data.model_dump(exclude_unset=True, exclude={'tag_ids', 'depends_on_task_ids', 'collaborator_ids'})
            
            # Validate collaborators exist in a single query
            if collaborator_ids:
                collaborators = self.db.query(User).filter(User.id.in_(collaborator_ids)).all()
                found_user_ids = {user.id for user in collaborators}
                missing_user_ids = set(collaborator_ids) - found_user_ids
                if missing_user_ids:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"User(s) {', '.join(map(str, missing_user_ids))} not found"
                    )
            
            # Validate all dependencies in a single query with lock for concurrency safety
            if depends_on_task_ids:
                dep_tasks = self.repository.get_by_ids(depends_on_task_ids, for_update=True)
                found_task_ids = {task.id for task in dep_tasks}
                missing_task_ids = set(depends_on_task_ids) - found_task_ids
                if missing_task_ids:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Dependency task(s) {', '.join(map(str, missing_task_ids))} not found"
                    )
            
            # Create task
            task = self.repository.create(task_dict)
            
            # Assign tags
            if tag_ids:
                self.repository.assign_tags_to_task(task, tag_ids)
            
            # Set dependencies
            if depends_on_task_ids:
                self.repository.set_task_dependencies(task, depends_on_task_ids)
            
            # Assign collaborators
            if collaborator_ids:
                self.repository.assign_collaborators_to_task(task, collaborator_ids)
            
            # Commit transaction
            self.db.commit()
            self.db.refresh(task)
            
            return self._task_to_response(task)
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            handle_db_exception(e)
            raise
    
    def get_task(self, task_id: int) -> TaskResponse:
        """
        Get a task by ID.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task response
            
        Raises:
            HTTPException: If task not found
        """
        task = self.repository.get_by_id(task_id)
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task with ID {task_id} not found"
            )
        
        return self._task_to_response(task)
    
    def get_all_tasks(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> List[TaskResponse]:
        """
        Get all tasks with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            status: Filter by status (optional)
            priority: Filter by priority (optional)
            
        Returns:
            List of task responses
        """
        tasks = self.repository.get_all(skip=skip, limit=limit, status=status, priority=priority, user_id=user_id)
        return [self._task_to_response(task) for task in tasks]
    
    def update_task(self, task_id: int, task_data: TaskUpdate, current_user: User, auth_service: AuthService) -> TaskResponse:
        """
        Update an existing task.
        Users can only update tasks where they are the assignee.
        Admins can update any task.
        
        Args:
            task_id: Task ID to update
            task_data: Task update data
            current_user: Current authenticated user
            auth_service: AuthService instance for role checking
            
        Returns:
            Updated task response
            
        Raises:
            HTTPException: If task not found, validation fails, or access denied
        """
        try:
            # Get existing task with lock for concurrency safety
            task = self.repository.get_by_id(task_id, for_update=True)
            if not task:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task with ID {task_id} not found"
                )
            
            # Check permissions: Users can only update tasks where they are the assignee or a collaborator
            if not auth_service.has_role(current_user, "Admin"):
                is_assignee = task.assignee_id == current_user.id
                is_collaborator = any(collab.id == current_user.id for collab in (task.collaborators or []))
                
                if not (is_assignee or is_collaborator):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied. You can only update tasks assigned to you or where you are a collaborator."
                    )
            
            # Extract tags, dependencies, and collaborators
            tag_ids = None
            depends_on_task_ids = None
            collaborator_ids = None
            if hasattr(task_data, 'tag_ids') and task_data.tag_ids is not None:
                tag_ids = task_data.tag_ids
            if hasattr(task_data, 'depends_on_task_ids') and task_data.depends_on_task_ids is not None:
                depends_on_task_ids = task_data.depends_on_task_ids
            if hasattr(task_data, 'collaborator_ids') and task_data.collaborator_ids is not None:
                collaborator_ids = task_data.collaborator_ids
            
            # Validate parent task if being updated
            if task_data.parent_task_id is not None:
                validate_parent_task(self.repository, task_id, task_data.parent_task_id)
            
            # Validate collaborators exist if being updated (in a single query)
            if collaborator_ids is not None:
                collaborators = self.db.query(User).filter(User.id.in_(collaborator_ids)).all()
                found_user_ids = {user.id for user in collaborators}
                missing_user_ids = set(collaborator_ids) - found_user_ids
                if missing_user_ids:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"User(s) {', '.join(map(str, missing_user_ids))} not found"
                    )
            
            # Convert Pydantic model to dict, excluding tags, dependencies, and collaborators
            update_dict = filter_none_values(
                task_data.model_dump(exclude_unset=True, exclude={'tag_ids', 'depends_on_task_ids', 'collaborator_ids'})
            )
            
            # Validate dependencies if being updated with lock for concurrency safety
            if depends_on_task_ids is not None:
                dep_tasks = self.repository.get_by_ids(depends_on_task_ids, for_update=True)
                found_task_ids = {task.id for task in dep_tasks}
                missing_task_ids = set(depends_on_task_ids) - found_task_ids
                if missing_task_ids:
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Dependency task(s) {', '.join(map(str, missing_task_ids))} not found"
                        )
            
            # Update task fields
            if update_dict:
                updated_task = self.repository.update(task, update_dict)
            else:
                updated_task = task
            
            # Update tags if provided
            if tag_ids is not None:
                self.repository.assign_tags_to_task(updated_task, tag_ids)
            
            # Update dependencies if provided
            if depends_on_task_ids is not None:
                self.repository.set_task_dependencies(updated_task, depends_on_task_ids)
            
            # Update collaborators if provided
            if collaborator_ids is not None:
                self.repository.assign_collaborators_to_task(updated_task, collaborator_ids)
            
            # Commit transaction
            self.db.commit()
            self.db.refresh(updated_task)
            
            return self._task_to_response(updated_task)
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            handle_db_exception(e)
            raise
    
    def delete_task(self, task_id: int, current_user: User, auth_service: AuthService) -> Dict[str, Any]:
        """
        Delete a task.
        Users can only delete tasks where they are the assignee.
        Admins can delete any task.
        
        Args:
            task_id: Task ID to delete
            current_user: Current authenticated user
            auth_service: AuthService instance for role checking
            
        Returns:
            Success message
            
        Raises:
            HTTPException: If task not found or access denied
        """
        try:
            # Get existing task with lock for concurrency safety
            task = self.repository.get_by_id(task_id, for_update=True)
            if not task:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Task with ID {task_id} not found"
                )
            
            # Check permissions: Users can only delete tasks where they are the assignee or a collaborator
            if not auth_service.has_role(current_user, "Admin"):
                is_assignee = task.assignee_id == current_user.id
                is_collaborator = any(collab.id == current_user.id for collab in (task.collaborators or []))
                
                if not (is_assignee or is_collaborator):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied. You can only delete tasks assigned to you or where you are a collaborator."
                    )
            
            # Check if task has subtasks
            if task.subtasks:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete task with subtasks. Please delete or reassign subtasks first."
                )
            
            # Delete task
            self.repository.delete(task)
            
            # Commit transaction
            self.db.commit()
            
            return {"message": f"Task with ID {task_id} deleted successfully"}
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as e:
            self.db.rollback()
            handle_db_exception(e)
            raise
    
    def bulk_update_tasks(self, bulk_update_data: TaskBulkUpdate) -> BulkUpdateResponse:
        """
        Bulk update multiple tasks efficiently.
        
        Args:
            bulk_update_data: Bulk update data containing list of task updates
            
        Returns:
            Bulk update response with success/failure counts
            
        Raises:
            HTTPException: If validation fails
        """
        try:
            updates = []
            failed_task_ids = []
            
            # Collect all task IDs and check existence in a single query with lock for concurrency safety
            all_task_ids = [task_update.id for task_update in bulk_update_data.tasks]
            existing_tasks = self.repository.get_by_ids(all_task_ids, for_update=True)
            existing_task_ids = {task.id for task in existing_tasks}
            
            # Prepare updates and validate
            for task_update in bulk_update_data.tasks:
                task_id = task_update.id
                
                # Check if task exists (using pre-fetched set)
                if task_id not in existing_task_ids:
                    failed_task_ids.append(task_id)
                    continue
                
                # Validate parent task if being updated
                if task_update.parent_task_id is not None:
                    try:
                        validate_parent_task(self.repository, task_id, task_update.parent_task_id)
                    except HTTPException:
                        failed_task_ids.append(task_id)
                        continue
                
                # Prepare update dict
                update_dict = filter_none_values(task_update.model_dump(exclude_unset=True))
                update_dict['id'] = task_id
                
                if len(update_dict) > 1:  # More than just 'id'
                    updates.append(update_dict)
                else:
                    failed_task_ids.append(task_id)  # No fields to update
            
            # Perform bulk update
            if updates:
                try:
                    self.repository.bulk_update(updates)
                    self.db.commit()
                except Exception as e:
                    self.db.rollback()
                    # If bulk update fails, mark all as failed
                    failed_task_ids.extend([update['id'] for update in updates])
                    updates = []
            
            updated_count = len(updates)
            failed_count = len(failed_task_ids)
            
            return BulkUpdateResponse(
                updated_count=updated_count,
                failed_count=failed_count,
                failed_task_ids=failed_task_ids
            )
        except Exception as e:
            self.db.rollback()
            handle_db_exception(e)
            raise
    
    def filter_tasks(self, task_filter: TaskFilter) -> List[TaskResponse]:
        """
        Filter tasks using advanced criteria with AND/OR logic.
        
        Args:
            task_filter: TaskFilter object with filter criteria
            
        Returns:
            List of filtered task responses
        """
        tasks = self.repository.filter_tasks(task_filter)
        return [self._task_to_response(task) for task in tasks]
    
    def _task_to_response(self, task: Task) -> TaskResponse:
        """
        Convert a Task model instance to TaskResponse schema.
        
        Args:
            task: Task model instance
            
        Returns:
            TaskResponse object
        """
        # Get assignee name if assignee exists
        assignee_name = None
        if task.assignee:
            assignee_name = task.assignee.name
        
        # Convert tags to TagResponse
        tags = [TagResponse(id=tag.id, name=tag.name, color=tag.color) for tag in (task.tags or [])]
        
        # Convert collaborators to CollaboratorResponse
        collaborators = [
            CollaboratorResponse(id=user.id, name=user.name, email=user.email)
            for user in (task.collaborators or [])
        ]
        
        # Get depends_on task IDs
        depends_on_ids = [dep_task.id for dep_task in (task.depends_on or [])]
        
        # Get blocks task IDs (tasks that depend on this task)
        blocks_result = self.db.execute(
            select(task_dependencies.c.task_id).where(
                task_dependencies.c.depends_on_task_id == task.id
            )
        ).fetchall()
        blocks_ids = [row[0] for row in blocks_result]
        
        # Build TaskResponse
        return TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            status=task.status,
            priority=task.priority,
            due_date=task.due_date,
            assignee_id=task.assignee_id,
            parent_task_id=task.parent_task_id,
            created_at=task.created_at,
            updated_at=task.updated_at,
            assignee_name=assignee_name,
            tags=tags,
            tag_ids=[tag.id for tag in tags],
            depends_on=depends_on_ids,
            depends_on_task_ids=depends_on_ids,
            blocks=blocks_ids,
            collaborators=collaborators,
            collaborator_ids=[collab.id for collab in collaborators]
        )
