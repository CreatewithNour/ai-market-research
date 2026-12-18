from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Profile = Literal["quick", "standard", "deep", "custom"]
Name = Annotated[str, Field(min_length=1, max_length=250, pattern=r"\S")]
Language = Annotated[str, Field(pattern=r"^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*$")]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    research_profile: Profile = "standard"
    research_budget_usd: Decimal = Field(default=Decimal(0), ge=0, decimal_places=6)
    enable_paid_requests: bool = False


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Request(Contract):
    project: Name
    product: Name | None = None
    url: HttpUrl | None = None
    market: Name
    language: Language
    mode: Literal["automatic", "assisted", "advanced"] = "automatic"
    profile: Profile | None = None
    synthetic: bool
    variant: Name | None = None
    context: dict[str, str | list[str]] = {}
    keywords: list[Name] = []
    max_records: int | None = Field(None, gt=0, le=50000)

    @model_validator(mode="after")
    def identity(self):
        if not (self.product or self.url):
            raise ValueError("Product or URL required")
        if self.url and (self.url.username or self.url.password):
            raise ValueError("Credentials prohibited")
        if self.profile == "custom" and not self.max_records:
            raise ValueError("Custom needs max_records")
        return self


class Record(Contract):
    text: str = Field(min_length=1, max_length=100000, pattern=r"\S")
    source: Name
    locator: str = Field(min_length=1, max_length=2048, pattern=r"\S")
    language: Language
    synthetic: bool
    relation: Literal[
        "exact", "close", "direct", "indirect", "similar", "alternative", "unknown"
    ] = "unknown"
    category: Literal[
        "review",
        "community",
        "social",
        "support",
        "survey",
        "interview",
        "product",
        "competitor",
        "ad",
        "web",
        "search",
        "other",
    ] = "other"
    published: date | None = None
    translation: str | None = None
    rights: Literal["internal", "redistributable"] = "internal"
