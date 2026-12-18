"""Settlement suggestion, payment reporting, and receiver confirmation routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Group, GroupMember, Settlement, User
from app.routers.auth import get_current_user
from app.schemas import (
    GroupSettlementsResponse,
    SettlementReportRequest,
    SettlementResponse,
    SettlementsOverviewResponse,
    SettlementSuggestionResponse,
)
from app.services.settlement import (
    calculate_group_balances,
    generate_settlement_suggestions,
    require_group_member,
    to_settlement_response,
)

router = APIRouter(tags=["Settlements"])


@router.get(
    "/groups/{group_id}/settlements",
    response_model=GroupSettlementsResponse,
    status_code=status.HTTP_200_OK,
)
def get_group_settlements(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupSettlementsResponse:
    group = require_group_member(db, group_id, current_user.id)
    suggestions = generate_settlement_suggestions(db, group)

    settlements = db.scalars(
        select(Settlement)
        .options(
            joinedload(Settlement.group),
            joinedload(Settlement.from_user),
            joinedload(Settlement.to_user),
        )
        .where(Settlement.group_id == group_id)
        .order_by(Settlement.created_at.desc(), Settlement.id.desc())
    ).all()

    return GroupSettlementsResponse(
        group_id=group.id,
        group_name=group.name,
        suggested_transfers=suggestions,
        settlements=[to_settlement_response(s) for s in settlements],
    )


@router.post(
    "/groups/{group_id}/settlements",
    response_model=SettlementResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_settlement(
    group_id: int,
    payload: SettlementReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettlementResponse:
    require_group_member(db, group_id, current_user.id)

    if payload.to_user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot report a settlement to yourself",
        )

    receiver_membership = db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == payload.to_user_id,
        )
    )
    if receiver_membership is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Receiver must be a member of the group",
        )

    try:
        settlement = Settlement(
            group_id=group_id,
            from_user_id=current_user.id,
            to_user_id=payload.to_user_id,
            amount_paise=payload.amount_paise,
            status="reported",
        )
        db.add(settlement)
        db.commit()
    except Exception:
        db.rollback()
        raise

    created = db.scalar(
        select(Settlement)
        .options(
            joinedload(Settlement.group),
            joinedload(Settlement.from_user),
            joinedload(Settlement.to_user),
        )
        .where(Settlement.id == settlement.id)
    )
    assert created is not None
    return to_settlement_response(created)


@router.get(
    "/settlements",
    response_model=SettlementsOverviewResponse,
    status_code=status.HTTP_200_OK,
)
def get_settlements_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettlementsOverviewResponse:
    groups = db.scalars(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == current_user.id)
    ).all()

    you_are_owed_paise = 0
    you_owe_paise = 0
    all_suggestions: list[SettlementSuggestionResponse] = []

    for group in groups:
        for bal in calculate_group_balances(db, group.id):
            if bal.user_id == current_user.id:
                if bal.net_balance_paise > 0:
                    you_are_owed_paise += bal.net_balance_paise
                elif bal.net_balance_paise < 0:
                    you_owe_paise += -bal.net_balance_paise
        all_suggestions.extend(generate_settlement_suggestions(db, group))

    settlements = db.scalars(
        select(Settlement)
        .options(
            joinedload(Settlement.group),
            joinedload(Settlement.from_user),
            joinedload(Settlement.to_user),
        )
        .where(
            or_(
                Settlement.from_user_id == current_user.id,
                Settlement.to_user_id == current_user.id,
            )
        )
        .order_by(Settlement.created_at.desc(), Settlement.id.desc())
    ).all()

    pending_count = sum(1 for s in settlements if s.status == "reported")

    return SettlementsOverviewResponse(
        you_are_owed_paise=you_are_owed_paise,
        you_owe_paise=you_owe_paise,
        pending_count=pending_count,
        suggested_transfers=all_suggestions,
        settlements=[to_settlement_response(s) for s in settlements],
    )


@router.post(
    "/settlements/{settlement_id}/confirm",
    response_model=SettlementResponse,
    status_code=status.HTTP_200_OK,
)
def confirm_settlement(
    settlement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettlementResponse:
    settlement = db.scalar(
        select(Settlement)
        .options(
            joinedload(Settlement.group),
            joinedload(Settlement.from_user),
            joinedload(Settlement.to_user),
        )
        .where(Settlement.id == settlement_id)
    )
    if settlement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Settlement not found"
        )

    require_group_member(db, settlement.group_id, current_user.id)

    if settlement.to_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the payment receiver can confirm this settlement",
        )
    if settlement.status == "confirmed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Settlement is already confirmed",
        )
    if settlement.status != "reported":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only reported settlements can be confirmed",
        )

    try:
        settlement.status = "confirmed"
        settlement.confirmed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(settlement)
    except Exception:
        db.rollback()
        raise

    return to_settlement_response(settlement)
