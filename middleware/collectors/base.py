from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseCollector(ABC):
    name: str  # Identificador único: "nmap", "netexec", "ldap3", etc.

    @abstractmethod
    def extract(self, target: str, options: Optional[Dict[str, Any]] = None) -> Any:
        """Ejecuta la herramienta (o carga un mock/fixture) y devuelve el dato crudo."""
        pass

    @abstractmethod
    def map_to_common(self, target: str, raw_data: Any) -> Dict[str, Any]:
        """Traduce el dato crudo a un dict compatible con IngestionPayload."""
        pass