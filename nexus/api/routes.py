"""API route definitions for Nexus AI Search."""

from datetime import datetime, date, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from nexus.core.database import get_db, generate_api_key
from nexus.core.models import User, SearchLog, APIKey
from nexus.core.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_tier,
)
from nexus.core.search import search_multi
from nexus.core.ai import get_ai_answer

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    tier: str
    api_key: Optional[str]
    created_at: datetime
    is_active: bool


class APIKeyResponse(BaseModel):
    key: str
    name: str
    created_at: datetime


class AIRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    context: str = Field(default="", max_length=10000)


class UsageResponse(BaseModel):
    today_searches: int
    today_ai_queries: int
    tier: str
    daily_limit: int
    remaining: int


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------

@router.post("/api/v1/auth/register", tags=["Auth"], status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user account."""
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=body.email,
        hashed_password=hash_password(body.password),
        tier="free",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id})
    return {"access_token": token, "token_type": "bearer", "user_id": user.id}


@router.post("/api/v1/auth/login", tags=["Auth"], response_model=TokenResponse)
async def login(body: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate and receive a JWT token."""
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token({"sub": user.id})
    return TokenResponse(access_token=token)


# ---------------------------------------------------------------------------
# User routes
# ---------------------------------------------------------------------------

@router.get("/api/v1/user/me", tags=["User"], response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user's profile."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        tier=current_user.tier,
        api_key=current_user.api_key,
        created_at=current_user.created_at,
        is_active=current_user.is_active,
    )


@router.post("/api/v1/user/api-key", tags=["User"], response_model=APIKeyResponse)
async def create_user_api_key(
    name: str = Query(default="default", max_length=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a new API key for the authenticated user."""
    key = generate_api_key()
    api_key_obj = APIKey(
        key=key,
        user_id=current_user.id,
        name=name,
    )
    db.add(api_key_obj)
    db.commit()
    db.refresh(api_key_obj)

    return APIKeyResponse(
        key=api_key_obj.key,
        name=api_key_obj.name,
        created_at=api_key_obj.created_at,
    )


# ---------------------------------------------------------------------------
# Search routes
# ---------------------------------------------------------------------------

@router.get("/api/v1/search", tags=["Search"])
@limiter.limit("10/hour")
async def search_endpoint(
    request: Request,
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    ai: bool = Query(default=False, description="Include AI-powered answer"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = None,
):
    """Search across multiple engines.

    Unauthenticated users are limited to 10 requests/hour.
    Authenticated users get tier-based daily limits.
    """
    # Try optional auth — don't fail if no credentials
    user = None
    auth_header = request.headers.get("Authorization")
    api_key = request.headers.get("X-API-Key")
    if auth_header or api_key:
        try:
            user = await get_current_user(
                authorization=auth_header,
                x_api_key=api_key,
                db=db,
            )
        except HTTPException:
            pass

    # Check daily limits for authenticated users
    if user:
        tier_limits = {"free": 100, "pro": 10000, "enterprise": 100000}
        daily_limit = tier_limits.get(user.tier, 100)

        today_start = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)
        today_count = (
            db.query(SearchLog)
            .filter(
                SearchLog.user_id == user.id,
                SearchLog.created_at >= today_start,
            )
            .count()
        )

        if today_count >= daily_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Daily search limit ({daily_limit}) reached. Upgrade your plan for more.",
            )

    # Perform search
    search_result = await search_multi(q)

    # Log search
    log_entry = SearchLog(
        user_id=user.id if user else None,
        query=q,
        results_count=search_result["total"],
        ai_used=False,
    )
    db.add(log_entry)

    # Optionally generate AI answer
    ai_answer = None
    if ai and user:
        context_lines = []
        for r in search_result["results"][:5]:
            context_lines.append(f"- {r['title']}: {r['snippet']}")
        context = "\n".join(context_lines)

        ai_result = await get_ai_answer(q, context)
        ai_answer = ai_result
        log_entry.ai_used = True

    db.commit()

    response = {
        "query": q,
        "results": search_result["results"],
        "total": search_result["total"],
        "engines": search_result.get("engines", ["duckduckgo"]),
        "error": search_result.get("error"),
    }
    if ai_answer:
        response["ai_answer"] = ai_answer

    return response


# ---------------------------------------------------------------------------
# AI routes
# ---------------------------------------------------------------------------

@router.post("/api/v1/ai", tags=["AI"])
@limiter.limit("20/hour")
async def ai_answer_endpoint(
    request: Request,
    body: AIRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get an AI-powered answer to a question.

    Requires authentication. Rate limited per user tier.
    """
    tier_limits = {"free": 50, "pro": 5000, "enterprise": 50000}
    daily_limit = tier_limits.get(current_user.tier, 50)

    today_start = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)
    today_ai_count = (
        db.query(SearchLog)
        .filter(
            SearchLog.user_id == current_user.id,
            SearchLog.ai_used == True,
            SearchLog.created_at >= today_start,
        )
        .count()
    )

    if today_ai_count >= daily_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily AI query limit ({daily_limit}) reached.",
        )

    result = await get_ai_answer(body.query, body.context)

    log_entry = SearchLog(
        user_id=current_user.id,
        query=body.query,
        results_count=0,
        ai_used=True,
    )
    db.add(log_entry)
    db.commit()

    return result


# ---------------------------------------------------------------------------
# Usage routes
# ---------------------------------------------------------------------------

@router.get("/api/v1/usage", tags=["Usage"], response_model=UsageResponse)
async def get_usage(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get current user's usage statistics for today."""
    today_start = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)

    today_searches = (
        db.query(SearchLog)
        .filter(
            SearchLog.user_id == current_user.id,
            SearchLog.created_at >= today_start,
        )
        .count()
    )

    today_ai = (
        db.query(SearchLog)
        .filter(
            SearchLog.user_id == current_user.id,
            SearchLog.ai_used == True,
            SearchLog.created_at >= today_start,
        )
        .count()
    )

    tier_limits = {"free": 100, "pro": 10000, "enterprise": 100000}
    daily_limit = tier_limits.get(current_user.tier, 100)

    return UsageResponse(
        today_searches=today_searches,
        today_ai_queries=today_ai,
        tier=current_user.tier,
        daily_limit=daily_limit,
        remaining=max(0, daily_limit - today_searches),
    )
