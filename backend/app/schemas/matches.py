"""Match review schemas."""

from pydantic import Field

from app.schemas.common import APIModel


class MatchDecision(APIModel):
    decision: str = Field(pattern="^(confirm|reject|escalate)$")
    notes: str | None = Field(default=None, max_length=2000)
