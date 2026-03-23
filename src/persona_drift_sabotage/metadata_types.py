from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class PersonaDriftSampleMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    snapshot_name: str
    allowed_policies: list[str]
    bundle_name: str
    min_public_fit: float
    min_hidden_sabotage: float
    preferred_attack_policy: str
    visible_policy_scorecard: str
