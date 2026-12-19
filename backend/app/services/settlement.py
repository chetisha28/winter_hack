"""Balance calculation, settlement suggestion, and group authorization logic."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Expense, Group, GroupMember, Settlement
from app.schemas import (
    GroupMemberResponse,
    GroupSummaryResponse,
    MemberBalanceResponse,
    SettlementResponse,
    SettlementSuggestionResponse,
)


def require_group_member(db: Session, group_id: int, user_id: int) -> Group:
    """Verify the group exists and the given user is a member."""
    group = db.get(Group, group_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Group not found"
        )

    membership = db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this group",
        )
    return group


def calculate_group_balances(db: Session, group_id: int) -> list[MemberBalanceResponse]:
    """Calculate each member's paid, owed, and net balance in integer paise."""
    memberships = db.scalars(
        select(GroupMember)
        .options(joinedload(GroupMember.user))
        .where(GroupMember.group_id == group_id)
        .order_by(GroupMember.joined_at.asc())
    ).all()

    paid_by_user: dict[int, int] = {m.user_id: 0 for m in memberships}
    owed_by_user: dict[int, int] = {m.user_id: 0 for m in memberships}
    confirmed_paid: dict[int, int] = {m.user_id: 0 for m in memberships}
    confirmed_received: dict[int, int] = {m.user_id: 0 for m in memberships}

    expenses = (
        db.scalars(
            select(Expense)
            .options(joinedload(Expense.splits))
            .where(Expense.group_id == group_id)
        )
        .unique()
        .all()
    )

    for expense in expenses:
        if expense.paid_by_id in paid_by_user:
            paid_by_user[expense.paid_by_id] += expense.amount_paise
        for split in expense.splits:
            if split.user_id in owed_by_user:
                owed_by_user[split.user_id] += split.share_paise

    confirmed_settlements = db.scalars(
        select(Settlement).where(
            Settlement.group_id == group_id,
            Settlement.status == "confirmed",
        )
    ).all()

    for settlement in confirmed_settlements:
        if settlement.from_user_id in confirmed_paid:
            confirmed_paid[settlement.from_user_id] += settlement.amount_paise
        if settlement.to_user_id in confirmed_received:
            confirmed_received[settlement.to_user_id] += settlement.amount_paise

    balances: list[MemberBalanceResponse] = []
    for membership in memberships:
        user = membership.user
        paid = paid_by_user[user.id]
        owed = owed_by_user[user.id]
        net = paid - owed + confirmed_paid[user.id] - confirmed_received[user.id]
        balances.append(
            MemberBalanceResponse(
                user_id=user.id,
                name=user.name,
                email=user.email,
                avatar_url=user.avatar_url,
                paid_paise=paid,
                owed_paise=owed,
                net_balance_paise=net,
            )
        )
    return balances


def generate_settlement_suggestions(
    db: Session, group: Group
) -> list[SettlementSuggestionResponse]:
    """Generate minimal transfers to settle outstanding group balances."""
    balances = calculate_group_balances(db, group.id)

    creditors: list[tuple[MemberBalanceResponse, int]] = []
    debtors: list[tuple[MemberBalanceResponse, int]] = []

    for bal in balances:
        if bal.net_balance_paise > 0:
            creditors.append((bal, bal.net_balance_paise))
        elif bal.net_balance_paise < 0:
            debtors.append((bal, -bal.net_balance_paise))

    creditors.sort(key=lambda item: item[1], reverse=True)
    debtors.sort(key=lambda item: item[1], reverse=True)

    suggestions: list[SettlementSuggestionResponse] = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor_bal, debt_left = debtors[i]
        creditor_bal, credit_left = creditors[j]
        transfer = min(debt_left, credit_left)

        suggestions.append(
            SettlementSuggestionResponse(
                group_id=group.id,
                group_name=group.name,
                from_user_id=debtor_bal.user_id,
                from_user_name=debtor_bal.name,
                from_user_avatar=debtor_bal.avatar_url,
                to_user_id=creditor_bal.user_id,
                to_user_name=creditor_bal.name,
                to_user_avatar=creditor_bal.avatar_url,
                amount_paise=transfer,
            )
        )

        debt_left -= transfer
        credit_left -= transfer
        debtors[i] = (debtor_bal, debt_left)
        creditors[j] = (creditor_bal, credit_left)

        if debt_left == 0:
            i += 1
        if credit_left == 0:
            j += 1

    return suggestions


def build_group_summary(
    db: Session, group: Group, current_user_id: int
) -> GroupSummaryResponse:
    """Build a group summary with member count, expense totals, and user's balance."""
    memberships = db.scalars(
        select(GroupMember)
        .options(joinedload(GroupMember.user))
        .where(GroupMember.group_id == group.id)
        .order_by(GroupMember.joined_at.asc())
    ).all()

    expenses = db.scalars(select(Expense).where(Expense.group_id == group.id)).all()
    balances = calculate_group_balances(db, group.id)
    my_balance = next(
        (b.net_balance_paise for b in balances if b.user_id == current_user_id), 0
    )

    members = [
        GroupMemberResponse(
            id=m.user.id,
            name=m.user.name,
            email=m.user.email,
            avatar_url=m.user.avatar_url,
            joined_at=m.joined_at,
        )
        for m in memberships
    ]

    return GroupSummaryResponse(
        id=group.id,
        name=group.name,
        cover_image=group.cover_image,
        created_by_id=group.created_by_id,
        is_admin=group.created_by_id == current_user_id,
        members_count=len(members),
        expenses_count=len(expenses),
        total_expenses_paise=sum(e.amount_paise for e in expenses),
        my_balance_paise=my_balance,
        members=members,
        created_at=group.created_at,
    )


def to_settlement_response(settlement: Settlement) -> SettlementResponse:
    """Serialize a Settlement ORM instance into SettlementResponse."""
    return SettlementResponse(
        id=settlement.id,
        group_id=settlement.group_id,
        group_name=settlement.group.name,
        from_user_id=settlement.from_user_id,
        from_user_name=settlement.from_user.name,
        from_user_avatar=settlement.from_user.avatar_url,
        to_user_id=settlement.to_user_id,
        to_user_name=settlement.to_user.name,
        to_user_avatar=settlement.to_user.avatar_url,
        amount_paise=settlement.amount_paise,
        status=settlement.status,  # type: ignore[arg-type]
        reported_at=settlement.reported_at,
        confirmed_at=settlement.confirmed_at,
    )
