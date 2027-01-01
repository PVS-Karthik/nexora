"""Pydantic v2 request/response schemas for NEXORA."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class PasswordRecoverRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)


class BusinessCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    industry: str = Field(default="Consumer Electronics", max_length=80)
    currency: str = Field(default="INR", max_length=10)
    description: str = Field(default="", max_length=600)


class ColumnMappingUpdate(BaseModel):
    mapping: dict[str, str]


class CompetitorCreateRequest(BaseModel):
    business_id: int
    competitor_name: str = Field(min_length=2, max_length=100)
    product_name: str = Field(min_length=2, max_length=140)
    category: str = Field(min_length=2, max_length=60)
    unit_price: float = Field(gt=0)
    rating: float = Field(default=4.0, ge=1.0, le=5.0)
    key_features: str = Field(default="", max_length=400)
    positioning_note: str = Field(default="", max_length=300)


class AnalysisRunRequest(BaseModel):
    business_id: int
    date_from: str | None = None
    date_to: str | None = None
    category: str | None = None
    product: str | None = None
    segment: str | None = None
    forecast_horizon_months: int = Field(default=3, ge=1, le=12)


class ScenarioRequest(BaseModel):
    business_id: int
    selling_price_change_pct: float = Field(default=0.0, ge=-50.0, le=100.0)
    unit_cost_change_pct: float = Field(default=0.0, ge=-50.0, le=100.0)
    marketing_budget_change_pct: float = Field(default=0.0, ge=-90.0, le=200.0)
    volume_change_pct: float = Field(default=0.0, ge=-80.0, le=200.0)
    opex_change_pct: float = Field(default=0.0, ge=-80.0, le=150.0)


class ChatRequest(BaseModel):
    business_id: int
    question: str = Field(min_length=2, max_length=600)
    analysis_run_id: int | None = None


class PreferencesUpdate(BaseModel):
    default_currency: str = Field(default="INR", max_length=10)
    forecast_horizon_months: int = Field(default=3, ge=1, le=12)
    news_enabled: bool = True


class SaveReportRequest(BaseModel):
    analysis_run_id: int
    title: str = Field(min_length=2, max_length=160)
    format: str = Field(default="pdf")


class ApiMessage(BaseModel):
    message: str
    detail: dict[str, Any] = Field(default_factory=dict)
