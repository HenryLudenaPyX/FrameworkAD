# middleware/__init__.py
# Importar todo desde un solo lugar para que los usuarios puedan acceder a los componentes principales del middleware sin tener que preocuparse 
# por la estructura interna de carpetas.
from . import collectors  # Dispara el autodescubrimiento al importar middleware
from .collectors.base import BaseCollector
from .pipeline import MiddlewarePipeline
from .registry import CollectorRegistry
from .schemas.payload import IngestionPayload

__all__ = [
    "BaseCollector",
    "CollectorRegistry",
    "IngestionPayload",
    "MiddlewarePipeline",
]