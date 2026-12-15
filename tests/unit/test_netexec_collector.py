# tests/unit/test_netexec_collector.py
import pytest
from pydantic import ValidationError

from middleware.collectors.netexec import NetExecCollector
from middleware.registry import CollectorRegistry
from middleware.schemas.entities import HostEntity
from middleware.schemas.payload import IngestionPayload

# Execution: pytest -v tests/unit/test_netexec_collector.py
class TestNetExecCollector:
    def test_collector_is_registered(self):
        """Verifica que el decorador registró correctamente 'netexec'."""
        collector = CollectorRegistry.get("netexec")
        assert isinstance(collector, NetExecCollector)
        assert collector.name == "netexec"

    def test_pipeline_mock_execution_returns_valid_payload(self, pipeline):
        """Prueba el flujo completo: Pipeline -> NetExecCollector (mock) -> Pydantic."""
        payload = pipeline.run_collector(
            collector_name="netexec",
            target="192.168.10.0/24",
            options={"mock": True},
        )

        assert isinstance(payload, IngestionPayload)
        assert payload.tool == "netexec"
        assert payload.target == "192.168.10.0/24"
        assert len(payload.entities) == 1

        host = payload.entities[0]
        assert isinstance(host, HostEntity)
        assert host.ips == ["192.168.10.20"]
        assert host.netbios_name == "FS01"
        assert host.fqdn == "fs01.corp.local"
        assert host.domain == "corp.local"
        assert host.smb_signing is False

    @pytest.mark.parametrize(
        "raw_signing, expected_bool",
        [
            (0, False),
            (1, True),
            (False, False),
            (True, True),
        ],
    )
    def test_map_normalizes_smb_signing_and_casing(self, raw_signing, expected_bool):
        """Verifica que 'signing' se convierta a bool y FQDN/domain a minúsculas."""
        collector = NetExecCollector()
        raw_rows = [
            {
                "ip": "10.0.0.5",
                "hostname": "WS-FINANCE",
                "domain": "ACME.CORP",
                "os": "Windows 11",
                "signing": raw_signing,
            }
        ]

        mapped = collector.map_to_common(target="10.0.0.0/24", raw_data=raw_rows)
        payload = IngestionPayload.model_validate(mapped)

        host = payload.entities[0]
        assert host.smb_signing is expected_bool
        assert host.fqdn == "ws-finance.acme.corp"
        assert host.domain == "acme.corp"

    def test_map_empty_results(self):
        """Un escaneo sin hosts vivos debe producir un IngestionPayload válido y vacío."""
        collector = NetExecCollector()
        mapped = collector.map_to_common(target="10.0.99.0/24", raw_data=[])
        payload = IngestionPayload.model_validate(mapped)

        assert payload.entities == []
        assert payload.relations == []

    def test_invalid_host_without_identifiers_fails_validation(self):
        """Pydantic debe rechazar un HostEntity que no tenga ningún identificador."""
        invalid_payload = {
            "tool": "netexec",
            "target": "192.168.10.0/24",
            "entities": [
                {
                    "entity_type": "host",
                    "ips": [],
                    "fqdn": None,
                    "netbios_name": None,
                    "sid": None,
                }
            ],
            "relations": [],
        }

        with pytest.raises(ValidationError, match="requiere al menos un identificador"):
            IngestionPayload.model_validate(invalid_payload)

    def test_extra_fields_are_forbidden(self):
        """Asegura que un typo o campo inesperado no pase silenciosamente al grafo."""
        bad_payload = {
            "tool": "netexec",
            "target": "192.168.10.0/24",
            "campo_inventado": "no_deberia_pasar",
            "entities": [],
            "relations": [],
        }

        with pytest.raises(ValidationError):
            IngestionPayload.model_validate(bad_payload)

    def test_extract_from_sqlite_fixture(self, mock_nxc_sqlite_db):
        """
        Prueba la extracción contra una SQLite real efímera.
        (Requiere que NetExecCollector.extract soporte options={'db_path': Path})
        """
        collector = NetExecCollector()
        raw_data = collector.extract(
            target="192.168.10.0/24",
            options={"db_path": mock_nxc_sqlite_db},
        )
        mapped = collector.map_to_common(target="192.168.10.0/24", raw_data=raw_data)
        payload = IngestionPayload.model_validate(mapped)

        assert len(payload.entities) == 2
        signing_by_ip = {h.ips[0]: h.smb_signing for h in payload.entities}
        assert signing_by_ip["192.168.10.10"] is True   # DC01 protegido
        assert signing_by_ip["192.168.10.20"] is False  # FS01 candidato a Relay