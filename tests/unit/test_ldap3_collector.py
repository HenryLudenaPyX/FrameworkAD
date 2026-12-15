from pathlib import Path

from middleware.collectors.ldap3 import Ldap3Collector
from middleware.registry import CollectorRegistry
from middleware.schemas.entities import HostEntity, UserEntity
from middleware.schemas.payload import IngestionPayload


class TestLdap3Collector:
    def test_collector_is_registered(self):
        collector = CollectorRegistry.get("ldap3")
        assert isinstance(collector, Ldap3Collector)
        assert collector.name == "ldap3"

    def test_pipeline_mock_execution(self, pipeline):
        payload = pipeline.run_collector(
            collector_name="ldap3",
            target="corp.local",
            options={"mock": True},
        )

        assert isinstance(payload, IngestionPayload)
        assert payload.tool == "ldap3"
        assert payload.target == "corp.local"

        hosts = [e for e in payload.entities if isinstance(e, HostEntity)]
        users = [e for e in payload.entities if isinstance(e, UserEntity)]

        assert len(hosts) == 1
        assert hosts[0].fqdn == "dc01.corp.local"
        assert hosts[0].domain == "corp.local"

        assert len(users) == 1
        assert users[0].sam_account_name == "svc_ldap"
        assert users[0].spns == ["LDAP/corp.local"]

        assert len(payload.relations) == 1
        assert payload.relations[0].relation_type == "MEMBER_OF"

    def test_extract_from_json_fixture(self, pipeline):
        fixture_path = (
            Path(__file__).resolve().parents[1]
            / "fixtures"
            / "ldap3"
            / "sample_raw.json"
        )
        payload = pipeline.run_collector(
            collector_name="ldap3",
            target="corp.local",
            options={"raw_file": str(fixture_path)},
        )

        users = [e for e in payload.entities if isinstance(e, UserEntity)]
        assert len(users) == 1
        assert users[0].sam_account_name == "asrep_user"
        assert users[0].dont_req_preauth is True

        member_rels = [r for r in payload.relations if r.relation_type == "MEMBER_OF"]
        assert len(member_rels) == 2
        assert {r.target_ref for r in member_rels} == {"Domain Users", "HelpDesk"}