"""
AuditLPSE Neo4j Driver Wrapper
------------------------------
Provides connection pooling, safe read-only Cypher guardrails,
JSON serialization of Neo4j graph types, and automatic subgraph extraction.
"""

from __future__ import annotations

import os
import re
from contextlib import contextmanager
from datetime import date, datetime, time
from pathlib import Path
from typing import Any, Generator

from dotenv import load_dotenv
from neo4j import Driver, GraphDatabase, Session
from neo4j.graph import Node, Path as NeoPath, Relationship
from neo4j.time import Date, DateTime, Duration, Time

# Load .env from backend/ or project root if present
_BACKEND_DIR = Path(__file__).resolve().parent
for _env_path in [_BACKEND_DIR / ".env", _BACKEND_DIR.parent / ".env"]:
    if _env_path.exists():
        load_dotenv(_env_path)
        break

# Write/admin keywords blocked in read-only live Cypher sandbox
_FORBIDDEN_CYPHER_RE = re.compile(
    r"\b(CREATE|DELETE|DETACH|SET|REMOVE|DROP|MERGE|FOREACH|ALTER|GRANT|REVOKE|DENY|TERMINATE)\b"
    r"|\bLOAD\s+CSV\b"
    r"|\bCALL\s+(dbms|apoc\.cypher|gds\.graph\.drop|gds\.graph\.project)\b",
    re.IGNORECASE,
)

SUSPICIOUS_REL_TYPES = {
    "TERAFILIASI_KELUARGA",
    "SUBKONTRAK_KE",
    "TERINDIKASI_KONFLIK_KEPENTINGAN",
    "PUPPET_BIDDER_OF",
}


class UnsafeCypherError(ValueError):
    """Raised when a user-submitted Cypher query attempts write/admin operations."""


def strip_comments_and_strings(cypher: str) -> str:
    """Remove Cypher comments and string literals before checking for write keywords."""
    # Remove block comments /* ... */
    cleaned = re.sub(r"/\*.*?\*/", " ", cypher, flags=re.DOTALL)
    # Remove line comments // ...
    cleaned = re.sub(r"//[^\n]*", " ", cleaned)
    # Remove single-quoted and double-quoted strings
    cleaned = re.sub(r"'(?:\\.|[^'\\])*'", "''", cleaned)
    cleaned = re.sub(r'"(?:\\.|[^"\\])*"', '""', cleaned)
    return cleaned


def validate_read_only_cypher(cypher: str) -> None:
    """Validate that a Cypher query is strictly read-only."""
    if not cypher or not cypher.strip():
        raise UnsafeCypherError("Query Cypher tidak boleh kosong.")
    sanitized = strip_comments_and_strings(cypher)
    match = _FORBIDDEN_CYPHER_RE.search(sanitized)
    if match:
        raise UnsafeCypherError(
            f"Operasi '{match.group(0).upper()}' diblokir: sandbox hanya mengizinkan query read-only (MATCH/RETURN/WITH/CALL)."
        )


def serialize_value(val: Any) -> Any:
    """Convert Neo4j types into JSON-safe Python primitives."""
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, (Date, DateTime, Time, date, datetime, time)):
        return val.isoformat()
    if isinstance(val, Duration):
        return str(val)
    if isinstance(val, Node):
        return {
            "_type": "node",
            "id": val.element_id,
            "labels": list(val.labels),
            "properties": {k: serialize_value(v) for k, v in dict(val).items()},
        }
    if isinstance(val, Relationship):
        return {
            "_type": "relationship",
            "id": val.element_id,
            "type": val.type,
            "start": val.start_node.element_id,
            "end": val.end_node.element_id,
            "properties": {k: serialize_value(v) for k, v in dict(val).items()},
        }
    if isinstance(val, NeoPath):
        return {
            "_type": "path",
            "nodes": [serialize_value(n) for n in val.nodes],
            "relationships": [serialize_value(r) for r in val.relationships],
        }
    if isinstance(val, list):
        return [serialize_value(item) for item in val]
    if isinstance(val, dict):
        return {str(k): serialize_value(v) for k, v in val.items()}
    return str(val)


def pick_primary_label(labels: list[str]) -> str:
    priority = [
        "RekomendasiVendor",
        "InstansiPemerintah",
        "PaketTender",
        "Penyedia",
        "PejabatPengadaan",
        "Direktur",
        "Komisaris",
        "Individu",
        "AlamatKantor",
        "KontraktorKonstruksi",
        "PenyediaIT",
        "Organisasi",
        "Aktor",
        "Pengadaan",
        "EntitasPendukung",
    ]
    for p in priority:
        if p in labels:
            return p
    return labels[-1] if labels else "Node"


def pick_display_name(labels: list[str], props: dict[str, Any], fallback_id: str) -> str:
    for key in ["nama_perusahaan", "nama_paket", "nama_instansi", "nama", "alamat_lengkap", "kode_rup", "id_penyedia"]:
        if key in props and props[key]:
            return str(props[key])
    return fallback_id


def extract_graph_from_records(raw_records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Walk Neo4j records and collect unique nodes and relationships for force-graph rendering."""
    nodes_by_id: dict[str, dict[str, Any]] = {}
    links_by_id: dict[str, dict[str, Any]] = {}

    def register_node(n: Node) -> None:
        nid = n.element_id
        if nid in nodes_by_id:
            return
        labels = list(n.labels)
        props = {k: serialize_value(v) for k, v in dict(n).items()}
        nodes_by_id[nid] = {
            "id": nid,
            "labels": labels,
            "primaryLabel": pick_primary_label(labels),
            "name": pick_display_name(labels, props, nid),
            "properties": props,
        }

    def register_rel(r: Relationship) -> None:
        register_node(r.start_node)
        register_node(r.end_node)
        rid = r.element_id
        if rid in links_by_id:
            return
        props = {k: serialize_value(v) for k, v in dict(r).items()}
        suspicious = r.type in SUSPICIOUS_REL_TYPES
        if r.type == "BERKANTOR_DI" and props.get("status_sewa") in {"Virtual Office", "Ruko Bersama"}:
            suspicious = True
        links_by_id[rid] = {
            "id": rid,
            "source": r.start_node.element_id,
            "target": r.end_node.element_id,
            "type": r.type,
            "properties": props,
            "suspicious": suspicious,
        }

    def walk(obj: Any) -> None:
        if isinstance(obj, Node):
            register_node(obj)
        elif isinstance(obj, Relationship):
            register_rel(obj)
        elif isinstance(obj, NeoPath):
            for n in obj.nodes:
                register_node(n)
            for r in obj.relationships:
                register_rel(r)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
        elif isinstance(obj, dict):
            for v in obj.values():
                walk(v)

    for rec in raw_records:
        walk(rec)

    return {
        "nodes": list(nodes_by_id.values()),
        "links": list(links_by_id.values()),
    }


def format_tabular_records(raw_records: list[dict[str, Any]], exclude_keys: set[str] | None = None) -> list[dict[str, Any]]:
    """Convert raw Neo4j records to flat/clean tabular JSON rows (omitting internal graph collection columns)."""
    excluded = exclude_keys or {"_graph_nodes", "_graph_rels", "_paths"}
    rows: list[dict[str, Any]] = []
    for rec in raw_records:
        row: dict[str, Any] = {}
        for k, v in rec.items():
            if k in excluded or k.startswith("_"):
                continue
            if isinstance(v, (Node, Relationship, NeoPath)):
                # Summarize graph objects cleanly if a live user query returns nodes/paths directly
                serialized = serialize_value(v)
                if isinstance(v, Node):
                    props = serialized["properties"]
                    row[k] = pick_display_name(serialized["labels"], props, serialized["id"])
                elif isinstance(v, Relationship):
                    row[k] = f"[:{serialized['type']}]"
                else:
                    row[k] = f"Path({len(serialized['nodes'])} nodes, {len(serialized['relationships'])} rels)"
            else:
                row[k] = serialize_value(v)
        rows.append(row)
    return rows


class Neo4jClient:
    """Thread-safe Neo4j driver wrapper with connection pooling."""

    def __init__(self) -> None:
        self.uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "auditlpse123")
        self.database = os.getenv("NEO4J_DATABASE", "neo4j")
        self._driver: Driver | None = None

    def get_driver(self) -> Driver:
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=50,
                connection_timeout=10.0,
            )
        return self._driver

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()
            self._driver = None

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        driver = self.get_driver()
        with driver.session(database=self.database) as sess:
            yield sess

    def health_check(self) -> dict[str, Any]:
        try:
            driver = self.get_driver()
            driver.verify_connectivity()
            with self.session() as sess:
                res = sess.run("MATCH (n) RETURN count(n) AS nodes").single()
                rel_res = sess.run("MATCH ()-[r]->() RETURN count(r) AS rels").single()
                return {
                    "connected": True,
                    "uri": self.uri,
                    "database": self.database,
                    "nodes": res["nodes"] if res else 0,
                    "relationships": rel_res["rels"] if rel_res else 0,
                }
        except Exception as exc:
            return {
                "connected": False,
                "uri": self.uri,
                "database": self.database,
                "error": str(exc),
            }

    def run_read_query(self, cypher: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a read-only Cypher query and return tabular records + extracted subgraph."""
        validate_read_only_cypher(cypher)
        params = params or {}

        def _tx_work(tx):
            result = tx.run(cypher, **params)
            return [dict(record) for record in result]

        with self.session() as sess:
            raw_records = sess.execute_read(_tx_work)

        graph = extract_graph_from_records(raw_records)
        records = format_tabular_records(raw_records)
        return {
            "records": records,
            "graph": graph,
            "row_count": len(records),
        }

    def run_write_query(
        self,
        cypher: str,
        params: dict[str, Any] | None = None,
        cleanup_fn: Any = None,
    ) -> dict[str, Any]:
        """Execute a trusted server-side write Cypher query (e.g., MERGE inferred edges)."""
        params = params or {}

        def _tx_work(tx):
            result = tx.run(cypher, **params)
            records_raw = [dict(record) for record in result]
            if cleanup_fn is not None:
                cleanup_fn(tx, records_raw)
            return records_raw

        with self.session() as sess:
            raw_records = sess.execute_write(_tx_work)

        graph = extract_graph_from_records(raw_records)
        records = format_tabular_records(raw_records)
        return {
            "records": records,
            "graph": graph,
            "row_count": len(records),
        }


neo4j_client = Neo4jClient()
