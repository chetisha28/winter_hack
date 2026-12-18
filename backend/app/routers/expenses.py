"""Expense routes for creating and listing group expenses in integer paise."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Expense, ExpenseSplit, GroupMember, User
from app.routers.auth import get_current_user
from app.schemas import ExpenseCreateRequest, ExpenseResponse, ExpenseSplitResponse
from app.services.settlement import require_group_member

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["Expenses"])


def _to_expense_response(expense: Expense) -> ExpenseResponse:
    return ExpenseResponse(
        id=expense.id,
        group_id=expense.group_id,
        title=expense.title,
        amount_paise=expense.amount_paise,
        paid_by_id=expense.paid_by_id,
        paid_by_name=expense.paid_by.name,
        category=expense.category,
        split_type=expense.split_type,
        created_at=expense.created_at,
        splits=[
            ExpenseSplitResponse(
                user_id=s.user_id,
                user_name=s.user.name,
                share_paise=s.share_paise,
            )
            for s in expense.splits
        ],
    )


@router.get("", response_model=list[ExpenseResponse], status_code=status.HTTP_200_OK)
def list_expenses(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ExpenseResponse]:
    require_group_member(db, group_id, current_user.id)
    expenses = (
        db.scalars(
            select(Expense)
            .options(
                joinedload(Expense.paid_by),
                joinedload(Expense.splits).joinedload(ExpenseSplit.user),
            )
            .where(Expense.group_id == group_id)
            .order_by(Expense.created_at.desc(), Expense.id.desc())
        )
        .unique()
        .all()
    )
    return [_to_expense_response(e) for e in expenses]


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(
    group_id: int,
    payload: ExpenseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseResponse:
    require_group_member(db, group_id, current_user.id)

    member_ids = set(
        db.scalars(
            select(GroupMember.user_id).where(GroupMember.group_id == group_id)
        ).all()
    )

    paid_by_id = payload.paid_by_id if payload.paid_by_id is not None else current_user.id
    if paid_by_id not in member_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payer must be a member of the group",
        )

    split_pairs: list[tuple[int, int]] = []
    if payload.split_type == "equal":
        if not payload.participant_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="participant_ids is required for equal splits",
            )
        if len(set(payload.participant_ids)) != len(payload.participant_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate participant IDs are not allowed",
            )
        if any(uid not in member_ids for uid in payload.participant_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="All participants must be members of the group",
            )

        n = len(payload.participant_ids)
        base_share = payload.amount_paise // n
        remainder = payload.amount_paise % n
        split_pairs = [
            (uid, base_share + (1 if idx < remainder else 0))
            for idx, uid in enumerate(payload.participant_ids)
        ]
    else:
        if not payload.splits:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="splits is required for custom splits",
            )
        seen_users: set[int] = set()
        total_split = 0
        for item in payload.splits:
            if item.user_id in seen_users:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Duplicate user IDs in custom splits",
                )
            if item.user_id not in member_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="All split users must be members of the group",
                )
            seen_users.add(item.user_id)
            total_split += item.share_paise
            split_pairs.append((item.user_id, item.share_paise))

        if total_split != payload.amount_paise:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Custom split shares must sum to the total expense amount",
            )

    try:
        expense = Expense(
            group_id=group_id,
            title=payload.title.strip(),
            amount_paise=payload.amount_paise,
            paid_by_id=paid_by_id,
            category=payload.category.strip().lower(),
            split_type=payload.split_type,
            created_by_id=current_user.id,
        )
        db.add(expense)
        db.flush()

        for user_id, share_paise in split_pairs:
            db.add(
                ExpenseSplit(
                    expense_id=expense.id,
                    user_id=user_id,
                    share_paise=share_paise,
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    created = db.scalar(
        select(Expense)
        .options(
            joinedload(Expense.paid_by),
            joinedload(Expense.splits).joinedload(ExpenseSplit.user),
        )
        .where(Expense.id == expense.id)
    )
    assert created is not None
    return _to_expense_response(created)
