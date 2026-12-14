# middleware/collectors/netexec.py
from typing import Any, Dict, Optional
from .base import BaseCollector
from ..registry import CollectorRegistry
import sqlite3
from pathlib import Path
import subprocess


@CollectorRegistry.register
class NetExecCollector(BaseCollector):
    name = "netexec"

    def extract(self, target: str, options: Optional[Dict[str, Any]] = None) -> Any:
        opts = options or {}

        if opts.get("mock"):
            return [
                {
                    "ip": "192.168.10.20",
                    "hostname": "FS01",
                    "domain": "CORP.LOCAL",
                    "os": "Windows Server 2019",
                    "signing": False,
                }
            ]

        # Si no nos pasan una DB de prueba, ejecutamos NetExec en vivo
        if "db_path" in opts:
            db_path = Path(opts["db_path"])
        else:
            binary = opts.get("binary", "nxc")  # Usa "netexec" si ese es tu comando
            timeout = opts.get("timeout", 60)
            subprocess.run(
                [binary, "smb", target],
                capture_output=True,
                text=True,
                check=False,
                timeout=timeout,
            )
            db_path = Path.home() / ".nxc" / "workspaces" / "default" / "smb.db"
    
        if not db_path.exists():
            return []
    
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT ip, hostname, domain, os, signing FROM hosts"
            ).fetchall()
    
        return [dict(row) for row in rows]

    def map_to_common(self, target: str, raw_data: Any) -> Dict[str, Any]:
        entities = []
        for row in raw_data:
            entities.append(
                {
                    "entity_type": "host",
                    "ips": [row["ip"]],
                    "netbios_name": row["hostname"],
                    "fqdn": f"{row['hostname']}.{row['domain']}".lower(),
                    "domain": row["domain"].lower(),
                    "os": row["os"],
                    "smb_signing": row["signing"],
                }
            )
        return {
            "tool": self.name,
            "target": target,
            "entities": entities,
            "relations": [],
        }