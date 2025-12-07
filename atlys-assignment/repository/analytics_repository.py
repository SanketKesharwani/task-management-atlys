from typing import List, Dict, Tuple, Optional
from sqlalchemy import func, and_, case
from sqlalchemy.orm import Session, joinedload
from datetime import datetime
from models import Task, TaskStatus, TaskPriority, User


class AnalyticsRepository:
    """
    Repository for analytics and reporting operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def get_task_distribution_by_status(self) -> List[Tuple[str, int]]:
        """
        Get task distribution by status.
        
        Returns:
            List of tuples (status, count)
        """
        results = self.db.query(
            Task.status,
            func.count(Task.id).label('count')
        ).group_by(Task.status).all()
        
        return [(str(status), count) for status, count in results]
    
    def get_task_distribution_by_priority(self) -> List[Tuple[str, int]]:
        """
        Get task distribution by priority.
        
        Returns:
            List of tuples (priority, count)
        """
        results = self.db.query(
            Task.priority,
            func.count(Task.id).label('count')
        ).group_by(Task.priority).all()
        
        return [(str(priority), count) for priority, count in results]
    
    def get_task_distribution_by_assignee(self) -> List[Tuple[Optional[int], Optional[str], int]]:
        """
        Get task distribution by assignee.
        
        Returns:
            List of tuples (assignee_id, assignee_name, count)
        """
        results = self.db.query(
            Task.assignee_id,
            User.name,
            func.count(Task.id).label('count')
        ).outerjoin(
            User, Task.assignee_id == User.id
        ).group_by(
            Task.assignee_id, User.name
        ).all()
        
        return [(assignee_id, name, count) for assignee_id, name, count in results]
    
    def get_overdue_tasks(self) -> List[Task]:
        """
        Get all overdue tasks (due_date < now and status != DONE).
        
        Returns:
            List of overdue Task objects
        """
        now = datetime.utcnow()
        return self.db.query(Task).options(
            joinedload(Task.assignee)
        ).filter(
            and_(
                Task.due_date.isnot(None),
                Task.due_date < now,
                Task.status != TaskStatus.DONE
            )
        ).all()
    
    def get_overdue_tasks_by_user(self) -> Dict[Optional[int], List[Task]]:
        """
        Get overdue tasks grouped by assignee.
        
        Returns:
            Dictionary mapping assignee_id to list of overdue tasks
        """
        overdue_tasks = self.get_overdue_tasks()
        
        grouped = {}
        for task in overdue_tasks:
            assignee_id = task.assignee_id
            if assignee_id not in grouped:
                grouped[assignee_id] = []
            grouped[assignee_id].append(task)
        
        return grouped
    
    def get_total_task_count(self) -> int:
        """Get total number of tasks"""
        return self.db.query(func.count(Task.id)).scalar()
    
    def get_tasks_by_status(self, status: TaskStatus) -> int:
        """Get count of tasks with specific status"""
        return self.db.query(func.count(Task.id)).filter(Task.status == status).scalar()
    
    def get_tasks_by_priority(self, priority: TaskPriority) -> int:
        """Get count of tasks with specific priority"""
        return self.db.query(func.count(Task.id)).filter(Task.priority == priority).scalar()

