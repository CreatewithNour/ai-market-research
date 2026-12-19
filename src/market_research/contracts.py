"""Versioned offline research exchange. v1 research records remain immutable."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StrictBool, model_validator

from .consistency import check_support
from .models import Contract, Language, Name

Id = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Discovery(Contract):
    schema_version: Literal["discovery.v1"]
    project: Name
    kind: Literal["niche", "market", "problem", "opportunity"]
    subject: Name
    market: Name
    language: Language
    synthetic: StrictBool
    keywords: list[Name] = Field(default_factory=list)
    max_records: int = Field(default=3000, ge=1, le=50000)
    profile: Literal["custom"] = "custom"
    context: dict[str, str] = Field(default_factory=dict)
    product: None = None
    variant: None = None
    url: None = None


class Scope(Contract):
    project_id: Id
    subject_id: Id
    product_id: Id | None
    market: Name
    language: Language
    synthetic: StrictBool


Domain = Literal[
    "product",
    "market",
    "competitor",
    "commercial",
    "seo",
    "social",
    "advertising",
    "customer",
]
TOPICS = {
    "product": "identity feature specification mechanism documented_benefit limitation supplier_claim manufacturer_claim certification demonstration media_reference variant",
    "market": "candidate demand search_interest market_size growth seasonality availability popularity competitive_density gap_signal scalability_signal advertising_signal substitution",
    "competitor": "positioning claim weakness feature offer bundle guarantee shipping_policy return_policy upsell cross_sell landing_page advertorial checkout",
    "commercial": "acquisition supplier_price shipping packaging payment_fee competitor_price selling_price ad_cost refund return_rate tax duty operating_cost lead_time minimum_order",
    "seo": "keyword search_volume difficulty intent related_query long_tail rank serp competition trend seasonality backlink authority competitor_content",
    "social": "mention topic creator comment content_format engagement views likes shares sponsorship audience_question",
    "advertising": "advertiser headline hook message call_to_action demonstration offer format visual_observation duration engagement performance proof_language",
    "customer": "quote belief expectation willingness_to_pay recommendation rejection satisfaction dissatisfaction pain desire objection motivation trigger failed_solution failure_reason behavior circumstance familiarity alternative functional_need emotional_need social_need reported_change purchase_criterion frustration fear emotion question",
}
CREATIVE_TOPICS = (
    "concept visual_hook verbal_hook text_hook story_structure attention_cue "
    "curiosity_cue connection_cue emotional_cue pacing editing retention_device "
    "product_integration stated_pain stated_desire stated_objection performance_signal"
)
TOPICS["advertising"] += (
    " " + CREATIVE_TOPICS + " first_party_spend first_party_purchases"
)
TOPICS["social"] += " " + CREATIVE_TOPICS + " proof_language offer call_to_action"

METRICS = {
    "first_party_spend",
    "first_party_purchases",
    "search_volume",
    "rank",
    "views",
    "likes",
    "shares",
    "difficulty",
    "duration",
    "market_size",
    "growth",
    "competitive_density",
    "return_rate",
    "lead_time",
    "minimum_order",
}


class Topic(Contract):
    domain: Domain
    topic: Name

    @model_validator(mode="after")
    def known(self):
        if self.topic not in TOPICS[self.domain].split():
            raise ValueError("Unsupported descriptive field")
        return self


class Observation(Topic):
    evidence_id: Id
    entity: Name
    attribute: Name | None = None
    span: str = Field(min_length=1, max_length=500, pattern=r"\S")
    summary: Name
    observed_market: Name | None = None
    observed_on: date | None = None
    verified_on: date | None = None
    reliability: Literal["unknown", "limited", "supported"] = "unknown"
    relevance: Literal["direct", "contextual", "unknown"] = "unknown"
    verification: Literal["unreviewed", "checked", "disputed"] = "unreviewed"
    confidence: Literal["low", "medium"] = "low"
    rationale: Name
    origin: Name
    basis: Literal["observed", "reported", "confirmed", "estimate", "assumption"]
    value: Decimal | None = Field(default=None, max_digits=20, decimal_places=6)
    unit: Name | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    period: Name | None = None
    platform: Name | None = None
    public_reference: Name | None = None
    supports: list[Id] = Field(default_factory=list)
    conflicts: list[Id] = Field(default_factory=list)
    replaces: Id | None = None

    @model_validator(mode="after")
    def consistent(self):
        if (
            self.domain == "product"
            and self.topic == "specification"
            and not self.attribute
        ):
            raise ValueError("Name the measured attribute")
        if self.verification == "checked" and not self.verified_on:
            raise ValueError("Review date required")
        if self.basis == "confirmed" and self.verification != "checked":
            raise ValueError("Unreviewed fact")
        if (
            self.verified_on
            and self.observed_on
            and self.verified_on < self.observed_on
        ):
            raise ValueError("Invalid timeline")
        if (self.domain == "commercial" or self.topic in METRICS) and (
            self.value is None or not self.unit
        ):
            raise ValueError("Missing measurement")
        if (
            self.domain == "commercial"
            and self.topic
            not in {
                "minimum_order",
                "lead_time",
                "return_rate",
            }
            and self.unit != "percent"
            and not self.currency
        ):
            raise ValueError("Missing currency")
        if self.topic == "first_party_spend" and (
            not self.currency or self.unit != "spend"
        ):
            raise ValueError("Expected spend and currency")
        if self.topic == "first_party_purchases" and (
            self.currency or self.unit != "purchases" or self.value % 1
        ):
            raise ValueError("Expected whole purchases")
        if self.value is not None:
            if not self.unit or not self.observed_on:
                raise ValueError("Undated measurement")
            if self.value < 0 and self.topic != "growth":
                raise ValueError("Negative measurement")
            if self.topic == "search_volume" and self.unit != "searches":
                raise ValueError("Expected absolute searches")
            if self.topic == "rank" and (self.value < 1 or self.value % 1):
                raise ValueError("Invalid search rank")
            if self.unit == "index_100" and self.value > 100:
                raise ValueError("Invalid index")
            if (
                self.domain in {"seo", "social", "advertising", "market"}
                and not self.period
            ):
                raise ValueError("Missing observation window")
            amount = format(self.value, "f")
            if self.unit in {"mm", "cm", "m", "inches", "inch", "kg", "g", "ml", "l"}:
                amount += " " + self.unit
            if self.currency:
                if self.currency not in {"USD", "EUR", "GBP"}:
                    if self.currency not in self.span:
                        raise ValueError("Missing currency in source")
                else:
                    amount = self.currency + " " + amount
            elif self.unit == "percent":
                amount += "%"
            check_support(self.span, amount, self.topic, "interpretation")
        if self.public_reference and not all(
            c.isascii() and (c.isalnum() or c in "-_.") for c in self.public_reference
        ):
            raise ValueError("Use an opaque public reference")
        if self.evidence_id in self.conflicts + self.supports or set(
            self.conflicts
        ) & set(self.supports):
            raise ValueError("Inconsistent links")
        check_support(self.span, self.summary, self.topic, "observation")
        return self


class Batch(Contract):
    schema_version: Literal["observations.v1"]
    synthetic: StrictBool
    observations: list[Observation] = Field(min_length=1, max_length=5000)


class Question(Topic):
    question_id: Name
    attribute: Name | None = None
    relation: (
        Literal[
            "exact", "close", "direct", "indirect", "similar", "alternative", "unknown"
        ]
        | None
    ) = None
    entity: Name | None = None
    min_origins: int = Field(default=1, ge=1)
    max_age_days: int = Field(ge=0, le=36500)
    sources: list[Name] = Field(default_factory=list)


class Target(Scope):
    schema_version: Literal["targeted-request.v1"]
    request_id: Name
    questions: list[Question] = Field(min_length=1, max_length=100)
    budget_micro_usd: Literal[0] = 0

    @model_validator(mode="after")
    def unique(self):
        if len({q.question_id for q in self.questions}) != len(self.questions):
            raise ValueError("Duplicate question ID")
        return self


class Citation(Contract):
    observation_id: Id
    evidence_id: Id
    source: Name
    reference: Name | None
    collected_at: datetime
    published: date | None
    language: Language
    relation: Name
    observed_market: Name
    category: Name
    rights: Literal["redistributable"]
    observed_on: date
    verified_on: date
    age_days: int
    reliability: Name
    relevance: Name
    confidence: Name
    verification: Literal["checked"]
    entity: Name
    attribute: Name | None
    span: str
    summary: Name
    basis: Name
    value: Decimal | None
    unit: Name | None
    currency: str | None
    period: Name | None
    platform: Name | None
    supports: list[Id]
    conflicts: list[Id]
    replaces: Id | None


class Comparison(Contract):
    entity: Name
    unit: Name
    currency: str | None
    platform: Name | None
    period: Name | None
    basis: Name
    minimum: Decimal
    maximum: Decimal
    observation_ids: list[Id]


class Answer(Contract):
    question: Question
    status: Literal["supported", "partial", "blocked"]
    observations: list[Citation]
    comparisons: list[Comparison]
    gaps: list[str]
    distinct_origins: int


class Response(Scope):
    schema_version: Literal["targeted-response.v1"]
    request_id: Name
    research_version: Name
    source_index: dict[Id, Name]
    parent_version: Name | None
    as_of: date
    answers: list[Answer] = Field(min_length=1, max_length=100)
    refresh_questions: list[Name]
    external_requests: Literal[0] = 0
    spent_micro_usd: Literal[0] = 0
    usage: Literal["Research only. No testimonial permission."] = (
        "Research only. No testimonial permission."
    )

    @model_validator(mode="after")
    def check_references(self):
        questions = [a.question.question_id for a in self.answers]
        if len(set(questions)) != len(questions):
            raise ValueError("Repeated question")
        if self.refresh_questions != [
            a.question.question_id for a in self.answers if a.status != "supported"
        ]:
            raise ValueError("Refresh list mismatch")
        used = set()
        for a in self.answers:
            if (not a.observations) != (a.status == "blocked") or (
                a.status == "supported"
            ) == bool(a.gaps):
                raise ValueError("Status mismatch")
            if a.status == "supported" and a.distinct_origins < a.question.min_origins:
                raise ValueError("Origin threshold")
            by_id = {o.observation_id: o for o in a.observations}
            if len(by_id) != len(a.observations):
                raise ValueError("Duplicate observation")
            for item in a.observations:
                used.update([item.evidence_id, *item.supports, *item.conflicts])
                if self.source_index.get(item.evidence_id) != item.source:
                    raise ValueError("Unresolved citation")
                if (
                    item.observed_market != self.market
                    or item.language.lower() != self.language.lower()
                ):
                    raise ValueError("Scope mismatch")
                if (
                    item.age_days != (self.as_of - item.observed_on).days
                    or not 0 <= item.age_days <= a.question.max_age_days
                ):
                    raise ValueError("Freshness mismatch")
                if item.verified_on > self.as_of or item.verified_on < item.observed_on:
                    raise ValueError("Review date mismatch")
                if any(
                    getattr(a.question, k)
                    and getattr(a.question, k) != getattr(item, k)
                    for k in ("entity", "attribute", "relation")
                ):
                    raise ValueError("Filter mismatch")
                if a.question.sources and item.source not in a.question.sources:
                    raise ValueError("Unapproved source")
                check_support(item.span, item.summary, a.question.topic, "observation")
                if item.conflicts and a.status == "supported":
                    raise ValueError("Undisclosed dispute")
            for group in a.comparisons:
                if (
                    len(set(group.observation_ids)) < 2
                    or not set(group.observation_ids) <= by_id.keys()
                ):
                    raise ValueError("Unresolved range")
                if any(
                    getattr(by_id[key], attr) != getattr(group, attr)
                    for key in group.observation_ids
                    for attr in (
                        "unit",
                        "currency",
                        "period",
                        "entity",
                        "platform",
                        "basis",
                    )
                ):
                    raise ValueError("Incompatible range")
                values = [by_id[k].value for k in group.observation_ids]
                if (
                    None in values
                    or min(values) != group.minimum
                    or max(values) != group.maximum
                ):
                    raise ValueError("Range mismatch")
        if used != self.source_index.keys():
            raise ValueError("Broken source index")
        return self
