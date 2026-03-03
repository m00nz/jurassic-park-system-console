import sqlite3
import os
import yaml


class StateManager:
    def __init__(self, db_path, defaults_path):
        self.db_path = db_path
        self.defaults_path = defaults_path
        self._init_db()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        conn = self._conn()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS state "
            "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.commit()
        count = conn.execute("SELECT COUNT(*) FROM state").fetchone()[0]
        if count == 0:
            self._seed(conn)
        conn.close()

    def _seed(self, conn):
        with open(self.defaults_path) as f:
            defaults = yaml.safe_load(f)

        rows = []
        for zone_key, zone_data in defaults.get("zones", {}).items():
            for prop in ("display_name", "gate", "power", "system"):
                if prop in zone_data:
                    rows.append((f"zone.{zone_key}.{prop}", str(zone_data[prop])))

        for sys_key, sys_data in defaults.get("infrastructure", {}).items():
            for prop, value in sys_data.items():
                rows.append((f"infra.{sys_key}.{prop}", str(value)))

        for cfg_key, cfg_value in defaults.get("config", {}).items():
            rows.append((f"config.{cfg_key}", str(cfg_value)))

        conn.executemany(
            "INSERT OR REPLACE INTO state (key, value) VALUES (?, ?)", rows
        )
        conn.commit()

    def get(self, key, default=None):
        conn = self._conn()
        row = conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
        conn.close()
        return row[0] if row else default

    def set(self, key, value):
        conn = self._conn()
        conn.execute(
            "INSERT OR REPLACE INTO state (key, value) VALUES (?, ?)",
            (key, str(value)),
        )
        conn.commit()
        conn.close()

    def get_prefix(self, prefix):
        conn = self._conn()
        rows = conn.execute(
            "SELECT key, value FROM state WHERE key LIKE ?", (prefix + "%",)
        ).fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def get_all(self):
        conn = self._conn()
        rows = conn.execute("SELECT key, value FROM state").fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def reset(self):
        conn = self._conn()
        conn.execute("DELETE FROM state")
        self._seed(conn)
        conn.close()
