"""Validated extraction records (Pydantic). Every field carries value,
status, quote, location; confidence is filled in by code, never by an LLM."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

Status = Literal["stated", "not_stated", "needs_review"]
Decision = Literal["covered", "not_covered", "unproven", "local_discretion", "not_stated"]


class FieldValue(BaseModel):
    value: Any = None
    status: Status
    quote: str | None = None
    location: str | None = None
    # filled by verify.py
    check: str | None = None          # accepted | corrected | rejected | no_quote_needed
    confidence: float | None = None
    confidence_parts: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _rules(self):
        if self.status == "not_stated":
            if self.value not in (None, [], ""):
                raise ValueError("not_stated must have a null value")
        if self.status == "stated" and not self.quote:
            raise ValueError("a stated value needs a quote")
        return self


class Indication(BaseModel):
    """One coverage decision: a procedure for a population."""
    procedure: str          # our own normalised service name
    population: Literal["adult", "adolescent", "all"] = "adult"
    decision: FieldValue
    codes: list[str] = Field(default_factory=list)


class Extraction(BaseModel):
    source_id: str
    sha256: str
    extractor: str          # e.g. rules-v1, ai-claude-opus-5.5-v1
    prompt_version: str | None = None
    fields: dict[str, FieldValue] = Field(default_factory=dict)
    indications: list[Indication] = Field(default_factory=list)
