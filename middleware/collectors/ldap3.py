from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseCollector
from ..registry import CollectorRegistry


@CollectorRegistry.register
class Ldap3Collector(BaseCollector):
    name = "ldap3"

    def extract(self, target: str, options: Optional[Dict[str, Any]] = None) -> Any:
        opts: Dict[str, Any] = options or {}

        if opts.get("mock"):
            if "fixture_path" in opts:
                fixture_file = Path(opts["fixture_path"])
                return json.loads(fixture_file.read_text(encoding="utf-8"))

            return {
                "domain": target,
                "computers": [
                    {
                        "hostname": "DC01",
                        "fqdn": f"dc01.{target}".lower(),
                        "domain": target.lower(),
                        "os": "Windows Server 2022",
                        "sid": "S-1-5-21-1000-1001",
                    }
                ],
                "users": [
                    {
                        "sam_account_name": "svc_ldap",
                        "domain": target.lower(),
                        "sid": "S-1-5-21-1000-1105",
                        "enabled": True,
                        "spns": [f"LDAP/{target.lower()}"],
                        "dont_req_preauth": False,
                        "member_of": [f"Domain Users@{target.lower()}"],
                    }
                ],
            }

        if "raw_file" in opts:
            raw_path = Path(opts["raw_file"])
            if not raw_path.exists():
                return {"domain": target, "computers": [], "users": []}
            return json.loads(raw_path.read_text(encoding="utf-8"))

        # Extracción real mediante ldap3
        try:
            from ldap3 import ALL, Connection, NTLM, Server, SIMPLE
        except ImportError as exc:
            raise RuntimeError(
                "La librería 'ldap3' no está instalada en el entorno actual."
            ) from exc

        server_host = opts.get("server") or target
        port = int(opts.get("port", 636 if opts.get("use_ssl") else 389))
        use_ssl = bool(opts.get("use_ssl", False))
        base_dn = opts.get("base_dn") or self._domain_to_base_dn(
            opts.get("domain") or target
        )
        domain_name = (opts.get("domain") or target).lower()

        username = opts.get("username")
        password = opts.get("password", "")
        auth_method = (opts.get("auth") or "ntlm").lower()

        server = Server(server_host, port=port, use_ssl=use_ssl, get_info=ALL)

        conn_kwargs: Dict[str, Any] = {"auto_bind": True}
        if username:
            if auth_method == "simple":
                conn_kwargs["user"] = username
                conn_kwargs["password"] = password
                conn_kwargs["authentication"] = SIMPLE
            else:
                # Formato NTLM esperado: DOMINIO\usuario
                ntlm_user = username if "\\" in username else f"{domain_name}\\{username}"
                conn_kwargs["user"] = ntlm_user
                conn_kwargs["password"] = password
                conn_kwargs["authentication"] = NTLM

        computers_out: List[Dict[str, Any]] = []
        users_out: List[Dict[str, Any]] = []

        with Connection(server, **conn_kwargs) as conn:
            # 1. Consultar equipos (Computer accounts)
            conn.search(
                search_base=base_dn,
                search_filter="(objectClass=computer)",
                attributes=[
                    "cn",
                    "dNSHostName",
                    "operatingSystem",
                    "objectSid",
                ],
            )
            for entry in conn.entries:
                attrs = entry.entry_attributes_as_dict
                cn_val = self._first_str(attrs.get("cn"))
                fqdn_val = self._first_str(attrs.get("dNSHostName"))
                os_val = self._first_str(attrs.get("operatingSystem"))
                sid_val = self._first_str(attrs.get("objectSid"))
                computers_out.append(
                    {
                        "hostname": cn_val,
                        "fqdn": fqdn_val.lower() if fqdn_val else None,
                        "domain": domain_name,
                        "os": os_val,
                        "sid": sid_val,
                    }
                )

            # 2. Consultar usuarios (excluyendo cuentas de máquina con '$')
            conn.search(
                search_base=base_dn,
                search_filter="(&(objectCategory=person)(objectClass=user))",
                attributes=[
                    "sAMAccountName",
                    "userAccountControl",
                    "servicePrincipalName",
                    "objectSid",
                    "memberOf",
                ],
            )
            for entry in conn.entries:
                attrs = entry.entry_attributes_as_dict
                sam = self._first_str(attrs.get("sAMAccountName"))
                if not sam or sam.endswith("$"):
                    continue

                uac_raw = self._first_str(attrs.get("userAccountControl"))
                uac = int(uac_raw) if uac_raw and uac_raw.isdigit() else None

                enabled: Optional[bool] = None
                dont_req_preauth: Optional[bool] = None
                if uac is not None:
                    # UF_ACCOUNTDISABLE = 0x0002 (2)
                    enabled = not bool(uac & 0x0002)
                    # UF_DONT_REQUIRE_PREAUTH = 0x400000 (4194304)
                    dont_req_preauth = bool(uac & 0x400000)

                spns_raw = attrs.get("servicePrincipalName") or []
                spns = [str(x) for x in spns_raw if x]

                groups_raw = attrs.get("memberOf") or []
                member_of = [self._cn_from_dn(str(dn)) for dn in groups_raw if dn]

                users_out.append(
                    {
                        "sam_account_name": sam,
                        "domain": domain_name,
                        "sid": self._first_str(attrs.get("objectSid")),
                        "enabled": enabled,
                        "spns": spns,
                        "dont_req_preauth": dont_req_preauth,
                        "member_of": member_of,
                    }
                )

        return {
            "domain": domain_name,
            "computers": computers_out,
            "users": users_out,
        }

    def map_to_common(self, target: str, raw_data: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = raw_data if isinstance(raw_data, dict) else {}
        entities: List[Dict[str, Any]] = []
        relations: List[Dict[str, Any]] = []

        default_domain = (data.get("domain") or target or "").strip().lower() or None

        for comp in data.get("computers", []):
            hostname = (comp.get("hostname") or "").strip() or None
            fqdn = (comp.get("fqdn") or "").strip().lower() or None
            domain = (comp.get("domain") or default_domain or "").strip().lower() or None
            sid = (comp.get("sid") or "").strip() or None
            ips = list(comp.get("ips") or [])

            if not fqdn and hostname and domain:
                fqdn = f"{hostname}.{domain}".lower()

            if not any([ips, fqdn, hostname, sid]):
                continue

            entities.append(
                {
                    "entity_type": "host",
                    "ips": ips,
                    "fqdn": fqdn,
                    "netbios_name": hostname,
                    "sid": sid,
                    "os": comp.get("os"),
                    "domain": domain,
                }
            )

        for usr in data.get("users", []):
            sam = (usr.get("sam_account_name") or "").strip()
            user_domain = (usr.get("domain") or default_domain or "").strip().lower()
            if not sam or not user_domain:
                continue

            entities.append(
                {
                    "entity_type": "user",
                    "sam_account_name": sam,
                    "domain": user_domain,
                    "sid": usr.get("sid"),
                    "enabled": usr.get("enabled"),
                    "spns": list(usr.get("spns") or []),
                    "dont_req_preauth": usr.get("dont_req_preauth"),
                }
            )

            user_ref = f"{user_domain}\\{sam}"
            for grp in usr.get("member_of") or []:
                grp_clean = str(grp).strip()
                if grp_clean:
                    relations.append(
                        {
                            "source_ref": user_ref,
                            "target_ref": grp_clean,
                            "relation_type": "MEMBER_OF",
                            "properties": {
                                "source": self.name,
                            },
                        }
                    )

        return {
            "tool": self.name,
            "target": target,
            "entities": entities,
            "relations": relations,
        }

    @staticmethod
    def _domain_to_base_dn(domain: str) -> str:
        clean = domain.strip().lower()
        if "=" in clean:
            return clean
        parts = [p for p in clean.split(".") if p]
        if not parts:
            return ""
        return ",".join(f"DC={p}" for p in parts)

    @staticmethod
    def _first_str(value: Any) -> Optional[str]:
        if isinstance(value, list):
            return str(value[0]) if value else None
        if value is None:
            return None
        return str(value)

    @staticmethod
    def _cn_from_dn(dn: str) -> str:
        first_part = dn.split(",", 1)[0]
        if "=" in first_part:
            return first_part.split("=", 1)[1].strip()
        return first_part.strip()