from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AdminAuditLogs(BaseModel):
    admin_user_id: int
    target_user_id: Optional[Union[int, float]]=None
    action: str
    action_detail: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadAdminAuditLogs(BaseModel):
    admin_user_id: int
    target_user_id: Optional[Union[int, float]]=None
    action: str
    action_detail: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PasswordResetTokens(BaseModel):
    user_id: int
    token_hash: str
    expires_at_dt: Any
    used: int
    created_at_dt: Optional[Any]=None


class ReadPasswordResetTokens(BaseModel):
    user_id: int
    token_hash: str
    expires_at_dt: Any
    used: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PlatformMetricsSnapshots(BaseModel):
    snapshot_dt: Any
    total_users: int
    active_users_7d: int
    total_portfolio_holdings: int
    total_watchlist_items: int
    api_call_count: int
    created_at_dt: Optional[Any]=None


class ReadPlatformMetricsSnapshots(BaseModel):
    snapshot_dt: Any
    total_users: int
    active_users_7d: int
    total_portfolio_holdings: int
    total_watchlist_items: int
    api_call_count: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PortfolioHoldings(BaseModel):
    user_id: int
    coin_symbol: str
    coin_name: str
    coin_api_id: str
    quantity: float
    avg_buy_price: float
    purchase_date: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadPortfolioHoldings(BaseModel):
    user_id: int
    coin_symbol: str
    coin_name: str
    coin_api_id: str
    quantity: float
    avg_buy_price: float
    purchase_date: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserPreferences(BaseModel):
    user_id: int
    theme_preference: str
    display_currency: str
    notifications_enabled: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserPreferences(BaseModel):
    user_id: int
    theme_preference: str
    display_currency: str
    notifications_enabled: int
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: int
    username: str
    role: str
    is_active: int
    last_login_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: int
    username: str
    role: str
    is_active: int
    last_login_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WatchlistItems(BaseModel):
    user_id: int
    coin_symbol: str
    coin_name: str
    coin_id: str
    created_at_dt: Optional[Any]=None


class ReadWatchlistItems(BaseModel):
    user_id: int
    coin_symbol: str
    coin_name: str
    coin_id: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostWatchlistItems(BaseModel):
    user_id: Union[int, float] = Field(...)
    coin_symbol: str = Field(..., max_length=20)
    coin_name: str = Field(..., max_length=100)
    coin_id: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPortfolioHoldings(BaseModel):
    user_id: int = Field(...)
    coin_symbol: str = Field(..., max_length=20)
    coin_name: str = Field(..., max_length=100)
    coin_api_id: str = Field(..., max_length=100)
    quantity: Any = Field(...)
    avg_buy_price: Any = Field(...)
    purchase_date: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWatchlistItemsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    coin_symbol: str = Field(..., max_length=20)
    coin_name: str = Field(..., max_length=100)
    coin_id: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserPreferences(BaseModel):
    user_id: int = Field(...)
    theme_preference: str = Field(..., max_length=10)
    display_currency: str = Field(..., max_length=10)
    notifications_enabled: int = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserPreferencesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    theme_preference: str = Field(..., max_length=10)
    display_currency: str = Field(..., max_length=10)
    notifications_enabled: int = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPasswordResetTokens(BaseModel):
    user_id: int = Field(...)
    token_hash: str = Field(..., max_length=255)
    expires_at_dt: str = Field(..., max_length=100)
    used: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPasswordResetTokensId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    token_hash: str = Field(..., max_length=255)
    expires_at_dt: str = Field(..., max_length=100)
    used: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformMetricsSnapshots(BaseModel):
    snapshot_dt: str = Field(..., max_length=100)
    total_users: Union[int, float] = Field(...)
    active_users_7d: Union[int, float] = Field(...)
    total_portfolio_holdings: Union[int, float] = Field(...)
    total_watchlist_items: Union[int, float] = Field(...)
    api_call_count: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPlatformMetricsSnapshotsId(BaseModel):
    id: str = Field(..., max_length=100)
    snapshot_dt: str = Field(..., max_length=100)
    total_users: Union[int, float] = Field(...)
    active_users_7d: Union[int, float] = Field(...)
    total_portfolio_holdings: Union[int, float] = Field(...)
    total_watchlist_items: Union[int, float] = Field(...)
    api_call_count: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    username: str = Field(..., max_length=50)
    role: str = Field(..., max_length=20)
    is_active: Union[int, float] = Field(...)
    last_login_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAdminAuditLogs(BaseModel):
    admin_user_id: Union[int, float] = Field(...)
    target_user_id: Optional[Union[int, float]]=None
    action: str = Field(..., max_length=100)
    action_detail: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAdminAuditLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    admin_user_id: Union[int, float] = Field(...)
    target_user_id: Optional[Union[int, float]]=None
    action: str = Field(..., max_length=100)
    action_detail: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    username: str = Field(..., max_length=50)
    role: str = Field(..., max_length=20)
    is_active: Union[int, float] = Field(...)
    last_login_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPortfolioHoldingsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    coin_symbol: str = Field(..., max_length=20)
    coin_name: str = Field(..., max_length=100)
    coin_api_id: str = Field(..., max_length=100)
    quantity: Any = Field(...)
    avg_buy_price: Any = Field(...)
    purchase_date: Optional[str]=None
    notes: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPortfolioHoldingsIdQueryParams(BaseModel):
    """Query parameter validation for get_portfolio_holdings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWatchlistItemsIdQueryParams(BaseModel):
    """Query parameter validation for get_watchlist_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPlatformMetricsSnapshotsIdQueryParams(BaseModel):
    """Query parameter validation for get_platform_metrics_snapshots_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWatchlistItemsIdQueryParams(BaseModel):
    """Query parameter validation for delete_watchlist_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetPasswordResetTokensIdQueryParams(BaseModel):
    """Query parameter validation for get_password_reset_tokens_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePasswordResetTokensIdQueryParams(BaseModel):
    """Query parameter validation for delete_password_reset_tokens_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAdminAuditLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_admin_audit_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAdminAuditLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_admin_audit_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePlatformMetricsSnapshotsIdQueryParams(BaseModel):
    """Query parameter validation for delete_platform_metrics_snapshots_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePortfolioHoldingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_portfolio_holdings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
