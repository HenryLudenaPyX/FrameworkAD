# tests/conftest.py
import sqlite3
from pathlib import Path
import pytest

from middleware.pipeline import MiddlewarePipeline
import middleware.collectors.netexec  # Asegura el registro del colector


@pytest.fixture
def pipeline() -> MiddlewarePipeline:
    return MiddlewarePipeline()


@pytest.fixture
def mock_nxc_sqlite_db(tmp_path: Path) -> Path:
    """Crea una base de datos SQLite temporal que replica el workspace SMB de NetExec."""
    db_file = tmp_path / "smb_mock.db"
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE hosts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT,
            hostname TEXT,
            domain TEXT,
            os TEXT,
            signing BOOLEAN
        )
    """)
    cursor.executemany(
        "INSERT INTO hosts (ip, hostname, domain, os, signing) VALUES (?, ?, ?, ?, ?)",
        [
            ("192.168.10.10", "DC01", "CORP.LOCAL", "Windows Server 2022", 1),
            ("192.168.10.20", "FS01", "CORP.LOCAL", "Windows Server 2019", 0),
        ],
    )
    conn.commit()
    conn.close()
    return db_file