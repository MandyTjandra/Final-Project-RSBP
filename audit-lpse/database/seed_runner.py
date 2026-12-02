"""
AuditLPSE Neo4j Seed Runner
---------------------------
Automatically loads database/seed_neo4j.cypher into a Neo4j instance
(local Docker Neo4j 5 Community, Neo4j Desktop, or Neo4j AuraDB Free).

Usage:
    python database/seed_runner.py            # resets DB & executes seed_neo4j.cypher
    python database/seed_runner.cypher --no-reset
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
CYPHER_FILE = BASE_DIR / "seed_neo4j.cypher"


def load_env() -> None:
    for candidate in [PROJECT_ROOT / "backend" / ".env", PROJECT_ROOT / ".env"]:
        if candidate.exists():
            load_dotenv(candidate)
            break


def parse_cypher_statements(script: str) -> list[str]:
    statements: list[str] = []
    buffer: list[str] = []
    for raw_line in script.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        buffer.append(raw_line)
        if stripped.endswith(";"):
            stmt = "\n".join(buffer).strip()
            if stmt.endswith(";"):
                stmt = stmt[:-1].strip()
            if stmt:
                statements.append(stmt)
            buffer.clear()
    if buffer:
        stmt = "\n".join(buffer).strip()
        if stmt:
            statements.append(stmt)
    return statements


def seed_database(reset: bool = True) -> None:
    load_env()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "auditlpse123")
    database = os.getenv("NEO4J_DATABASE", "neo4j")

    if not CYPHER_FILE.exists():
        print(f"[Error] {CYPHER_FILE} not found. Run database/generate_dataset.py first.")
        sys.exit(1)

    statements = parse_cypher_statements(CYPHER_FILE.read_text(encoding="utf-8"))
    print(f"[Seed] Connecting to {uri} (database={database})...")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        driver.verify_connectivity()
        with driver.session(database=database) as session:
            if reset:
                print("[Seed] Clearing existing graph data (MATCH (n) DETACH DELETE n)...")
                session.run("MATCH (n) DETACH DELETE n").consume()

            constraint_stmts = [s for s in statements if s.upper().startswith("CREATE CONSTRAINT")]
            data_stmts = [s for s in statements if not s.upper().startswith("CREATE CONSTRAINT")]

            for stmt in constraint_stmts:
                session.run(stmt).consume()
            print(f"[Seed] Applied {len(constraint_stmts)} schema constraints.")

            # Execute data statements inside explicit write transactions in batches
            batch_size = 50
            for i in range(0, len(data_stmts), batch_size):
                batch = data_stmts[i : i + batch_size]

                def run_batch(tx, stmts=batch):
                    for s in stmts:
                        tx.run(s).consume()

                session.execute_write(run_batch)

            node_count = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rel_count = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
            label_count = session.run("CALL db.labels() YIELD label RETURN count(label) AS c").single()["c"]
            reltype_count = session.run("CALL db.relationshipTypes() YIELD relationshipType RETURN count(relationshipType) AS c").single()["c"]

            print(
                f"[Seed] Done! Database now has {node_count} nodes, {rel_count} relationships, "
                f"{label_count} labels, {reltype_count} relationship types."
            )
    finally:
        driver.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Neo4j with AuditLPSE dataset.")
    parser.add_argument("--no-reset", action="store_true", help="Do not wipe existing nodes before seeding.")
    args = parser.parse_args()
    seed_database(reset=not args.no_reset)
