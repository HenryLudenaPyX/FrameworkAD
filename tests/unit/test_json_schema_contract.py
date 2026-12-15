# tests/unit/test_json_schema_contract.py
import json
from pathlib import Path
import pytest
from pydantic import ValidationError

from middleware.pipeline import MiddlewarePipeline
from middleware.schemas.entities import HostEntity


SCHEMA_FILE = Path("schemas/common_schema.v1.json")

#Execution: pytest -v tests/unit/test_json_schema_contract.py
def test_exported_json_schema_is_up_to_date():
    """Falla si alguien cambió los modelos Pydantic y olvidó regenerar el JSON Schema."""
    assert SCHEMA_FILE.exists(), "Ejecuta 'python3 scripts/export_schema.py' primero."

    saved_schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    current_schema = MiddlewarePipeline.export_json_schema()

    assert saved_schema == current_schema, (
        "El JSON Schema guardado está desactualizado respecto a los modelos Pydantic."
    )


def test_ingest_valid_third_party_plugin_json(tmp_path: Path, pipeline: MiddlewarePipeline):
    """Simula un plugin externo (ej. script en Go o Bash) que emite un JSON válido."""
    plugin_output = {
        "schema_version": "1.0.0",
        "tool": "custom_rust_scanner",
        "target": "192.168.0.0/24",
        "entities": [
            {
                "entity_type": "host",
                "ips": ["192.168.0.105"],
                "fqdn": "srv-sql.prueba.local",
                "smb_signing": False,
            }
        ],
        "relations": [
            {
                "source_ref": "192.168.0.105",
                "target_ref": "192.168.0.105:1433",
                "relation_type": "EXPOSES_SERVICE",
                "properties": {"service": "mssql"},
            }
        ],
    }

    json_file = tmp_path / "plugin_out.json"
    json_file.write_text(json.dumps(plugin_output), encoding="utf-8")

    payload = pipeline.ingest_plugin_json(json_file)

    assert payload.tool == "custom_rust_scanner"
    assert isinstance(payload.entities[0], HostEntity)
    assert payload.entities[0].smb_signing is False
    assert payload.relations[0].relation_type == "EXPOSES_SERVICE"


def test_ingest_invalid_plugin_json_raises_error(tmp_path: Path, pipeline: MiddlewarePipeline):
    """Un plugin con un relation_type no soportado debe ser rechazado en la aduana."""
    bad_plugin_output = {
        "tool": "broken_plugin",
        "target": "192.168.0.0/24",
        "entities": [],
        "relations": [
            {
                "source_ref": "A",
                "target_ref": "B",
                "relation_type": "RELACION_INVENTADA",
            }
        ],
    }

    json_file = tmp_path / "bad_out.json"
    json_file.write_text(json.dumps(bad_plugin_output), encoding="utf-8")

    with pytest.raises(ValidationError):
        pipeline.ingest_plugin_json(json_file)