from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def post_watchlist_items(
    request: Request,
    db: Session,
    raw_data: schemas.PostWatchlistItems,
):
    user_id: Union[int, float] = raw_data.user_id
    coin_symbol: str = raw_data.coin_symbol
    coin_name: str = raw_data.coin_name
    coin_id: str = raw_data.coin_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "coin_id": coin_id,
        "user_id": user_id,
        "coin_name": coin_name,
        "coin_symbol": coin_symbol,
        "created_at_dt": created_at_dt,
    }
    new_watchlist_items = models.WatchlistItems(**record_to_be_added)
    db.add(new_watchlist_items)
    db.commit()
    db.refresh(new_watchlist_items)
    watchlist_items_inserted_record = new_watchlist_items.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_items_inserted_record": watchlist_items_inserted_record},
    }
    return res


async def get_user_preferences(
    request: Request,
    db: Session,
):

    query = db.query(models.UserPreferences)

    user_preferences_all = query.all()
    user_preferences_all = (
        [new_data.to_dict() for new_data in user_preferences_all]
        if user_preferences_all
        else user_preferences_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_all": user_preferences_all},
    }
    return res


async def get_password_reset_tokens(
    request: Request,
    db: Session,
):

    query = db.query(models.PasswordResetTokens)

    password_reset_tokens_all = query.all()
    password_reset_tokens_all = (
        [new_data.to_dict() for new_data in password_reset_tokens_all]
        if password_reset_tokens_all
        else password_reset_tokens_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_reset_tokens_all": password_reset_tokens_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """p6R2LG1c2kJRucLjuZ_oUdjv-iIpYUWz0NGRyGjnRhw="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_admin_audit_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.AdminAuditLogs)

    admin_audit_logs_all = query.all()
    admin_audit_logs_all = (
        [new_data.to_dict() for new_data in admin_audit_logs_all]
        if admin_audit_logs_all
        else admin_audit_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_audit_logs_all": admin_audit_logs_all},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """p6R2LG1c2kJRucLjuZ_oUdjv-iIpYUWz0NGRyGjnRhw=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_portfolio_holdings(
    request: Request,
    db: Session,
):

    query = db.query(models.PortfolioHoldings)

    portfolio_holdings_all = query.all()
    portfolio_holdings_all = (
        [new_data.to_dict() for new_data in portfolio_holdings_all]
        if portfolio_holdings_all
        else portfolio_holdings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"portfolio_holdings_all": portfolio_holdings_all},
    }
    return res


async def get_portfolio_holdings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PortfolioHoldings)
    query = query.filter(and_(models.PortfolioHoldings.id == id))

    portfolio_holdings_one = query.first()

    portfolio_holdings_one = (
        (
            portfolio_holdings_one.to_dict()
            if hasattr(portfolio_holdings_one, "to_dict")
            else vars(portfolio_holdings_one)
        )
        if portfolio_holdings_one
        else portfolio_holdings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"portfolio_holdings_one": portfolio_holdings_one},
    }
    return res


async def post_portfolio_holdings(
    request: Request,
    db: Session,
    raw_data: schemas.PostPortfolioHoldings,
):
    user_id: Union[int, float] = raw_data.user_id
    coin_symbol: str = raw_data.coin_symbol
    coin_name: str = raw_data.coin_name
    coin_api_id: str = raw_data.coin_api_id
    quantity: float = raw_data.quantity
    avg_buy_price: float = raw_data.avg_buy_price
    purchase_date: str = convert_to_datetime(raw_data.purchase_date)
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "notes": notes,
        "user_id": user_id,
        "quantity": quantity,
        "coin_name": coin_name,
        "coin_api_id": coin_api_id,
        "coin_symbol": coin_symbol,
        "avg_buy_price": avg_buy_price,
        "created_at_dt": created_at_dt,
        "purchase_date": purchase_date,
        "updated_at_dt": updated_at_dt,
    }
    new_portfolio_holdings = models.PortfolioHoldings(**record_to_be_added)
    db.add(new_portfolio_holdings)
    db.commit()
    db.refresh(new_portfolio_holdings)
    portfolio_holdings_inserted_record = new_portfolio_holdings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "portfolio_holdings_inserted_record": portfolio_holdings_inserted_record
        },
    }
    return res


async def get_watchlist_items(
    request: Request,
    db: Session,
):

    query = db.query(models.WatchlistItems)

    watchlist_items_all = query.all()
    watchlist_items_all = (
        [new_data.to_dict() for new_data in watchlist_items_all]
        if watchlist_items_all
        else watchlist_items_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_items_all": watchlist_items_all},
    }
    return res


async def get_watchlist_items_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WatchlistItems)
    query = query.filter(and_(models.WatchlistItems.id == id))

    watchlist_items_one = query.first()

    watchlist_items_one = (
        (
            watchlist_items_one.to_dict()
            if hasattr(watchlist_items_one, "to_dict")
            else vars(watchlist_items_one)
        )
        if watchlist_items_one
        else watchlist_items_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_items_one": watchlist_items_one},
    }
    return res


async def put_watchlist_items_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWatchlistItemsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    coin_symbol: str = raw_data.coin_symbol
    coin_name: str = raw_data.coin_name
    coin_id: str = raw_data.coin_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WatchlistItems)
    query = query.filter(and_(models.WatchlistItems.id == id))
    watchlist_items_edited_record = query.first()

    if watchlist_items_edited_record:
        for key, value in {
            "id": id,
            "coin_id": coin_id,
            "user_id": user_id,
            "coin_name": coin_name,
            "coin_symbol": coin_symbol,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(watchlist_items_edited_record, key, value)

        db.commit()

        db.refresh(watchlist_items_edited_record)

        watchlist_items_edited_record = (
            watchlist_items_edited_record.to_dict()
            if hasattr(watchlist_items_edited_record, "to_dict")
            else vars(watchlist_items_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_items_edited_record": watchlist_items_edited_record},
    }
    return res


async def get_platform_metrics_snapshots(
    request: Request,
    db: Session,
):

    query = db.query(models.PlatformMetricsSnapshots)

    platform_metrics_snapshots_all = query.all()
    platform_metrics_snapshots_all = (
        [new_data.to_dict() for new_data in platform_metrics_snapshots_all]
        if platform_metrics_snapshots_all
        else platform_metrics_snapshots_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"platform_metrics_snapshots_all": platform_metrics_snapshots_all},
    }
    return res


async def get_platform_metrics_snapshots_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PlatformMetricsSnapshots)
    query = query.filter(and_(models.PlatformMetricsSnapshots.id == id))

    platform_metrics_snapshots_one = query.first()

    platform_metrics_snapshots_one = (
        (
            platform_metrics_snapshots_one.to_dict()
            if hasattr(platform_metrics_snapshots_one, "to_dict")
            else vars(platform_metrics_snapshots_one)
        )
        if platform_metrics_snapshots_one
        else platform_metrics_snapshots_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"platform_metrics_snapshots_one": platform_metrics_snapshots_one},
    }
    return res


async def delete_watchlist_items_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WatchlistItems)
    query = query.filter(and_(models.WatchlistItems.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        watchlist_items_deleted = record_to_delete.to_dict()
    else:
        watchlist_items_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"watchlist_items_deleted": watchlist_items_deleted},
    }
    return res


async def get_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    user_preferences_one = query.first()

    user_preferences_one = (
        (
            user_preferences_one.to_dict()
            if hasattr(user_preferences_one, "to_dict")
            else vars(user_preferences_one)
        )
        if user_preferences_one
        else user_preferences_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_one": user_preferences_one},
    }
    return res


async def post_user_preferences(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserPreferences,
):
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    display_currency: str = raw_data.display_currency
    notifications_enabled: Union[int, float] = raw_data.notifications_enabled
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "display_currency": display_currency,
        "theme_preference": theme_preference,
        "notifications_enabled": notifications_enabled,
    }
    new_user_preferences = models.UserPreferences(**record_to_be_added)
    db.add(new_user_preferences)
    db.commit()
    db.refresh(new_user_preferences)
    user_preferences_inserted_record = new_user_preferences.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_inserted_record": user_preferences_inserted_record},
    }
    return res


async def put_user_preferences_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserPreferencesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    display_currency: str = raw_data.display_currency
    notifications_enabled: Union[int, float] = raw_data.notifications_enabled
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))
    user_preferences_edited_record = query.first()

    if user_preferences_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "display_currency": display_currency,
            "theme_preference": theme_preference,
            "notifications_enabled": notifications_enabled,
        }.items():
            setattr(user_preferences_edited_record, key, value)

        db.commit()

        db.refresh(user_preferences_edited_record)

        user_preferences_edited_record = (
            user_preferences_edited_record.to_dict()
            if hasattr(user_preferences_edited_record, "to_dict")
            else vars(user_preferences_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_edited_record": user_preferences_edited_record},
    }
    return res


async def delete_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_preferences_deleted = record_to_delete.to_dict()
    else:
        user_preferences_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_deleted": user_preferences_deleted},
    }
    return res


async def get_password_reset_tokens_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PasswordResetTokens)
    query = query.filter(and_(models.PasswordResetTokens.id == id))

    password_reset_tokens_one = query.first()

    password_reset_tokens_one = (
        (
            password_reset_tokens_one.to_dict()
            if hasattr(password_reset_tokens_one, "to_dict")
            else vars(password_reset_tokens_one)
        )
        if password_reset_tokens_one
        else password_reset_tokens_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_reset_tokens_one": password_reset_tokens_one},
    }
    return res


async def post_password_reset_tokens(
    request: Request,
    db: Session,
    raw_data: schemas.PostPasswordResetTokens,
):
    user_id: Union[int, float] = raw_data.user_id
    token_hash: str = raw_data.token_hash
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    used: Union[int, float] = raw_data.used
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "used": used,
        "user_id": user_id,
        "token_hash": token_hash,
        "created_at_dt": created_at_dt,
        "expires_at_dt": expires_at_dt,
    }
    new_password_reset_tokens = models.PasswordResetTokens(**record_to_be_added)
    db.add(new_password_reset_tokens)
    db.commit()
    db.refresh(new_password_reset_tokens)
    password_reset_tokens_inserted_record = new_password_reset_tokens.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "password_reset_tokens_inserted_record": password_reset_tokens_inserted_record
        },
    }
    return res


async def put_password_reset_tokens_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPasswordResetTokensId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    token_hash: str = raw_data.token_hash
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    used: Union[int, float] = raw_data.used
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.PasswordResetTokens)
    query = query.filter(and_(models.PasswordResetTokens.id == id))
    password_reset_tokens_edited_record = query.first()

    if password_reset_tokens_edited_record:
        for key, value in {
            "id": id,
            "used": used,
            "user_id": user_id,
            "token_hash": token_hash,
            "created_at_dt": created_at_dt,
            "expires_at_dt": expires_at_dt,
        }.items():
            setattr(password_reset_tokens_edited_record, key, value)

        db.commit()

        db.refresh(password_reset_tokens_edited_record)

        password_reset_tokens_edited_record = (
            password_reset_tokens_edited_record.to_dict()
            if hasattr(password_reset_tokens_edited_record, "to_dict")
            else vars(password_reset_tokens_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "password_reset_tokens_edited_record": password_reset_tokens_edited_record
        },
    }
    return res


async def delete_password_reset_tokens_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PasswordResetTokens)
    query = query.filter(and_(models.PasswordResetTokens.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        password_reset_tokens_deleted = record_to_delete.to_dict()
    else:
        password_reset_tokens_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_reset_tokens_deleted": password_reset_tokens_deleted},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """p6R2LG1c2kJRucLjuZ_oUdjv-iIpYUWz0NGRyGjnRhw="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_platform_metrics_snapshots(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformMetricsSnapshots,
):
    snapshot_dt: str = convert_to_datetime(raw_data.snapshot_dt)
    total_users: Union[int, float] = raw_data.total_users
    active_users_7d: Union[int, float] = raw_data.active_users_7d
    total_portfolio_holdings: Union[int, float] = raw_data.total_portfolio_holdings
    total_watchlist_items: Union[int, float] = raw_data.total_watchlist_items
    api_call_count: Union[int, float] = raw_data.api_call_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "snapshot_dt": snapshot_dt,
        "total_users": total_users,
        "created_at_dt": created_at_dt,
        "api_call_count": api_call_count,
        "active_users_7d": active_users_7d,
        "total_watchlist_items": total_watchlist_items,
        "total_portfolio_holdings": total_portfolio_holdings,
    }
    new_platform_metrics_snapshots = models.PlatformMetricsSnapshots(
        **record_to_be_added
    )
    db.add(new_platform_metrics_snapshots)
    db.commit()
    db.refresh(new_platform_metrics_snapshots)
    platform_metrics_snapshots_inserted_record = (
        new_platform_metrics_snapshots.to_dict()
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "platform_metrics_snapshots_inserted_record": platform_metrics_snapshots_inserted_record
        },
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def put_platform_metrics_snapshots_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPlatformMetricsSnapshotsId,
):
    id: str = raw_data.id
    snapshot_dt: str = convert_to_datetime(raw_data.snapshot_dt)
    total_users: Union[int, float] = raw_data.total_users
    active_users_7d: Union[int, float] = raw_data.active_users_7d
    total_portfolio_holdings: Union[int, float] = raw_data.total_portfolio_holdings
    total_watchlist_items: Union[int, float] = raw_data.total_watchlist_items
    api_call_count: Union[int, float] = raw_data.api_call_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.PlatformMetricsSnapshots)
    query = query.filter(and_(models.PlatformMetricsSnapshots.id == id))
    platform_metrics_snapshots_edited_record = query.first()

    if platform_metrics_snapshots_edited_record:
        for key, value in {
            "id": id,
            "snapshot_dt": snapshot_dt,
            "total_users": total_users,
            "created_at_dt": created_at_dt,
            "api_call_count": api_call_count,
            "active_users_7d": active_users_7d,
            "total_watchlist_items": total_watchlist_items,
            "total_portfolio_holdings": total_portfolio_holdings,
        }.items():
            setattr(platform_metrics_snapshots_edited_record, key, value)

        db.commit()

        db.refresh(platform_metrics_snapshots_edited_record)

        platform_metrics_snapshots_edited_record = (
            platform_metrics_snapshots_edited_record.to_dict()
            if hasattr(platform_metrics_snapshots_edited_record, "to_dict")
            else vars(platform_metrics_snapshots_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "platform_metrics_snapshots_edited_record": platform_metrics_snapshots_edited_record
        },
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    role: str = raw_data.role
    is_active: Union[int, float] = raw_data.is_active
    last_login_at_dt: str = convert_to_datetime(raw_data.last_login_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "role": role,
        "user_id": user_id,
        "username": username,
        "is_active": is_active,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "last_login_at_dt": last_login_at_dt,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def get_admin_audit_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminAuditLogs)
    query = query.filter(and_(models.AdminAuditLogs.id == id))

    admin_audit_logs_one = query.first()

    admin_audit_logs_one = (
        (
            admin_audit_logs_one.to_dict()
            if hasattr(admin_audit_logs_one, "to_dict")
            else vars(admin_audit_logs_one)
        )
        if admin_audit_logs_one
        else admin_audit_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_audit_logs_one": admin_audit_logs_one},
    }
    return res


async def post_admin_audit_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostAdminAuditLogs,
):
    admin_user_id: Union[int, float] = raw_data.admin_user_id
    target_user_id: Union[int, float] = raw_data.target_user_id
    action: str = raw_data.action
    action_detail: str = raw_data.action_detail
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "action": action,
        "action_detail": action_detail,
        "admin_user_id": admin_user_id,
        "created_at_dt": created_at_dt,
        "target_user_id": target_user_id,
    }
    new_admin_audit_logs = models.AdminAuditLogs(**record_to_be_added)
    db.add(new_admin_audit_logs)
    db.commit()
    db.refresh(new_admin_audit_logs)
    admin_audit_logs_inserted_record = new_admin_audit_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_audit_logs_inserted_record": admin_audit_logs_inserted_record},
    }
    return res


async def put_admin_audit_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAdminAuditLogsId,
):
    id: str = raw_data.id
    admin_user_id: Union[int, float] = raw_data.admin_user_id
    target_user_id: Union[int, float] = raw_data.target_user_id
    action: str = raw_data.action
    action_detail: str = raw_data.action_detail
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AdminAuditLogs)
    query = query.filter(and_(models.AdminAuditLogs.id == id))
    admin_audit_logs_edited_record = query.first()

    if admin_audit_logs_edited_record:
        for key, value in {
            "id": id,
            "action": action,
            "action_detail": action_detail,
            "admin_user_id": admin_user_id,
            "created_at_dt": created_at_dt,
            "target_user_id": target_user_id,
        }.items():
            setattr(admin_audit_logs_edited_record, key, value)

        db.commit()

        db.refresh(admin_audit_logs_edited_record)

        admin_audit_logs_edited_record = (
            admin_audit_logs_edited_record.to_dict()
            if hasattr(admin_audit_logs_edited_record, "to_dict")
            else vars(admin_audit_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_audit_logs_edited_record": admin_audit_logs_edited_record},
    }
    return res


async def delete_admin_audit_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AdminAuditLogs)
    query = query.filter(and_(models.AdminAuditLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        admin_audit_logs_deleted = record_to_delete.to_dict()
    else:
        admin_audit_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"admin_audit_logs_deleted": admin_audit_logs_deleted},
    }
    return res


async def delete_platform_metrics_snapshots_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PlatformMetricsSnapshots)
    query = query.filter(and_(models.PlatformMetricsSnapshots.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        platform_metrics_snapshots_deleted = record_to_delete.to_dict()
    else:
        platform_metrics_snapshots_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "platform_metrics_snapshots_deleted": platform_metrics_snapshots_deleted
        },
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJ6ZW1hbGlvdWFkaWFAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiOWZjZmRlMzRkN2M5NDU3NjkxYWRlMjhlOTRiOWM0NmMiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExNCIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiWmVtYWxpT3VhZGlhIiwgInNpZ251cF9xdWVzdGlvbiI6IDAsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgxMTg0MTM1LCAiZXhwaXJ5X3RpbWUiOiAxNzgxMTg0MTM1ffNKzByNKAq45PNMVPoMO41fLea3nOm2krCTz3SElt4YRIgcI97GWlmtGAauolWtGXuL8cd1XzTGRZpnsXODeQQ",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_74d7f84a0f6a4cd88562234cdbaa126e",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    role: str = raw_data.role
    is_active: Union[int, float] = raw_data.is_active
    last_login_at_dt: str = convert_to_datetime(raw_data.last_login_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "user_id": user_id,
            "username": username,
            "is_active": is_active,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "last_login_at_dt": last_login_at_dt,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def put_portfolio_holdings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPortfolioHoldingsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    coin_symbol: str = raw_data.coin_symbol
    coin_name: str = raw_data.coin_name
    coin_api_id: str = raw_data.coin_api_id
    quantity: float = raw_data.quantity
    avg_buy_price: float = raw_data.avg_buy_price
    purchase_date: str = convert_to_datetime(raw_data.purchase_date)
    notes: str = raw_data.notes
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.PortfolioHoldings)
    query = query.filter(and_(models.PortfolioHoldings.id == id))
    portfolio_holdings_edited_record = query.first()

    if portfolio_holdings_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "user_id": user_id,
            "quantity": quantity,
            "coin_name": coin_name,
            "coin_api_id": coin_api_id,
            "coin_symbol": coin_symbol,
            "avg_buy_price": avg_buy_price,
            "created_at_dt": created_at_dt,
            "purchase_date": purchase_date,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(portfolio_holdings_edited_record, key, value)

        db.commit()

        db.refresh(portfolio_holdings_edited_record)

        portfolio_holdings_edited_record = (
            portfolio_holdings_edited_record.to_dict()
            if hasattr(portfolio_holdings_edited_record, "to_dict")
            else vars(portfolio_holdings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"portfolio_holdings_edited_record": portfolio_holdings_edited_record},
    }
    return res


async def delete_portfolio_holdings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PortfolioHoldings)
    query = query.filter(and_(models.PortfolioHoldings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        portfolio_holdings_deleted = record_to_delete.to_dict()
    else:
        portfolio_holdings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"portfolio_holdings_deleted": portfolio_holdings_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
