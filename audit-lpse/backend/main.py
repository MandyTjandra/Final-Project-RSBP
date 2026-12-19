"""
AuditLPSE FastAPI Server
------------------------
Provides REST API endpoints for the Forensic Procurement Intelligence Dashboard:
  - Health & Neo4j connectivity check
  - Dashboard KPI summary
  - Graph Explorer (overview + tender ego-network)
  - 12 Vital Audit Queries (/api/queries/1..12; Q6/Q9/Q12 auto-MERGE + reset)
  - Live Read-Only Cypher Sandbox (/api/queries/live-cypher)
  - Graph Reasoning Algorithms Summary
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from neo4j.exceptions import Neo4jError
from pydantic import BaseModel, Field

from neo4j_client import UnsafeCypherError, neo4j_client
from queries import (
    VITAL_QUERIES_META,
    compute_query_7_composite_risk,
    execute_vital_query,
    get_graph_algorithms_summary,
    reset_vital_query,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    neo4j_client.close()


app = FastAPI(
    title="AuditLPSE API",
    description="Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik berbasis Neo4j Graph Database",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LiveCypherRequest(BaseModel):
    cypher: str = Field(..., min_length=5, description="Read-only Cypher query")
    params: dict[str, Any] = Field(default_factory=dict)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    status = neo4j_client.health_check()
    return {
        "status": "ok" if status.get("connected") else "degraded",
        "neo4j": status,
    }


@app.get("/api/stats")
def dashboard_stats() -> dict[str, Any]:
    try:
        kpi_res = neo4j_client.run_read_query(
            """
            MATCH (t:PaketTender)
            WITH count(t) AS total_tenders,
                 coalesce(sum(t.nilai_pagu), 0) AS total_pagu,
                 coalesce(sum(t.nilai_hps), 0) AS total_hps
            MATCH (v:Penyedia)
            WITH total_tenders, total_pagu, total_hps, count(v) AS total_vendors
            MATCH (n)
            WITH total_tenders, total_pagu, total_hps, total_vendors, count(n) AS total_nodes
            MATCH ()-[r]->()
            RETURN total_tenders, total_pagu, total_hps, total_vendors, total_nodes, count(r) AS total_relationships
            """
        )
        base = kpi_res["records"][0] if kpi_res["records"] else {}

        # Flagged tenders: cover bidding OR COI OR pass-through subcontracting
        flagged_res = neo4j_client.run_read_query(
            """
            MATCH (t:PaketTender)
            WHERE EXISTS {
              MATCH (v1:Penyedia)-[:MENGAJUKAN_PENAWARAN]->(t)<-[:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
              WHERE v1.id_penyedia < v2.id_penyedia
                AND (
                  EXISTS { (v1)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v2) }
                  OR EXISTS { (v1)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(v2) }
                )
            }
            OR EXISTS {
              MATCH (p:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t)<-[:MEMENANGKAN]-(:Penyedia)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(a:Individu)
              WHERE EXISTS { (p)-[:TERAFILIASI_KELUARGA*1..3]-(a) }
            }
            OR EXISTS {
              MATCH (w:Penyedia)-[:MEMENANGKAN]->(t)<-[:MENGAJUKAN_PENAWARAN]-(l:Penyedia)
              MATCH (w)-[sub:SUBKONTRAK_KE]->(l)
              WHERE sub.persentase_kontrak > 60.0
            }
            RETURN count(DISTINCT t) AS flagged_tenders_count,
                   coalesce(sum(t.nilai_hps), 0) AS flagged_value_idr
            """
        )
        flagged = flagged_res["records"][0] if flagged_res["records"] else {}

        q7 = compute_query_7_composite_risk()
        high_risk_vendors = [r for r in q7["records"] if r["fraud_risk_score"] >= 45]
        wcc_clusters = {r["wcc_cluster_size"] for r in q7["records"] if r["wcc_cluster_size"] > 5}

        # Count distinct collusion clusters from WCC components (>5 nodes)
        q1 = execute_vital_query(1)
        q4 = execute_vital_query(4)

        return {
            "total_tenders": base.get("total_tenders", 0),
            "total_vendors": base.get("total_vendors", 0),
            "total_budget_idr": base.get("total_pagu", 0),
            "total_hps_idr": base.get("total_hps", 0),
            "flagged_tenders_count": flagged.get("flagged_tenders_count", 0),
            "flagged_value_idr": flagged.get("flagged_value_idr", 0),
            "collusion_clusters": max(len(wcc_clusters), len(q4["records"]) + 3 if q1["row_count"] > 0 else 0),
            "high_risk_vendors_count": len(high_risk_vendors),
            "total_nodes": base.get("total_nodes", 0),
            "total_relationships": base.get("total_relationships", 0),
            "algorithm_engine": q7["engine"],
        }
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.get("/api/tenders")
def list_tenders() -> dict[str, Any]:
    try:
        res = neo4j_client.run_read_query(
            """
            MATCH (inst:InstansiPemerintah)-[:MENGADAKAN]->(t:PaketTender)
            OPTIONAL MATCH (ppk:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t)
            OPTIONAL MATCH (w:Penyedia)-[win:MEMENANGKAN]->(t)
            OPTIONAL MATCH (b:Penyedia)-[:MENGAJUKAN_PENAWARAN]->(t)
            WITH t, inst, ppk, w, win, count(DISTINCT b) AS jumlah_peserta
            RETURN t.kode_rup AS kode_rup,
                   t.nama_paket AS nama_paket,
                   t.nilai_pagu AS nilai_pagu,
                   t.nilai_hps AS nilai_hps,
                   t.tahun_anggaran AS tahun_anggaran,
                   t.kategori AS kategori,
                   t.metode_lelang AS metode_lelang,
                   inst.nama_instansi AS instansi,
                   ppk.nama AS pejabat_pengadaan,
                   w.nama_perusahaan AS pemenang,
                   win.nilai_kontrak AS nilai_kontrak,
                   jumlah_peserta
            ORDER BY t.kode_rup ASC
            """
        )
        return {"tenders": res["records"]}
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.get("/api/graph/overview")
def graph_overview(limit: int = Query(default=500, ge=10, le=1000)) -> dict[str, Any]:
    try:
        res = neo4j_client.run_read_query(
            """
            MATCH (n)-[r]->(m)
            RETURN n, r, m
            LIMIT $limit
            """,
            {"limit": limit},
        )
        return {
            "graph": res["graph"],
            "node_count": len(res["graph"]["nodes"]),
            "link_count": len(res["graph"]["links"]),
        }
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.get("/api/graph/tender/{kode_rup}")
def graph_tender_ego(kode_rup: str) -> dict[str, Any]:
    try:
        ego_res = neo4j_client.run_read_query(
            """
            MATCH (t:PaketTender {kode_rup: $kode_rup})
            OPTIONAL MATCH (inst:InstansiPemerintah)-[m:MENGADAKAN]->(t)
            OPTIONAL MATCH (ppk:PejabatPengadaan)-[resp:BERTANGGUNG_JAWAB_ATAS]->(t)
            OPTIONAL MATCH (v:Penyedia)-[b:MENGAJUKAN_PENAWARAN]->(t)
            OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
            OPTIONAL MATCH (v)-[bk:BERKANTOR_DI]->(alm:AlamatKantor)
            OPTIONAL MATCH (v)<-[gov:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)
            OPTIONAL MATCH (v)-[sub:SUBKONTRAK_KE]->(sub_v:Penyedia)
            OPTIONAL MATCH (ppk)-[fam1:TERAFILIASI_KELUARGA*1..2]-(fam_node:Individu)
            OPTIONAL MATCH (ind)-[fam2:TERAFILIASI_KELUARGA]-(fam_other:Individu)
            RETURN t, inst, m, ppk, resp, v, b, w, bk, alm, gov, ind, sub, sub_v, fam1, fam_node, fam2, fam_other
            """,
            {"kode_rup": kode_rup},
        )
        if not ego_res["graph"]["nodes"]:
            raise HTTPException(status_code=404, detail=f"PaketTender {kode_rup} tidak ditemukan.")

        bids_res = neo4j_client.run_read_query(
            """
            MATCH (t:PaketTender {kode_rup: $kode_rup})<-[b:MENGAJUKAN_PENAWARAN]-(v:Penyedia)
            OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
            OPTIONAL MATCH (v)-[:BERKANTOR_DI]->(alm:AlamatKantor)
            OPTIONAL MATCH (v)<-[:MENJABAT_DI]-(d:Individu)
            WITH v, b, w, alm, collect(DISTINCT d.nama) AS pengurus
            RETURN v.id_penyedia AS id_penyedia,
                   v.nama_perusahaan AS nama_perusahaan,
                   v.tahun_berdiri AS tahun_berdiri,
                   v.kualifikasi_usaha AS kualifikasi_usaha,
                   b.nilai_penawaran AS nilai_penawaran,
                   b.selisih_hps_persen AS selisih_hps_persen,
                   b.waktu_submit AS waktu_submit,
                   CASE WHEN w IS NOT NULL THEN true ELSE false END AS is_winner,
                   alm.alamat_lengkap AS alamat,
                   alm.tipe_gedung AS tipe_gedung,
                   pengurus
            ORDER BY b.nilai_penawaran ASC
            """,
            {"kode_rup": kode_rup},
        )

        # Red-flag diagnostics for this specific tender
        red_flags: list[str] = []
        cover_check = neo4j_client.run_read_query(
            """
            MATCH (v1:Penyedia)-[b1:MENGAJUKAN_PENAWARAN]->(t:PaketTender {kode_rup: $kode_rup})<-[b2:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
            WHERE v1.id_penyedia < v2.id_penyedia
              AND (
                EXISTS { (v1)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v2) }
                OR EXISTS { (v1)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(v2) }
              )
            RETURN v1.nama_perusahaan AS p1, v2.nama_perusahaan AS p2,
                   round(abs(b1.selisih_hps_persen - b2.selisih_hps_persen), 2) AS spread
            """,
            {"kode_rup": kode_rup},
        )
        for c in cover_check["records"]:
            red_flags.append(
                f"Cover Bidding / Afiliasi: {c['p1']} & {c['p2']} terafiliasi (jarak penawaran {c['spread']}% HPS)."
            )

        coi_check = neo4j_client.run_read_query(
            """
            MATCH (ppk:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender {kode_rup: $kode_rup})<-[:MEMENANGKAN]-(w:Penyedia)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(a:Individu)
            MATCH p = shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(a))
            RETURN DISTINCT ppk.nama AS ppk, w.nama_perusahaan AS winner, a.nama AS aktor, length(p) AS hops
            """,
            {"kode_rup": kode_rup},
        )
        for c in coi_check["records"]:
            red_flags.append(
                f"Konflik Kepentingan PPK: {c['ppk']} terhubung {c['hops']} hop ke {c['aktor']} ({c['winner']})."
            )

        sub_check = neo4j_client.run_read_query(
            """
            MATCH (w:Penyedia)-[:MEMENANGKAN]->(t:PaketTender {kode_rup: $kode_rup})<-[:MENGAJUKAN_PENAWARAN]-(l:Penyedia)
            MATCH (w)-[sub:SUBKONTRAK_KE]->(l)
            RETURN w.nama_perusahaan AS winner, l.nama_perusahaan AS loser, sub.persentase_kontrak AS pct
            """,
            {"kode_rup": kode_rup},
        )
        for s in sub_check["records"]:
            red_flags.append(
                f"Subkontrak Pinjam Bendera: {s['winner']} mensubkontrakkan {s['pct']}% ke peserta kalah {s['loser']}."
            )

        tender_info_res = neo4j_client.run_read_query(
            """
            MATCH (inst:InstansiPemerintah)-[:MENGADAKAN]->(t:PaketTender {kode_rup: $kode_rup})
            OPTIONAL MATCH (ppk:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t)
            RETURN t.kode_rup AS kode_rup, t.nama_paket AS nama_paket, t.nilai_pagu AS nilai_pagu,
                   t.nilai_hps AS nilai_hps, t.tahun_anggaran AS tahun_anggaran,
                   t.metode_lelang AS metode_lelang, t.kategori AS kategori,
                   inst.nama_instansi AS instansi, ppk.nama AS pejabat_pengadaan
            """,
            {"kode_rup": kode_rup},
        )

        return {
            "tender": tender_info_res["records"][0] if tender_info_res["records"] else {"kode_rup": kode_rup},
            "bids": bids_res["records"],
            "red_flags": red_flags,
            "graph": ego_res["graph"],
        }
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.get("/api/queries")
def list_queries() -> dict[str, Any]:
    return {"queries": list(VITAL_QUERIES_META.values())}


@app.post("/api/queries/live-cypher")
def run_live_cypher(payload: LiveCypherRequest) -> dict[str, Any]:
    try:
        res = neo4j_client.run_read_query(payload.cypher, payload.params)
        return {
            "status": "ok",
            "cypher": payload.cypher,
            "row_count": res["row_count"],
            "records": res["records"],
            "graph": res["graph"],
        }
    except UnsafeCypherError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Neo4jError as exc:
        raise HTTPException(status_code=400, detail=f"Cypher syntax / execution error: {exc.message}") from exc


@app.get("/api/queries/{query_id}")
def run_query_get(query_id: int, request: Request) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise HTTPException(status_code=404, detail=f"Query {query_id} tidak ditemukan.")
    params: dict[str, Any] = {}
    defaults = VITAL_QUERIES_META[query_id]["default_params"]
    for key, val in request.query_params.items():
        if key in defaults:
            if isinstance(defaults[key], float):
                params[key] = float(val)
            elif isinstance(defaults[key], int):
                params[key] = int(val)
            else:
                params[key] = val
    try:
        return execute_vital_query(query_id, params)
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.post("/api/queries/{query_id}")
def run_query_post(query_id: int, body: dict[str, Any] | None = None) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise HTTPException(status_code=404, detail=f"Query {query_id} tidak ditemukan.")
    try:
        return execute_vital_query(query_id, body or {})
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.post("/api/queries/{query_id}/reset")
def reset_query_post(query_id: int) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise HTTPException(status_code=404, detail=f"Query {query_id} tidak ditemukan.")
    try:
        return reset_vital_query(query_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc


@app.get("/api/graph/algorithms/summary")
def algorithms_summary() -> dict[str, Any]:
    try:
        return get_graph_algorithms_summary()
    except Neo4jError as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j error: {exc.message}") from exc
