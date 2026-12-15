from typing import Annotated, Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, model_validator


class BaseEntity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Espacio controlado para datos adicionales útiles para reportes o plugins
    raw_metadata: Dict[str, Any] = Field(default_factory=dict)


class HostEntity(BaseEntity):
    entity_type: Literal["host"] = "host"
    ips: List[str] = Field(default_factory=list)
    fqdn: Optional[str] = None
    netbios_name: Optional[str] = None
    sid: Optional[str] = None
    os: Optional[str] = None
    domain: Optional[str] = None
    smb_signing: Optional[bool] = None

    @model_validator(mode="after")
    def check_at_least_one_identifier(self) -> "HostEntity":
        if not any([self.ips, self.fqdn, self.netbios_name, self.sid]):
            raise ValueError(
                "HostEntity requiere al menos un identificador: ips, fqdn, netbios_name o sid."
            )
        return self


class UserEntity(BaseEntity):
    entity_type: Literal["user"] = "user"
    sam_account_name: str
    domain: str
    sid: Optional[str] = None
    enabled: Optional[bool] = None
    spns: List[str] = Field(default_factory=list)
    dont_req_preauth: Optional[bool] = None  # AS-REP Roasting


class ServiceEntity(BaseEntity):
    entity_type: Literal["service"] = "service"
    host_ref: str  # IP o FQDN observado por la herramienta
    port: int = Field(ge=1, le=65535)
    protocol: Literal["tcp", "udp"] = "tcp"
    name: str
    version: Optional[str] = None


class CertTemplateEntity(BaseEntity):
    entity_type: Literal["cert_template"] = "cert_template"
    ca_name: str
    template_name: str
    enabled: bool = True
    vulnerabilities: List[str] = Field(default_factory=list)  # Ej: ["ESC1", "ESC8"]


# Discriminated Union: Pydantic elige el modelo exacto leyendo "entity_type"
Entity = Annotated[
    Union[HostEntity, UserEntity, ServiceEntity, CertTemplateEntity],
    Field(discriminator="entity_type"),
]