"""Dashboard summary route."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Expense, Group, GroupMember, Settlement, User
from app.routers.auth import get_current_user
from app.schemas import DashboardSummaryResponse, RecentActivityItem, UserResponse
from app.services.settlement import build_group_summary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardSummaryResponse, status_code=status.HTTP_200_OK)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummaryResponse:
    user_groups = db.scalars(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == current_user.id)
        .order_by(Group.created_at.desc())
    ).all()

    groups = [build_group_summary(db, group, current_user.id) for group in user_groups]
    group_ids = [g.id for g in groups]

    total_paid_paise = 0
    recent_activities: list[RecentActivityItem] = []

    if group_ids:
        paid_expenses = db.scalars(
            select(Expense).where(
                Expense.group_id.in_(group_ids),
                Expense.paid_by_id == current_user.id,
            )
        ).all()
        confirmed_settlements_paid = db.scalars(
            select(Settlement).where(
                Settlement.group_id.in_(group_ids),
                Settlement.from_user_id == current_user.id,
                Settlement.status == "confirmed",
            )
        ).all()
        confirmed_settlements_received = db.scalars(
            select(Settlement).where(
                Settlement.group_id.in_(group_ids),
                Settlement.to_user_id == current_user.id,
                Settlement.status == "confirmed",
            )
        ).all()
        total_paid_paise = (
            sum(e.amount_paise for e in paid_expenses)
            + sum(s.amount_paise for s in confirmed_settlements_paid)
            - sum(s.amount_paise for s in confirmed_settlements_received)
        )

        recent = db.scalars(
            select(Expense)
            .options(joinedload(Expense.group), joinedload(Expense.paid_by))
            .where(Expense.group_id.in_(group_ids))
            .order_by(Expense.created_at.desc(), Expense.id.desc())
            .limit(10)
        ).all()
        recent_activities = [
            RecentActivityItem(
                id=e.id,
                group_id=e.group_id,
                group_name=e.group.name,
                title=e.title,
                amount_paise=e.amount_paise,
                paid_by_id=e.paid_by_id,
                paid_by_name=e.paid_by.name,
                category=e.category,
                created_at=e.created_at,
            )
            for e in recent
        ]

    pending_settlements = db.scalars(
        select(Settlement).where(
            Settlement.status == "reported",
            or_(
                Settlement.from_user_id == current_user.id,
                Settlement.to_user_id == current_user.id,
            ),
        )
    ).all()

    return DashboardSummaryResponse(
        user=UserResponse.model_validate(current_user),
        active_groups_count=len(groups),
        total_paid_paise=total_paid_paise,
        net_balance_paise=sum(g.my_balance_paise for g in groups),
        pending_settlements_count=len(pending_settlements),
        groups=groups,
        recent_activities=recent_activities,
    )
