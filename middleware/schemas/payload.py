from datetime import datetime, timezone
from typing import List
from pydantic import BaseModel, ConfigDict, Field

from .entities import Entity
from .relations import StructuralRelation


class IngestionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0.0"
    tool: str
    target: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    entities: List[Entity] = Field(default_factory=list)
    relations: List[StructuralRelation] = Field(default_factory=list)