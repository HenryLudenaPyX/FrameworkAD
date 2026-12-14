import json
from pathlib import Path
from typing import Any, Dict, Optional

from .registry import CollectorRegistry
from .schemas.payload import IngestionPayload


class MiddlewarePipeline:
    """Fachada única del Middleware para el Orquestador y la CLI."""

    def run_collector(
        self,
        collector_name: str,
        target: str,
        options: Optional[Dict[str, Any]] = None,
    ) -> IngestionPayload:
        # 1. Obtener colector dinámicamente sin acoplamiento directo
        collector = CollectorRegistry.get(collector_name)

        # 2. Extracción cruda (real o mock según options)
        raw_data = collector.extract(target=target, options=options or {})

        # 3. Mapeo al formato común
        mapped_dict = collector.map_to_common(target=target, raw_data=raw_data)

        # 4. Aduana estricta con Pydantic v2
        return IngestionPayload.model_validate(mapped_dict)

    def ingest_plugin_json(self, json_path: Path) -> IngestionPayload:
        """Valida directamente la salida de una herramienta/plugin de terceros."""
        raw_json = json_path.read_text(encoding="utf-8")
        return IngestionPayload.model_validate_json(raw_json)

    @staticmethod
    def export_json_schema(output_path: Optional[Path] = None) -> Dict[str, Any]:
        """Genera el contrato universal JSON Schema para desarrolladores de plugins."""
        schema = IngestionPayload.model_json_schema()
        if output_path:
            output_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
        return schema