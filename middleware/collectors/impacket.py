from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseCollector
from ..registry import CollectorRegistry


@CollectorRegistry.register
class ImpacketCollector(BaseCollector):
    name = "impacket"

    def extract(self, target: str, options: Optional[Dict[str, Any]] = None) -> Any:
        opts: Dict[str, Any] = options or {}

        if opts.get("mock"):
            if "fixture_path" in opts:
                fixture_file = Path(opts["fixture_path"])
                return json.loads(fixture_file.read_text(encoding="utf-8"))

            return {
                "hosts": [
                    {
                        "ip": "192.168.10.10",
                        "hostname": "DC01",
                        "domain": "CORP.LOCAL",
                        "os": "Windows Server 2022",
                        "signing": True,
                        "shares": ["ADMIN$", "C$", "SYSVOL", "NETLOGON"],
                        "sessions": [
                            {
                                "user": "svc_sql",
                                "domain": "CORP.LOCAL",
                                "client_ip": "192.168.10.20",
                            }
                        ],
                    }
                ],
                "users": [
                    {
                        "sam_account_name": "svc_sql",
                        "domain": "CORP.LOCAL",
                        "enabled": True,
                        "spns": ["MSSQLSvc/dc01.corp.local:1433"],
                        "dont_req_preauth": False,
                    }
                ],
                "services": [
                    {
                        "host_ref": "192.168.10.10",
                        "port": 445,
                        "protocol": "tcp",
                        "name": "smb",
                        "version": "SMB2/3",
                    }
                ],
            }

        if "raw_file" in opts:
            raw_path = Path(opts["raw_file"])
            if not raw_path.exists():
                return {"hosts": [], "users": [], "services": []}
            return json.loads(raw_path.read_text(encoding="utf-8"))

        # Extracción real mediante Impacket SMBConnection
        try:
            from impacket.smbconnection import SMBConnection
        except ImportError as exc:
            raise RuntimeError(
                "La librería 'impacket' no está instalada en el entorno actual."
            ) from exc

        remote_host = opts.get("host") or target
        port = int(opts.get("port", 445))
        timeout = int(opts.get("timeout", 10))
        username = opts.get("username", "")
        password = opts.get("password", "")
        domain = opts.get("domain", "")
        lmhash = opts.get("lmhash", "")
        nthash = opts.get("nthash", "")

        conn = SMBConnection(remote_host, remote_host, sess_port=port, timeout=timeout)
        try:
            conn.login(
                user=username,
                password=password,
                domain=domain,
                lmhash=lmhash,
                nthash=nthash,
            )

            server_name = conn.getServerName() or ""
            server_domain = conn.getServerDomain() or domain
            server_os = conn.getServerOS() or ""
            signing_required = bool(conn.isSigningRequired())

            shares_list: List[str] = []
            try:
                for share in conn.listShares():
                    share_name = share.get("shi1_netname", "").rstrip("\x00")
                    if share_name:
                        shares_list.append(share_name)
            except Exception:
                # Si la sesión no tiene permisos para listar shares, no abortamos el host
                pass

            resolved_ip = remote_host
            try:
                resolved_ip = socket.gethostbyname(remote_host)
            except OSError:
                pass

            return {
                "hosts": [
                    {
                        "ip": resolved_ip,
                        "hostname": server_name,
                        "domain": server_domain,
                        "os": server_os,
                        "signing": signing_required,
                        "shares": shares_list,
                        "sessions": [],
                    }
                ],
                "users": [],
                "services": [
                    {
                        "host_ref": resolved_ip,
                        "port": port,
                        "protocol": "tcp",
                        "name": "smb",
                        "version": server_os or None,
                    }
                ],
            }
        finally:
            try:
                conn.logoff()
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass

    def map_to_common(self, target: str, raw_data: Any) -> Dict[str, Any]:
        data: Dict[str, Any] = raw_data if isinstance(raw_data, dict) else {}
        entities: List[Dict[str, Any]] = []
        relations: List[Dict[str, Any]] = []

        for h in data.get("hosts", []):
            ip = h.get("ip")
            hostname = (h.get("hostname") or "").strip() or None
            domain_raw = (h.get("domain") or "").strip()
            domain = domain_raw.lower() if domain_raw else None

            fqdn: Optional[str] = None
            if hostname and domain:
                fqdn = f"{hostname}.{domain}".lower()
            elif hostname:
                fqdn = hostname.lower()

            ips: List[str] = [ip] if ip else []
            host_ref = ip or fqdn or hostname or h.get("sid") or target

            entities.append(
                {
                    "entity_type": "host",
                    "ips": ips,
                    "fqdn": fqdn,
                    "netbios_name": hostname,
                    "sid": h.get("sid"),
                    "os": h.get("os"),
                    "domain": domain,
                    "smb_signing": bool(h["signing"]) if h.get("signing") is not None else None,
                    "raw_metadata": {
                        "shares": h.get("shares", []),
                    },
                }
            )

            for sess in h.get("sessions", []):
                sess_user = (sess.get("user") or "").strip()
                sess_domain = ((sess.get("domain") or domain or "")).strip().lower()
                client_ip = (sess.get("client_ip") or "").strip()
                if sess_user and client_ip:
                    user_ref = f"{sess_domain}\\{sess_user}" if sess_domain else sess_user
                    relations.append(
                        {
                            "source_ref": user_ref,
                            "target_ref": client_ip,
                            "relation_type": "HAS_SESSION",
                            "properties": {
                                "observed_on_host": host_ref,
                            },
                        }
                    )

        for u in data.get("users", []):
            sam = (u.get("sam_account_name") or "").strip()
            user_domain = (u.get("domain") or "").strip().lower()
            if not sam or not user_domain:
                continue

            entities.append(
                {
                    "entity_type": "user",
                    "sam_account_name": sam,
                    "domain": user_domain,
                    "sid": u.get("sid"),
                    "enabled": u.get("enabled"),
                    "spns": list(u.get("spns", [])),
                    "dont_req_preauth": u.get("dont_req_preauth"),
                }
            )

        for svc in data.get("services", []):
            host_ref = (svc.get("host_ref") or "").strip()
            port = svc.get("port")
            name = (svc.get("name") or "").strip()
            if not host_ref or port is None or not name:
                continue

            protocol = svc.get("protocol", "tcp")
            if protocol not in ("tcp", "udp"):
                protocol = "tcp"

            entities.append(
                {
                    "entity_type": "service",
                    "host_ref": host_ref,
                    "port": int(port),
                    "protocol": protocol,
                    "name": name,
                    "version": svc.get("version"),
                }
            )

            relations.append(
                {
                    "source_ref": host_ref,
                    "target_ref": f"{host_ref}:{int(port)}",
                    "relation_type": "EXPOSES_SERVICE",
                    "properties": {
                        "protocol": protocol,
                        "service": name,
                    },
                }
            )

        return {
            "tool": self.name,
            "target": target,
            "entities": entities,
            "relations": relations,
        }