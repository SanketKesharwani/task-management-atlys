from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from core.db import get_db
from services.analytics_service import AnalyticsService
from schemas.analytics import (
    TaskDistributionResponse,
    OverdueTasksResponse,
)
from utils.auth_dependencies import get_current_user
from models.user_model import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    """
    Dependency injection for AnalyticsService.
    """
    return AnalyticsService(db)


@router.get("/distribution", response_model=TaskDistributionResponse)
async def get_task_distribution(
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service)
) -> TaskDistributionResponse:
    """
    Get task distribution by status, priority, and assignee.
    """
    return service.get_task_distribution()


@router.get("/overdue", response_model=OverdueTasksResponse)
async def get_overdue_tasks(
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service)
) -> OverdueTasksResponse:
    """
    Get overdue tasks grouped by user.
    """
    return service.get_overdue_tasks()