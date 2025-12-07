from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class TaskDistributionByStatus(BaseModel):
    """Task distribution by status"""
    status: str
    count: int
    percentage: float


class TaskDistributionByPriority(BaseModel):
    """Task distribution by priority"""
    priority: str
    count: int
    percentage: float


class TaskDistributionByAssignee(BaseModel):
    """Task distribution by assignee"""
    assignee_id: Optional[int]
    assignee_name: Optional[str]
    count: int
    percentage: float


class OverdueTaskInfo(BaseModel):
    """Information about an overdue task"""
    task_id: int
    title: str
    assignee_id: Optional[int]
    assignee_name: Optional[str]
    due_date: datetime
    days_overdue: int
    status: str
    priority: str


class OverdueTasksByUser(BaseModel):
    """Overdue tasks grouped by user"""
    user_id: Optional[int]
    user_name: Optional[str]
    overdue_count: int
    tasks: List[OverdueTaskInfo]


class TaskDistributionResponse(BaseModel):
    """Response for task distribution analytics"""
    total_tasks: int
    by_status: List[TaskDistributionByStatus]
    by_priority: List[TaskDistributionByPriority]
    by_assignee: List[TaskDistributionByAssignee]


class OverdueTasksResponse(BaseModel):
    """Response for overdue tasks analytics"""
    total_overdue: int
    by_user: List[OverdueTasksByUser]
    all_overdue_tasks: List[OverdueTaskInfo]


class AnalyticsResponse(BaseModel):
    """Comprehensive analytics response"""
    distribution: TaskDistributionResponse
    overdue: OverdueTasksResponse
    generated_at: datetime

