from typing import Any, Dict, Literal
from pydantic import BaseModel, ConfigDict, Field

RelationType = Literal[
    "EXPOSES_SERVICE",
    "MEMBER_OF",
    "ADMIN_TO",
    "HAS_SESSION",
    "CAN_COERCE",
    "CAN_ENROLL",
    "GENERIC_ALL",
]


class StructuralRelation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_ref: str  # Identificador observado (IP, FQDN, SID o dominio\usuario)
    target_ref: str
    relation_type: RelationType
    properties: Dict[str, Any] = Field(default_factory=dict)