from typing import Optional, List, Dict, Any
from sqlalchemy import or_, and_, func, desc, asc
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import SQLAlchemyError
from models import Task, Tag, task_dependencies, User
from datetime import datetime
from schemas import TaskFilter


class TaskRepository:
    """
    Repository layer for task database operations.
    Implements Repository Pattern for database-agnostic operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def create(self, task_data: Dict[str, Any]) -> Task:
        """
        Create a new task.
        
        Args:
            task_data: Dictionary containing task fields
            
        Returns:
            Created Task object
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            task = Task(**task_data)
            self.db.add(task)
            self.db.flush()  # Flush to get the ID without committing
            return task
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def get_by_id(self, task_id: int, for_update: bool = False) -> Optional[Task]:
        """
        Get task by ID with relationships loaded.
        
        Args:
            task_id: Task ID
            for_update: If True, locks the row for update (pessimistic locking)
            
        Returns:
            Task object if found, None otherwise
        """
        query = self.db.query(Task).options(
            joinedload(Task.assignee),
            joinedload(Task.tags),
            joinedload(Task.depends_on),
            joinedload(Task.collaborators)
        ).filter(Task.id == task_id)
        
        if for_update:
            query = query.with_for_update()
        
        return query.first()
    
    def get_by_ids(self, task_ids: List[int], for_update: bool = False) -> List[Task]:
        """
        Get multiple tasks by IDs in a single query.
        
        Args:
            task_ids: List of task IDs
            for_update: If True, locks the rows for update (pessimistic locking)
            
        Returns:
            List of Task objects found
        """
        if not task_ids:
            return []
        query = self.db.query(Task).options(
            joinedload(Task.assignee),
            joinedload(Task.tags),
            joinedload(Task.depends_on),
            joinedload(Task.collaborators)
        ).filter(Task.id.in_(task_ids))
        
        if for_update:
            query = query.with_for_update()
        
        return query.all()
    
    def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> List[Task]:
        """
        Get all tasks with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            status: Filter by status (optional)
            priority: Filter by priority (optional)
            user_id: Filter by user ID (optional)
            
        Returns:
            List of Task objects
        """
        query = self.db.query(Task).options(
            joinedload(Task.assignee),
            joinedload(Task.tags),
            joinedload(Task.collaborators)
        )
        
        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        if user_id:
            query = query.filter(Task.assignee_id == user_id)
        
        return query.offset(skip).limit(limit).all()
    
    def filter_tasks(self, task_filter: TaskFilter) -> List[Task]:
        """
        Advanced task filtering with multiple criteria and AND/OR logic.
        
        Args:
            task_filter: TaskFilter object with filter criteria
            
        Returns:
            List of filtered Task objects
        """
        query = self.db.query(Task).options(
            joinedload(Task.assignee),
            joinedload(Task.tags),
            joinedload(Task.depends_on),
            joinedload(Task.collaborators)
        )
        
        conditions = []
        
        # Status filters
        if task_filter.status:
            conditions.append(Task.status.in_(task_filter.status))
        if task_filter.status_not:
            conditions.append(~Task.status.in_(task_filter.status_not))
        
        # Priority filters
        if task_filter.priority:
            conditions.append(Task.priority.in_(task_filter.priority))
        if task_filter.priority_not:
            conditions.append(~Task.priority.in_(task_filter.priority_not))
        
        # Assignee filters
        if task_filter.assignee_id:
            conditions.append(Task.assignee_id.in_(task_filter.assignee_id))
        if task_filter.assignee_id_not:
            conditions.append(~Task.assignee_id.in_(task_filter.assignee_id_not))
        if task_filter.unassigned is True:
            conditions.append(Task.assignee_id.is_(None))
        elif task_filter.unassigned is False:
            conditions.append(Task.assignee_id.isnot(None))
        
        # Date filters
        if task_filter.due_date_range:
            if task_filter.due_date_range.start:
                conditions.append(Task.due_date >= task_filter.due_date_range.start)
            if task_filter.due_date_range.end:
                conditions.append(Task.due_date <= task_filter.due_date_range.end)
        if task_filter.due_date_before:
            conditions.append(Task.due_date < task_filter.due_date_before)
        if task_filter.due_date_after:
            conditions.append(Task.due_date > task_filter.due_date_after)
        if task_filter.overdue_only:
            now = datetime.utcnow()
            conditions.append(Task.due_date < now)
            conditions.append(Task.status != "DONE")
        
        if task_filter.created_date_range:
            if task_filter.created_date_range.start:
                conditions.append(Task.created_at >= task_filter.created_date_range.start)
            if task_filter.created_date_range.end:
                conditions.append(Task.created_at <= task_filter.created_date_range.end)
        
        if task_filter.updated_date_range:
            if task_filter.updated_date_range.start:
                conditions.append(Task.updated_at >= task_filter.updated_date_range.start)
            if task_filter.updated_date_range.end:
                conditions.append(Task.updated_at <= task_filter.updated_date_range.end)
        
        # Text search
        if task_filter.search:
            search_term = f"%{task_filter.search}%"
            conditions.append(
                or_(
                    Task.title.ilike(search_term),
                    Task.description.ilike(search_term)
                )
            )
        
        # Dependency filters
        if task_filter.has_dependencies is True:
            conditions.append(
                Task.id.in_(
                    self.db.query(task_dependencies.c.task_id).distinct()
                )
            )
        elif task_filter.has_dependencies is False:
            conditions.append(
                ~Task.id.in_(
                    self.db.query(task_dependencies.c.task_id).distinct()
                )
            )
        
        if task_filter.is_blocked_by:
            conditions.append(
                Task.id.in_(
                    self.db.query(task_dependencies.c.task_id).filter(
                        task_dependencies.c.depends_on_task_id.in_(task_filter.is_blocked_by)
                    )
                )
            )
        
        if task_filter.blocks:
            conditions.append(
                Task.id.in_(
                    self.db.query(task_dependencies.c.depends_on_task_id).filter(
                        task_dependencies.c.task_id.in_(task_filter.blocks)
                    )
                )
            )
        
        # Tag filters (require subqueries)
        if task_filter.tag_ids:
            # Tasks that have any of these tags (OR)
            task_ids_with_tags = self.db.query(Task.id).join(
                Task.tags
            ).filter(Tag.id.in_(task_filter.tag_ids)).distinct()
            conditions.append(Task.id.in_(task_ids_with_tags))
        
        if task_filter.tag_ids_all:
            # Tasks that have all of these tags (AND)
            # Start with all tasks, then filter by each tag
            all_task_ids = None
            for tag_id in task_filter.tag_ids_all:
                task_ids_with_tag = self.db.query(Task.id).join(
                    Task.tags
                ).filter(Tag.id == tag_id).distinct()
                if all_task_ids is None:
                    all_task_ids = set([row[0] for row in task_ids_with_tag.all()])
                else:
                    all_task_ids = all_task_ids.intersection(set([row[0] for row in task_ids_with_tag.all()]))
            
            if all_task_ids is not None and len(all_task_ids) > 0:
                conditions.append(Task.id.in_(list(all_task_ids)))
        
        if task_filter.tag_ids_not:
            # Tasks that don't have any of these tags
            task_ids_with_tags = self.db.query(Task.id).join(
                Task.tags
            ).filter(Tag.id.in_(task_filter.tag_ids_not)).distinct()
            conditions.append(~Task.id.in_(task_ids_with_tags))
        
        # Apply conditions
        if conditions:
            if task_filter.logic == "OR":
                query = query.filter(or_(*conditions))
            else:  # AND
                query = query.filter(and_(*conditions))
        
        # Sorting
        sort_field = getattr(Task, task_filter.sort_by, Task.created_at)
        if task_filter.sort_order == "asc":
            query = query.order_by(asc(sort_field))
        else:
            query = query.order_by(desc(sort_field))
        
        # Pagination
        return query.offset(task_filter.skip).limit(task_filter.limit).all()
    
    def update(self, task: Task, update_data: Dict[str, Any]) -> Task:
        """
        Update an existing task.
        
        Args:
            task: Task object to update
            update_data: Dictionary containing fields to update
            
        Returns:
            Updated Task object
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            # Update only provided fields
            for key, value in update_data.items():
                setattr(task, key, value)
            
            # Update timestamp
            task.updated_at = datetime.utcnow()
            
            self.db.flush()
            return task
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def delete(self, task: Task) -> bool:
        """
        Delete a task.
        
        Args:
            task: Task object to delete
            
        Returns:
            True if successful
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            self.db.delete(task)
            self.db.flush()
            return True
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def bulk_update(self, updates: List[Dict[str, Any]]) -> List[Task]:
        """
        Bulk update multiple tasks efficiently.
        Uses bulk update operations for better performance.
        
        Args:
            updates: List of dictionaries, each containing 'id' and fields to update
            
        Returns:
            List of updated Task objects
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            updated_tasks = []
            
            # Group updates by task ID
            task_ids = [update['id'] for update in updates]
            
            # Fetch all tasks in one query with lock for concurrency safety
            tasks = self.db.query(Task).filter(Task.id.in_(task_ids)).with_for_update().all()
            task_dict = {task.id: task for task in tasks}
            
            # Apply updates
            for update in updates:
                task_id = update.get('id')
                if not task_id:
                    continue
                
                task = task_dict.get(task_id)
                
                if task:
                    # Create a copy of update dict without 'id' to avoid mutating original
                    update_fields = {k: v for k, v in update.items() if k != 'id'}
                    for key, value in update_fields.items():
                        setattr(task, key, value)
                    task.updated_at = datetime.utcnow()
                    updated_tasks.append(task)
            
            self.db.flush()
            return updated_tasks
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def exists(self, task_id: int) -> bool:
        """
        Check if a task exists.
        
        Args:
            task_id: Task ID to check
            
        Returns:
            True if task exists, False otherwise
        """
        return self.db.query(Task).filter(Task.id == task_id).first() is not None
    
    def count(self, status: Optional[str] = None, priority: Optional[str] = None) -> int:
        """
        Count tasks with optional filtering.
        
        Args:
            status: Filter by status (optional)
            priority: Filter by priority (optional)
            
        Returns:
            Total count of tasks
        """
        query = self.db.query(Task)
        
        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        
        return query.count()
    
    # Tag operations
    def get_tag_by_id(self, tag_id: int) -> Optional[Tag]:
        """Get tag by ID"""
        return self.db.query(Tag).filter(Tag.id == tag_id).first()
    
    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        """Get tag by name"""
        return self.db.query(Tag).filter(Tag.name == name).first()
    
    def create_tag(self, name: str, color: Optional[str] = None) -> Tag:
        """Create a new tag"""
        try:
            tag = Tag(name=name, color=color)
            self.db.add(tag)
            self.db.flush()
            return tag
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def get_all_tags(self) -> List[Tag]:
        """Get all tags"""
        return self.db.query(Tag).all()
    
    def assign_tags_to_task(self, task: Task, tag_ids: List[int]) -> None:
        """Assign tags to a task"""
        try:
            tags = [self.get_tag_by_id(tid) for tid in tag_ids if self.get_tag_by_id(tid)]
            task.tags = tags
            self.db.flush()
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    # Collaborator operations
    def assign_collaborators_to_task(self, task: Task, collaborator_ids: List[int]) -> None:
        """Assign collaborators (users) to a task"""
        try:
            if not collaborator_ids:
                task.collaborators = []
            else:
                users = self.db.query(User).filter(User.id.in_(collaborator_ids)).all()
                task.collaborators = users
            self.db.flush()
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    # Dependency operations
    def add_dependency(self, task_id: int, depends_on_task_id: int) -> None:
        """
        Add a dependency: task_id depends on depends_on_task_id.
        
        Args:
            task_id: Task that depends on another
            depends_on_task_id: Task that is depended upon
            
        Raises:
            SQLAlchemyError: If database operation fails
        """
        try:
            if task_id == depends_on_task_id:
                raise ValueError("Task cannot depend on itself")
            
            # Check if dependency already exists
            existing = self.db.execute(
                task_dependencies.select().where(
                    and_(
                        task_dependencies.c.task_id == task_id,
                        task_dependencies.c.depends_on_task_id == depends_on_task_id
                    )
                )
            ).first()
            
            if not existing:
                self.db.execute(
                    task_dependencies.insert().values(
                        task_id=task_id,
                        depends_on_task_id=depends_on_task_id
                    )
                )
                self.db.flush()
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def remove_dependency(self, task_id: int, depends_on_task_id: int) -> None:
        """Remove a dependency"""
        try:
            self.db.execute(
                task_dependencies.delete().where(
                    and_(
                        task_dependencies.c.task_id == task_id,
                        task_dependencies.c.depends_on_task_id == depends_on_task_id
                    )
                )
            )
            self.db.flush()
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
    
    def set_task_dependencies(self, task: Task, depends_on_task_ids: List[int]) -> None:
        """Set all dependencies for a task (replaces existing)"""
        try:
            # Clear existing dependencies
            self.db.execute(
                task_dependencies.delete().where(
                    task_dependencies.c.task_id == task.id
                )
            )
            
            # Add new dependencies
            for depends_on_id in depends_on_task_ids:
                if depends_on_id != task.id:
                    self.add_dependency(task.id, depends_on_id)
            
            self.db.flush()
        except SQLAlchemyError as e:
            self.db.rollback()
            raise e
