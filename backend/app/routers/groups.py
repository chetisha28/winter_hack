"""Group, group-member, and group-balance routes."""

import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Expense, ExpenseSplit, Group, GroupMember, Settlement, User
from app.services.otp import (
    send_group_invite_email,
    send_pending_invite_email,
    store_invite,
)
from app.routers.auth import get_current_user
from app.schemas import (
    ActionMessageResponse,
    ExpenseResponse,
    ExpenseSplitResponse,
    GroupBalancesResponse,
    GroupCreateRequest,
    GroupDetailResponse,
    GroupMemberAddRequest,
    GroupMemberResponse,
    GroupSummaryResponse,
)
from app.services.settlement import (
    build_group_summary,
    calculate_group_balances,
    require_group_member,
)

router = APIRouter(prefix="/groups", tags=["Groups"])


@router.post("", response_model=GroupSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupSummaryResponse:
    group = Group(
        name=payload.name.strip(),
        cover_image=payload.cover_image,
        created_by_id=current_user.id,
    )
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=current_user.id))
    db.commit()
    db.refresh(group)
    return build_group_summary(db, group, current_user.id)


@router.get("", response_model=list[GroupSummaryResponse], status_code=status.HTTP_200_OK)
def list_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[GroupSummaryResponse]:
    groups = db.scalars(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == current_user.id)
        .order_by(Group.created_at.desc())
    ).all()
    return [build_group_summary(db, group, current_user.id) for group in groups]


@router.get(
    "/{group_id}", response_model=GroupDetailResponse, status_code=status.HTTP_200_OK
)
def get_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupDetailResponse:
    group = require_group_member(db, group_id, current_user.id)
    summary = build_group_summary(db, group, current_user.id)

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

    expense_items = [
        ExpenseResponse(
            id=exp.id,
            group_id=exp.group_id,
            title=exp.title,
            amount_paise=exp.amount_paise,
            paid_by_id=exp.paid_by_id,
            paid_by_name=exp.paid_by.name,
            category=exp.category,
            split_type=exp.split_type,
            created_at=exp.created_at,
            splits=[
                ExpenseSplitResponse(
                    user_id=s.user_id,
                    user_name=s.user.name,
                    share_paise=s.share_paise,
                )
                for s in exp.splits
            ],
        )
        for exp in expenses
    ]

    return GroupDetailResponse(**summary.model_dump(), expenses=expense_items)


@router.post(
    "/{group_id}/members",
    response_model=GroupMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    group_id: int,
    payload: GroupMemberAddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupMemberResponse:
    require_group_member(db, group_id, current_user.id)

    target_user = db.scalar(
        select(User).where(User.email == payload.email.lower().strip())
    )
    if target_user is None:
        invite_email = payload.email.lower().strip()
        token = secrets.token_urlsafe(24)
        store_invite(token, group_id, invite_email)
        group = db.scalar(select(Group).where(Group.id == group_id))
        group_name = group.name if group else "a group"
        qs = urlencode({"mode": "signup", "email": invite_email, "invite": token})
        import os
        frontend_url = os.getenv("FRONTEND_URL", "https://winter-hack-eight.vercel.app").rstrip("/")
        invite_link = f"{frontend_url}/login?{qs}"
        try:
            send_pending_invite_email(
                invite_email, current_user.name, group_name, invite_link
            )
        except Exception:
            pass
        return {
            "id": 0,
            "user_id": 0,
            "name": invite_email.split("@")[0],
            "email": invite_email,
            "avatar_url": None,
            "joined_at": current_user.created_at,
        }

    existing = db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == target_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this group",
        )

    membership = GroupMember(group_id=group_id, user_id=target_user.id)
    db.add(membership)
    db.commit()
    db.refresh(membership)

    try:
        group = db.scalar(select(Group).where(Group.id == group_id))
        group_name = group.name if group else "a group"
        send_group_invite_email(
            target_user.email,
            target_user.name,
            current_user.name,
            group_name,
        )
    except Exception:
        pass

    return GroupMemberResponse(
        id=target_user.id,
        name=target_user.name,
        email=target_user.email,
        avatar_url=target_user.avatar_url,
        joined_at=membership.joined_at,
    )


@router.get(
    "/{group_id}/members",
    response_model=list[GroupMemberResponse],
    status_code=status.HTTP_200_OK,
)
def list_members(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[GroupMemberResponse]:
    require_group_member(db, group_id, current_user.id)
    memberships = db.scalars(
        select(GroupMember)
        .options(joinedload(GroupMember.user))
        .where(GroupMember.group_id == group_id)
        .order_by(GroupMember.joined_at.asc())
    ).all()

    return [
        GroupMemberResponse(
            id=m.user.id,
            name=m.user.name,
            email=m.user.email,
            avatar_url=m.user.avatar_url,
            joined_at=m.joined_at,
        )
        for m in memberships
    ]


@router.get(
    "/{group_id}/balances",
    response_model=GroupBalancesResponse,
    status_code=status.HTTP_200_OK,
)
def get_balances(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupBalancesResponse:
    group = require_group_member(db, group_id, current_user.id)
    balances = calculate_group_balances(db, group.id)
    return GroupBalancesResponse(
        group_id=group.id,
        group_name=group.name,
        balances=balances,
    )


def _format_paise(paise: int) -> str:
    rupees = abs(paise) / 100
    if rupees.is_integer():
        return f"₹{int(rupees):,}"
    return f"₹{rupees:,.2f}"


def _ensure_dues_cleared(
    db: Session, group_id: int, user_id: int, *, self_leave: bool
) -> None:
    balances = calculate_group_balances(db, group_id)
    user_balance = next((b for b in balances if b.user_id == user_id), None)
    if user_balance is not None and user_balance.net_balance_paise != 0:
        amount_str = _format_paise(user_balance.net_balance_paise)
        if self_leave:
            if user_balance.net_balance_paise < 0:
                detail = (
                    f"Please clear your pending dues first (you owe {amount_str}) "
                    "before leaving the group."
                )
            else:
                detail = (
                    f"Please clear your remaining balance first (you are owed {amount_str}) "
                    "before leaving the group."
                )
        else:
            detail = (
                f"Cannot remove this member until their group dues are cleared "
                f"(outstanding balance: {amount_str})."
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    pending_settlement = db.scalar(
        select(Settlement).where(
            Settlement.group_id == group_id,
            Settlement.status == "reported",
            or_(
                Settlement.from_user_id == user_id,
                Settlement.to_user_id == user_id,
            ),
        )
    )
    if pending_settlement is not None:
        detail = (
            "Please wait for your reported settlement to be confirmed before leaving the group."
            if self_leave
            else "Cannot remove this member while they have an unconfirmed settlement in the group."
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


@router.post(
    "/{group_id}/leave",
    response_model=ActionMessageResponse,
    status_code=status.HTTP_200_OK,
)
def leave_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActionMessageResponse:
    group = require_group_member(db, group_id, current_user.id)
    _ensure_dues_cleared(db, group_id, current_user.id, self_leave=True)

    membership = db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == current_user.id,
        )
    )
    remaining_members = db.scalars(
        select(GroupMember)
        .where(
            GroupMember.group_id == group_id,
            GroupMember.user_id != current_user.id,
        )
        .order_by(GroupMember.joined_at.asc())
    ).all()

    if not remaining_members:
        db.delete(group)
        db.commit()
        return ActionMessageResponse(message="Left and deleted the empty group")

    if group.created_by_id == current_user.id:
        group.created_by_id = remaining_members[0].user_id

    if membership is not None:
        db.delete(membership)
    db.commit()
    return ActionMessageResponse(message="You have left the group")


@router.delete(
    "/{group_id}/members/{member_id}",
    response_model=ActionMessageResponse,
    status_code=status.HTTP_200_OK,
)
def remove_member(
    group_id: int,
    member_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActionMessageResponse:
    group = require_group_member(db, group_id, current_user.id)

    if group.created_by_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the group admin can remove members",
        )

    if member_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin cannot remove themselves; use leave group instead",
        )

    target_membership = db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == member_id,
        )
    )
    if target_membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User is not a member of this group",
        )

    _ensure_dues_cleared(db, group_id, member_id, self_leave=False)

    db.delete(target_membership)
    db.commit()
    return ActionMessageResponse(message="Member removed from the group")
