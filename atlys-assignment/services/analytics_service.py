
from sqlalchemy.orm import Session
from datetime import datetime
from repository import AnalyticsRepository
from schemas import (
    TaskDistributionResponse,
    TaskDistributionByStatus,
    TaskDistributionByPriority,
    TaskDistributionByAssignee,
    OverdueTasksResponse,
    OverdueTasksByUser,
    OverdueTaskInfo,
)


class AnalyticsService:
    """
    Service layer for analytics and reporting.
    """
    
    def __init__(self, db: Session):
        """
        Initialize service with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = AnalyticsRepository(db)
    
    def get_task_distribution(self) -> TaskDistributionResponse:
        """
        Get task distribution by status, priority, and assignee.
        
        Returns:
            TaskDistributionResponse with distribution data
        """
        total_tasks = self.repository.get_total_task_count()
        
        # Distribution by status
        status_dist = self.repository.get_task_distribution_by_status()
        by_status = [
            TaskDistributionByStatus(
                status=status,
                count=count,
                percentage=round((count / total_tasks * 100) if total_tasks > 0 else 0, 2)
            )
            for status, count in status_dist
        ]
        
        # Distribution by priority
        priority_dist = self.repository.get_task_distribution_by_priority()
        by_priority = [
            TaskDistributionByPriority(
                priority=priority,
                count=count,
                percentage=round((count / total_tasks * 100) if total_tasks > 0 else 0, 2)
            )
            for priority, count in priority_dist
        ]
        
        # Distribution by assignee
        assignee_dist = self.repository.get_task_distribution_by_assignee()
        by_assignee = [
            TaskDistributionByAssignee(
                assignee_id=assignee_id,
                assignee_name=assignee_name or "Unassigned",
                count=count,
                percentage=round((count / total_tasks * 100) if total_tasks > 0 else 0, 2)
            )
            for assignee_id, assignee_name, count in assignee_dist
        ]
        
        return TaskDistributionResponse(
            total_tasks=total_tasks,
            by_status=by_status,
            by_priority=by_priority,
            by_assignee=by_assignee
        )
    
    def get_overdue_tasks(self) -> OverdueTasksResponse:
        """
        Get overdue tasks grouped by user.
        
        Returns:
            OverdueTasksResponse with overdue tasks data
        """
        now = datetime.utcnow()
        overdue_tasks = self.repository.get_overdue_tasks()
        
        # Convert to OverdueTaskInfo
        all_overdue = []
        for task in overdue_tasks:
            days_overdue = (now - task.due_date).days if task.due_date else 0
            all_overdue.append(
                OverdueTaskInfo(
                    task_id=task.id,
                    title=task.title,
                    assignee_id=task.assignee_id,
                    assignee_name=task.assignee.name if task.assignee else None,
                    due_date=task.due_date,
                    days_overdue=days_overdue,
                    status=task.status.value,
                    priority=task.priority.value
                )
            )
        
        # Group by user
        grouped_by_user = self.repository.get_overdue_tasks_by_user()
        by_user = []
        
        for assignee_id, tasks in grouped_by_user.items():
            user_tasks = []
            for task in tasks:
                days_overdue = (now - task.due_date).days if task.due_date else 0
                user_tasks.append(
                    OverdueTaskInfo(
                        task_id=task.id,
                        title=task.title,
                        assignee_id=task.assignee_id,
                        assignee_name=task.assignee.name if task.assignee else None,
                        due_date=task.due_date,
                        days_overdue=days_overdue,
                        status=task.status.value,
                        priority=task.priority.value
                    )
                )
            
            by_user.append(
                OverdueTasksByUser(
                    user_id=assignee_id,
                    user_name=tasks[0].assignee.name if tasks and tasks[0].assignee else "Unassigned",
                    overdue_count=len(tasks),
                    tasks=user_tasks
                )
            )
        
        # Sort by overdue count (descending)
        by_user.sort(key=lambda x: x.overdue_count, reverse=True)
        
        return OverdueTasksResponse(
            total_overdue=len(all_overdue),
            by_user=by_user,
            all_overdue_tasks=sorted(all_overdue, key=lambda x: x.days_overdue, reverse=True)
        )
