from pathlib import Path

from middleware.collectors.impacket import ImpacketCollector
from middleware.registry import CollectorRegistry
from middleware.schemas.entities import HostEntity, ServiceEntity, UserEntity
from middleware.schemas.payload import IngestionPayload


class TestImpacketCollector:
    def test_collector_is_registered(self):
        collector = CollectorRegistry.get("impacket")
        assert isinstance(collector, ImpacketCollector)
        assert collector.name == "impacket"

    def test_pipeline_mock_execution(self, pipeline):
        payload = pipeline.run_collector(
            collector_name="impacket",
            target="192.168.10.0/24",
            options={"mock": True},
        )

        assert isinstance(payload, IngestionPayload)
        assert payload.tool == "impacket"
        assert payload.target == "192.168.10.0/24"

        hosts = [e for e in payload.entities if isinstance(e, HostEntity)]
        users = [e for e in payload.entities if isinstance(e, UserEntity)]
        services = [e for e in payload.entities if isinstance(e, ServiceEntity)]

        assert len(hosts) == 1
        assert hosts[0].fqdn == "dc01.corp.local"
        assert hosts[0].smb_signing is True
        assert hosts[0].raw_metadata["shares"] == ["ADMIN$", "C$", "SYSVOL", "NETLOGON"]

        assert len(users) == 1
        assert users[0].sam_account_name == "svc_sql"
        assert users[0].domain == "corp.local"

        assert len(services) == 1
        assert services[0].port == 445

        rel_types = {r.relation_type for r in payload.relations}
        assert "HAS_SESSION" in rel_types
        assert "EXPOSES_SERVICE" in rel_types

    def test_extract_from_json_fixture(self, pipeline):
        fixture_path = (
            Path(__file__).resolve().parents[1]
            / "fixtures"
            / "impacket"
            / "sample_raw.json"
        )
        payload = pipeline.run_collector(
            collector_name="impacket",
            target="192.168.10.15",
            options={"raw_file": str(fixture_path)},
        )

        hosts = [e for e in payload.entities if isinstance(e, HostEntity)]
        users = [e for e in payload.entities if isinstance(e, UserEntity)]

        assert len(hosts) == 1
        assert hosts[0].ips == ["192.168.10.15"]
        assert hosts[0].smb_signing is False

        assert len(users) == 1
        assert users[0].dont_req_preauth is True