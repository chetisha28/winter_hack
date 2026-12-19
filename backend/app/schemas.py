"""Pydantic v2 request and response schemas for SplitMate."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Common / Health ---


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    database: Literal["connected", "unavailable"]


# --- Auth ---


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    avatar_url: str | None = Field(default=None, max_length=500)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    avatar_url: str | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Expenses ---


class ExpenseSplitInput(BaseModel):
    user_id: int
    share_paise: int = Field(ge=0)


class ExpenseCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    amount_paise: int = Field(gt=0)
    paid_by_id: int | None = None
    category: str = Field(default="general", min_length=1, max_length=50)
    split_type: Literal["equal", "custom"]
    participant_ids: list[int] | None = None
    splits: list[ExpenseSplitInput] | None = None


class ExpenseSplitResponse(BaseModel):
    user_id: int
    user_name: str
    share_paise: int


class ExpenseResponse(BaseModel):
    id: int
    group_id: int
    title: str
    amount_paise: int
    paid_by_id: int
    paid_by_name: str
    category: str
    split_type: str
    created_at: datetime
    splits: list[ExpenseSplitResponse]


# --- Groups & Members ---


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    cover_image: str | None = Field(default=None, max_length=500)


class GroupMemberAddRequest(BaseModel):
    email: EmailStr


class GroupMemberResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    avatar_url: str | None = None
    joined_at: datetime


class GroupSummaryResponse(BaseModel):
    id: int
    name: str
    cover_image: str | None = None
    created_by_id: int
    is_admin: bool = False
    members_count: int
    expenses_count: int
    total_expenses_paise: int
    my_balance_paise: int
    members: list[GroupMemberResponse]
    created_at: datetime


class ActionMessageResponse(BaseModel):
    success: bool = True
    message: str


class GroupDetailResponse(GroupSummaryResponse):
    expenses: list[ExpenseResponse]


# --- Balances & Settlements ---


class MemberBalanceResponse(BaseModel):
    user_id: int
    name: str
    email: str
    avatar_url: str | None = None
    paid_paise: int
    owed_paise: int
    net_balance_paise: int


class GroupBalancesResponse(BaseModel):
    group_id: int
    group_name: str
    balances: list[MemberBalanceResponse]


class SettlementSuggestionResponse(BaseModel):
    group_id: int
    group_name: str
    from_user_id: int
    from_user_name: str
    from_user_avatar: str | None = None
    to_user_id: int
    to_user_name: str
    to_user_avatar: str | None = None
    amount_paise: int


class SettlementReportRequest(BaseModel):
    to_user_id: int
    amount_paise: int = Field(gt=0)


class SettlementResponse(BaseModel):
    id: int
    group_id: int
    group_name: str
    from_user_id: int
    from_user_name: str
    from_user_avatar: str | None = None
    to_user_id: int
    to_user_name: str
    to_user_avatar: str | None = None
    amount_paise: int
    status: Literal["reported", "confirmed"]
    reported_at: datetime
    confirmed_at: datetime | None = None


class GroupSettlementsResponse(BaseModel):
    group_id: int
    group_name: str
    suggested_transfers: list[SettlementSuggestionResponse]
    settlements: list[SettlementResponse]


class SettlementsOverviewResponse(BaseModel):
    you_are_owed_paise: int
    you_owe_paise: int
    pending_count: int
    suggested_transfers: list[SettlementSuggestionResponse]
    settlements: list[SettlementResponse]


# --- Dashboard ---


class RecentActivityItem(BaseModel):
    id: int
    group_id: int
    group_name: str
    title: str
    amount_paise: int
    paid_by_id: int
    paid_by_name: str
    category: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    user: UserResponse
    active_groups_count: int
    total_paid_paise: int
    net_balance_paise: int
    pending_settlements_count: int
    groups: list[GroupSummaryResponse]
    recent_activities: list[RecentActivityItem]
