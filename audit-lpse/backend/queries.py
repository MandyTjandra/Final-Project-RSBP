"""
AuditLPSE Vital Audit Queries & Graph Algorithms
------------------------------------------------
Implements all 8 vital investigative Cypher queries across 4 team modules,
plus Graph Reasoning Algorithms (WCC, Betweenness Centrality, Cycle Detection,
and Shortest Path) with seamless GDS-to-Pure-Cypher fallback for AuraDB Free.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from neo4j.exceptions import ClientError

from neo4j_client import neo4j_client

# =============================================================================
# 8 VITAL QUERIES METADATA & CYPHER DEFINITIONS
# =============================================================================

QUERY_1_CYPHER = """
MATCH (v1:Penyedia)-[b1:MENGAJUKAN_PENAWARAN]->(t:PaketTender)<-[b2:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
WHERE v1.id_penyedia < v2.id_penyedia
MATCH (v1)-[r1]-(shared)-[r2]-(v2)
WHERE (
  (shared:Individu AND type(r1) IN ['MENJABAT_DI', 'MEMILIKI_SAHAM'] AND type(r2) IN ['MENJABAT_DI', 'MEMILIKI_SAHAM'])
  OR
  (shared:AlamatKantor AND type(r1) = 'BERKANTOR_DI' AND type(r2) = 'BERKANTOR_DI')
)
WITH t, v1, v2, b1, b2,
     collect(DISTINCT CASE
       WHEN shared:Individu THEN 'Pengurus/Saham: ' + shared.nama
       ELSE 'Alamat Bersama: ' + shared.alamat_lengkap
     END) AS bukti_afiliasi,
     collect(DISTINCT shared) AS _shared_nodes,
     collect(DISTINCT r1) + collect(DISTINCT r2) AS _shared_rels
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       t.nilai_hps AS nilai_hps,
       v1.nama_perusahaan AS penyedia_1,
       b1.nilai_penawaran AS penawaran_1,
       b1.selisih_hps_persen AS selisih_hps_1,
       v2.nama_perusahaan AS penyedia_2,
       b2.nilai_penawaran AS penawaran_2,
       b2.selisih_hps_persen AS selisih_hps_2,
       bukti_afiliasi,
       [t, v1, v2] + _shared_nodes AS _graph_nodes,
       [b1, b2] + _shared_rels AS _graph_rels
ORDER BY t.kode_rup, penyedia_1, penyedia_2
""".strip()

QUERY_2_CYPHER = """
MATCH (v1:Penyedia)-[b1:MENGAJUKAN_PENAWARAN]->(t:PaketTender)<-[b2:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
WHERE v1.id_penyedia < v2.id_penyedia
  AND abs(b1.selisih_hps_persen - b2.selisih_hps_persen) < $threshold
MATCH (v1)-[r1]-(shared)-[r2]-(v2)
WHERE (
  (shared:Individu AND type(r1) IN ['MENJABAT_DI', 'MEMILIKI_SAHAM'] AND type(r2) IN ['MENJABAT_DI', 'MEMILIKI_SAHAM'])
  OR
  (shared:AlamatKantor AND type(r1) = 'BERKANTOR_DI' AND type(r2) = 'BERKANTOR_DI')
)
WITH t, v1, v2, b1, b2,
     round(abs(b1.selisih_hps_persen - b2.selisih_hps_persen), 2) AS selisih_antar_penawar_persen,
     collect(DISTINCT CASE
       WHEN shared:Individu THEN 'Individu: ' + shared.nama
       ELSE 'Alamat: ' + shared.alamat_lengkap
     END) AS alasan_afiliasi,
     collect(DISTINCT shared) AS _shared_nodes,
     collect(DISTINCT r1) + collect(DISTINCT r2) AS _shared_rels
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       t.nilai_hps AS nilai_hps,
       v1.nama_perusahaan AS penyedia_1,
       b1.selisih_hps_persen AS selisih_hps_1_persen,
       v2.nama_perusahaan AS penyedia_2,
       b2.selisih_hps_persen AS selisih_hps_2_persen,
       selisih_antar_penawar_persen,
       alasan_afiliasi,
       [t, v1, v2] + _shared_nodes AS _graph_nodes,
       [b1, b2] + _shared_rels AS _graph_rels
ORDER BY selisih_antar_penawar_persen ASC, t.kode_rup
""".strip()

QUERY_3_CYPHER = """
MATCH (inst:InstansiPemerintah)-[m:MENGADAKAN]->(t:PaketTender)<-[b:MENGAJUKAN_PENAWARAN]-(v:Penyedia)<-[r:MENJABAT_DI|MEMILIKI_SAHAM]-(shared:Individu)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
WITH inst, shared, v,
     count(DISTINCT t) AS jumlah_ikut,
     count(DISTINCT w) AS jumlah_menang,
     collect(DISTINCT t) AS _tenders,
     collect(DISTINCT m) AS _m_rels,
     collect(DISTINCT b) AS _b_rels,
     collect(DISTINCT w) AS _w_rels,
     collect(DISTINCT r) AS _r_rels
WHERE jumlah_ikut >= $min_tenders AND jumlah_menang >= 1
WITH inst, shared,
     collect(v.nama_perusahaan + ' (' + toString(jumlah_menang) + '/' + toString(jumlah_ikut) + ' menang)') AS pola_rotasi_pemenang,
     count(DISTINCT v) AS jumlah_anggota_rotasi,
     sum(jumlah_menang) AS total_kemenangan_klaster,
     collect(v) AS _vendors,
     reduce(acc = [], x IN collect(_tenders) | acc + x) AS _all_tenders,
     reduce(acc = [], x IN collect(_m_rels) | acc + x) AS _all_m,
     reduce(acc = [], x IN collect(_b_rels) | acc + x) AS _all_b,
     reduce(acc = [], x IN collect(_w_rels) | acc + x) AS _all_w,
     reduce(acc = [], x IN collect(_r_rels) | acc + x) AS _all_r
WHERE jumlah_anggota_rotasi >= 2
RETURN inst.nama_instansi AS instansi,
       shared.nama AS aktor_pengendali,
       jumlah_anggota_rotasi,
       total_kemenangan_klaster,
       pola_rotasi_pemenang,
       [inst, shared] + _vendors + _all_tenders AS _graph_nodes,
       _all_m + _all_b + _all_w + _all_r AS _graph_rels
ORDER BY total_kemenangan_klaster DESC
""".strip()

QUERY_4_CYPHER = """
MATCH (comp:Penyedia)-[bc:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
WHERE NOT EXISTS { (comp)-[:MEMENANGKAN]->(:PaketTender) }
WITH comp, collect(DISTINCT t) AS comp_tenders, collect(DISTINCT bc) AS _bc_rels
WITH comp, comp_tenders, size(comp_tenders) AS total_penawaran, _bc_rels
WHERE total_penawaran >= $min_bids
UNWIND comp_tenders AS t
MATCH (winner:Penyedia)-[w:MEMENANGKAN]->(t)
OPTIONAL MATCH (comp)<-[r1:MENJABAT_DI|MEMILIKI_SAHAM]-(shared:Individu)-[r2:MENJABAT_DI|MEMILIKI_SAHAM]->(winner)
WITH comp, total_penawaran, comp_tenders, _bc_rels,
     collect(DISTINCT winner) AS cluster_winners,
     collect(DISTINCT w) AS _w_rels,
     collect(DISTINCT shared) AS _shared_nodes,
     collect(DISTINCT r1) + collect(DISTINCT r2) AS _aff_rels,
     count(DISTINCT t) AS tender_bersama_klaster
WITH comp, total_penawaran, tender_bersama_klaster,
     round((toFloat(tender_bersama_klaster) / total_penawaran) * 100, 1) AS co_occurrence_persen,
     [x IN cluster_winners | x.nama_perusahaan] AS klaster_pemenang_terkait,
     [x IN _shared_nodes WHERE x IS NOT NULL | x.nama] AS aktor_terafiliasi,
     comp_tenders, _bc_rels, cluster_winners, _w_rels, _shared_nodes, _aff_rels
WHERE (toFloat(tender_bersama_klaster) / total_penawaran) > $min_cooccurrence
RETURN comp.id_penyedia AS id_penyedia,
       comp.nama_perusahaan AS peserta_pendamping,
       total_penawaran,
       0 AS total_kemenangan,
       co_occurrence_persen,
       klaster_pemenang_terkait,
       aktor_terafiliasi,
       [comp] + comp_tenders + cluster_winners + _shared_nodes AS _graph_nodes,
       _bc_rels + _w_rels + _aff_rels AS _graph_rels
ORDER BY total_penawaran DESC, co_occurrence_persen DESC
""".strip()

QUERY_5_CYPHER = """
MATCH (ppk:PejabatPengadaan)-[resp:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender)<-[win:MEMENANGKAN]-(v:Penyedia)<-[gov:MENJABAT_DI|MEMILIKI_SAHAM]-(aktor:Individu)
MATCH p = shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(aktor))
WITH ppk, resp, t, win, v, aktor, p,
     collect(DISTINCT coalesce(gov.jabatan, 'Pemegang Saham (' + toString(gov.persentase_saham) + '%)')) AS peran_di_vendor,
     collect(DISTINCT gov) AS _gov_rels
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       ppk.nama AS pejabat_pengadaan,
       v.nama_perusahaan AS penyedia_pemenang,
       win.nilai_kontrak AS nilai_kontrak,
       aktor.nama AS aktor_perusahaan,
       peran_di_vendor,
       length(p) AS jarak_hop_keluarga,
       [r IN relationships(p) | r.hubungan] AS rantai_hubungan,
       p AS _path_coi,
       [ppk, t, v, aktor] AS _graph_nodes,
       [resp, win] + _gov_rels AS _graph_rels
ORDER BY jarak_hop_keluarga ASC, nilai_kontrak DESC
""".strip()

QUERY_6_CYPHER = """
MATCH (pemenang:Penyedia)-[win:MEMENANGKAN]->(t:PaketTender)<-[bid_kalah:MENGAJUKAN_PENAWARAN]-(subkon:Penyedia)
MATCH (pemenang)-[sub:SUBKONTRAK_KE]->(subkon)
WHERE NOT EXISTS { (subkon)-[:MEMENANGKAN]->(t) }
  AND sub.persentase_kontrak > $min_subkon_pct
OPTIONAL MATCH (pemenang)<-[r1:MENJABAT_DI]-(d1:Individu)-[fam:TERAFILIASI_KELUARGA]-(d2:Individu)-[r2:MENJABAT_DI]->(subkon)
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       pemenang.nama_perusahaan AS pemenang_utama,
       pemenang.tahun_berdiri AS tahun_berdiri_pemenang,
       win.nilai_kontrak AS nilai_kontrak,
       subkon.nama_perusahaan AS subkontraktor_eks_peserta,
       sub.nilai_subkon AS nilai_subkon,
       sub.persentase_kontrak AS persentase_subkon,
       coalesce(fam.hubungan, 'Tidak Terdeteksi') AS afiliasi_pengurus,
       [t, pemenang, subkon, d1, d2] AS _graph_nodes,
       [win, bid_kalah, sub, r1, fam, r2] AS _graph_rels
ORDER BY sub.persentase_kontrak DESC
""".strip()

# Pure Cypher version of Query 7 (used in Live Cypher Editor & as base data source)
QUERY_7_CYPHER = """
MATCH (v:Penyedia)
OPTIONAL MATCH (v)-[:BERKANTOR_DI]->(alm:AlamatKantor)<-[:BERKANTOR_DI]-(v_alm:Penyedia)
WHERE v_alm <> v
WITH v, alm, count(DISTINCT v_alm) AS rekan_sealamat
OPTIONAL MATCH (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v_ind:Penyedia)
WHERE v_ind <> v
WITH v, alm, rekan_sealamat, count(DISTINCT v_ind) AS rekan_pengurus, count(DISTINCT ind) AS shared_actor_count
OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
OPTIONAL MATCH (v)-[sub:SUBKONTRAK_KE]->(:Penyedia)
WITH v, alm, rekan_sealamat, rekan_pengurus, shared_actor_count,
     count(DISTINCT t) AS total_tender,
     count(DISTINCT w) AS total_menang,
     reduce(s = 0, x IN collect(DISTINCT w) | s + coalesce(x.nilai_kontrak, 0)) AS total_nilai_kontrak,
     count(DISTINCT sub) AS jumlah_subkon_keluar
WITH v, alm, rekan_sealamat, rekan_pengurus, shared_actor_count,
     total_tender, total_menang, total_nilai_kontrak, jumlah_subkon_keluar,
     CASE WHEN v.tahun_berdiri >= 2024 AND total_nilai_kontrak >= 5000000000 THEN 15 ELSE 0 END AS skor_perusahaan_baru,
     CASE WHEN rekan_sealamat > 0 THEN 20 ELSE 0 END AS skor_alamat_bersama,
     CASE WHEN rekan_pengurus > 0 THEN 30 ELSE 0 END AS skor_afiliasi_pengurus,
     CASE WHEN jumlah_subkon_keluar > 0 THEN 25 ELSE 0 END AS skor_subkon_semu
RETURN v.id_penyedia AS id_penyedia,
       v.nama_perusahaan AS nama_perusahaan,
       v.tahun_berdiri AS tahun_berdiri,
       rekan_pengurus + rekan_sealamat AS estimasi_klaster_afiliasi,
       total_tender,
       total_menang,
       total_nilai_kontrak,
       (skor_perusahaan_baru + skor_alamat_bersama + skor_afiliasi_pengurus + skor_subkon_semu) AS fraud_risk_score,
       v AS _v_node,
       alm AS _alm_node
ORDER BY fraud_risk_score DESC, total_nilai_kontrak DESC
LIMIT 20
""".strip()

QUERY_8_CYPHER = """
MATCH (v:Penyedia)
WHERE v.tahun_berdiri < $max_tahun_berdiri
  AND ($kategori = '' OR ($kategori = 'Pekerjaan Konstruksi' AND v:KontraktorKonstruksi) OR ($kategori = 'Pengadaan IT' AND v:PenyediaIT))
  AND NOT EXISTS {
    MATCH (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(other:Penyedia)
    WHERE other <> v
  }
  AND NOT EXISTS {
    MATCH (v)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(other:Penyedia)
    WHERE other <> v
  }
  AND NOT EXISTS { (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:TERAFILIASI_KELUARGA*1..3]-(:Individu) }
  AND NOT EXISTS { (v)-[:SUBKONTRAK_KE]-(:Penyedia) }
OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
OPTIONAL MATCH (v)-[bk:BERKANTOR_DI]->(alm:AlamatKantor)
WITH v, alm, bk,
     count(DISTINCT b) AS jumlah_tender_diikuti,
     count(DISTINCT w) AS jumlah_kemenangan,
     round(avg(b.selisih_hps_persen), 2) AS rata_selisih_hps_persen,
     collect(DISTINCT b) AS _b_rels,
     collect(DISTINCT t) AS _t_nodes
RETURN v.id_penyedia AS id_penyedia,
       v.nama_perusahaan AS nama_perusahaan,
       CASE WHEN v:PenyediaIT THEN 'Penyedia IT' ELSE 'Kontraktor Konstruksi' END AS spesialisasi,
       v.kualifikasi_usaha AS kualifikasi_usaha,
       v.tahun_berdiri AS tahun_berdiri,
       alm.kota AS kota,
       jumlah_tender_diikuti,
       jumlah_kemenangan,
       rata_selisih_hps_persen,
       [v, alm] + _t_nodes AS _graph_nodes,
       [bk] + _b_rels AS _graph_rels
ORDER BY jumlah_kemenangan DESC, rata_selisih_hps_persen ASC
""".strip()


VITAL_QUERIES_META: dict[int, dict[str, Any]] = {
    1: {
        "id": 1,
        "module": "Anggota 1 — Cover Bidding Detection",
        "author": "Anggota 1",
        "title": "Q1: Deteksi Afiliasi Cover Bidding (Pengurus/Saham/Alamat Bersama)",
        "business_question": "Paket tender mana yang diikuti oleh minimal dua penyedia terafiliasi yang berbagi Direktur, Komisaris, Pemegang Saham, atau Alamat Kantor bersama?",
        "cypher": QUERY_1_CYPHER,
        "default_params": {},
    },
    2: {
        "id": 2,
        "module": "Anggota 1 — Cover Bidding Detection",
        "author": "Anggota 1",
        "title": "Q2: Klaster Harga Semu (Price Clustering < Threshold%)",
        "business_question": "Pasangan penyedia terafiliasi mana yang mengajukan penawaran pada tender yang sama dengan jarak selisih HPS sangat rapat (< 1.5%) untuk mensimulasikan persaingan?",
        "cypher": QUERY_2_CYPHER,
        "default_params": {"threshold": 1.5},
    },
    3: {
        "id": 3,
        "module": "Anggota 2 — Bid Rotation & Companion Bidders",
        "author": "Anggota 2",
        "title": "Q3: Deteksi Siklus Rotasi Pemenang (Bid Rotation)",
        "business_question": "Klaster penyedia terafiliasi mana yang ikut bersama pada >= 3 paket tender di instansi yang sama dan bergantian memenangkan kontrak secara siklikal?",
        "cypher": QUERY_3_CYPHER,
        "default_params": {"min_tenders": 3},
    },
    4: {
        "id": 4,
        "module": "Anggota 2 — Bid Rotation & Companion Bidders",
        "author": "Anggota 2",
        "title": "Q4: Deteksi Peserta Pendamping Serial (Puppet Bidders)",
        "business_question": "Penyedia mana yang mengajukan penawaran >= 5 tender dengan 0 kemenangan dan selalu mendampingi (> 80% co-occurrence) klaster pemenang tertentu?",
        "cypher": QUERY_4_CYPHER,
        "default_params": {"min_bids": 5, "min_cooccurrence": 0.8},
    },
    5: {
        "id": 5,
        "module": "Anggota 3 — Conflict of Interest & Subcontracting",
        "author": "Anggota 3",
        "title": "Q5: Shortest Path Konflik Kepentingan PPK (1–3 Hop)",
        "business_question": "Apakah terdapat jalur hubungan keluarga (<= 3 hop) yang menghubungkan Pejabat Pengadaan (PPK) dengan Direktur atau Komisaris penyedia pemenang tender?",
        "cypher": QUERY_5_CYPHER,
        "default_params": {},
    },
    6: {
        "id": 6,
        "module": "Anggota 3 — Conflict of Interest & Subcontracting",
        "author": "Anggota 3",
        "title": "Q6: Deteksi Subkontrak Pinjam Bendera (Pass-Through > 60%)",
        "business_question": "Tender mana di mana pemenang lelang mensubkontrakkan > 60% nilai kontrak kepada peserta lain yang kalah pada tender yang sama?",
        "cypher": QUERY_6_CYPHER,
        "default_params": {"min_subkon_pct": 60.0},
    },
    7: {
        "id": 7,
        "module": "Anggota 4 — Graph Reasoning & Clean Vendors",
        "author": "Anggota 4",
        "title": "Q7: Fraud Risk Ranking (WCC + Betweenness Centrality)",
        "business_question": "Bagaimana peringkat skor risiko kecurangan (0–100) setiap penyedia berdasarkan ukuran komponen afiliasi (WCC), sentralitas pengurus (Betweenness), anomali ko-bidding, dan perusahaan baru pemenang proyek besar?",
        "cypher": QUERY_7_CYPHER,
        "default_params": {},
    },
    8: {
        "id": 8,
        "module": "Anggota 4 — Graph Reasoning & Clean Vendors",
        "author": "Anggota 4",
        "title": "Q8: Rekomendasi Penyedia Independen untuk Benchmarking HPS",
        "business_question": "Penyedia mapan mana yang memiliki 0 jalur afiliasi dengan jaringan bermasalah maupun PPK serta penyebaran harga kompetitif untuk dijadikan acuan benchmarking HPS?",
        "cypher": QUERY_8_CYPHER,
        "default_params": {"kategori": "", "max_tahun_berdiri": 2020},
    },
}


# =============================================================================
# GRAPH ALGORITHMS (GDS WITH PURE-CYPHER + PYTHON REASONER FALLBACK)
# =============================================================================

def _compute_wcc_and_betweenness_pure(edges: list[tuple[str, str]], nodes: set[str]) -> tuple[dict[str, int], dict[str, float]]:
    """
    Compute exact Weakly Connected Components (size per node) and
    undirected Betweenness Centrality (Brandes algorithm) in Python
    when Neo4j GDS is not installed (e.g. Neo4j AuraDB Free).
    """
    adj: dict[str, set[str]] = {n: set() for n in nodes}
    for u, v in edges:
        if u == v:
            continue
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)

    # 1. Weakly Connected Components
    visited: set[str] = set()
    component_size: dict[str, int] = {}
    for start in adj:
        if start in visited:
            continue
        comp: list[str] = []
        q = deque([start])
        visited.add(start)
        while q:
            curr = q.popleft()
            comp.append(curr)
            for nb in adj[curr]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        sz = len(comp)
        for member in comp:
            component_size[member] = sz

    # 2. Brandes Betweenness Centrality
    betweenness: dict[str, float] = {n: 0.0 for n in adj}
    for s in adj:
        stack: list[str] = []
        pred: dict[str, list[str]] = {w: [] for w in adj}
        sigma: dict[str, float] = {w: 0.0 for w in adj}
        sigma[s] = 1.0
        dist: dict[str, int] = {w: -1 for w in adj}
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta: dict[str, float] = {w: 0.0 for w in adj}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w] > 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                betweenness[w] += delta[w]

    # Undirected normalization (/2)
    for k in betweenness:
        betweenness[k] = round(betweenness[k] / 2.0, 2)

    return component_size, betweenness


def _try_gds_algorithms() -> tuple[dict[str, int], dict[str, float], str] | None:
    """Attempt to execute WCC & Betweenness Centrality using Neo4j GDS plugin."""
    graph_name = "audit_lpse_affiliation_tmp"
    try:
        with neo4j_client.session() as sess:
            sess.run("RETURN gds.version() AS version").single()
            # Drop leftover projection if any
            sess.run(f"CALL gds.graph.drop('{graph_name}', false)").consume()
            sess.run(
                f"""
                CALL gds.graph.project(
                  '{graph_name}',
                  ['Penyedia', 'Individu', 'AlamatKantor'],
                  {{
                    MENJABAT_DI: {{orientation: 'UNDIRECTED'}},
                    MEMILIKI_SAHAM: {{orientation: 'UNDIRECTED'}},
                    BERKANTOR_DI: {{orientation: 'UNDIRECTED'}},
                    TERAFILIASI_KELUARGA: {{orientation: 'UNDIRECTED'}},
                    SUBKONTRAK_KE: {{orientation: 'UNDIRECTED'}}
                  }}
                )
                """
            ).consume()
            try:
                wcc_rows = sess.run(
                    f"""
                    CALL gds.wcc.stream('{graph_name}')
                    YIELD nodeId, componentId
                    RETURN elementId(gds.util.asNode(nodeId)) AS eid, componentId
                    """
                ).data()
                bet_rows = sess.run(
                    f"""
                    CALL gds.betweenness.stream('{graph_name}')
                    YIELD nodeId, score
                    RETURN elementId(gds.util.asNode(nodeId)) AS eid, score
                    """
                ).data()
            finally:
                sess.run(f"CALL gds.graph.drop('{graph_name}', false)").consume()

        comp_members: dict[int, list[str]] = defaultdict(list)
        for row in wcc_rows:
            comp_members[row["componentId"]].append(row["eid"])
        comp_sizes: dict[str, int] = {}
        for members in comp_members.values():
            sz = len(members)
            for eid in members:
                comp_sizes[eid] = sz
        betweenness = {row["eid"]: round(float(row["score"]), 2) for row in bet_rows}
        return comp_sizes, betweenness, "Neo4j GDS (wcc + betweenness)"
    except ClientError:
        return None
    except Exception:
        return None


def compute_query_7_composite_risk() -> dict[str, Any]:
    """
    Execute Query 7: Composite Fraud Risk Ranking combining WCC, Betweenness Centrality,
    co-bidding/subcontracting/COI anomaly signals, and new-company anomaly.
    Uses Neo4j GDS when available, falling back seamlessly to Pure-Cypher + Brandes/Union-Find.
    """
    gds_result = _try_gds_algorithms()
    if gds_result is not None:
        comp_sizes, betweenness, engine_used = gds_result
    else:
        engine_used = "Pure-Cypher + Brandes/Union-Find Reasoner"
        # Fetch affiliation subgraph via pure Cypher
        aff_res = neo4j_client.run_read_query(
            """
            MATCH (n)
            WHERE n:Penyedia OR n:Individu OR n:AlamatKantor
            OPTIONAL MATCH (n)-[r:MENJABAT_DI|MEMILIKI_SAHAM|BERKANTOR_DI|TERAFILIASI_KELUARGA|SUBKONTRAK_KE]-(m)
            WHERE m:Penyedia OR m:Individu OR m:AlamatKantor
            RETURN elementId(n) AS src, elementId(m) AS dst
            """
        )
        all_nodes: set[str] = set()
        edges: list[tuple[str, str]] = []
        for row in aff_res["records"]:
            s = row["src"]
            d = row["dst"]
            all_nodes.add(s)
            if d is not None:
                all_nodes.add(d)
                edges.append((s, d))
        comp_sizes, betweenness = _compute_wcc_and_betweenness_pure(edges, all_nodes)

    # Fetch vendor signals & neighborhood via pure Cypher
    vendor_query = """
    MATCH (v:Penyedia)
    OPTIONAL MATCH (v)<-[r_ind:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)
    OPTIONAL MATCH (v)-[r_alm:BERKANTOR_DI]->(alm:AlamatKantor)
    OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
    OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
    OPTIONAL MATCH (v)-[sub:SUBKONTRAK_KE]->(sub_target:Penyedia)
    WITH v, alm,
         collect(DISTINCT elementId(ind)) AS actor_eids,
         collect(DISTINCT ind.nama) AS actor_names,
         count(DISTINCT t) AS total_tender,
         count(DISTINCT w) AS total_menang,
         reduce(s = 0, x IN collect(DISTINCT w) | s + coalesce(x.nilai_kontrak, 0)) AS total_nilai_kontrak,
         count(DISTINCT sub) AS subkon_keluar_count
    OPTIONAL MATCH (v)-[b1:MENGAJUKAN_PENAWARAN]->(t_cov:PaketTender)<-[b2:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
    WHERE v <> v2 AND abs(b1.selisih_hps_persen - b2.selisih_hps_persen) < 1.5
      AND (
        EXISTS { (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v2) }
        OR EXISTS { (v)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(v2) }
      )
    WITH v, alm, actor_eids, actor_names, total_tender, total_menang, total_nilai_kontrak, subkon_keluar_count,
         count(DISTINCT t_cov) AS cover_bid_count
    OPTIONAL MATCH (v)-[:MEMENANGKAN]->(t_coi:PaketTender)<-[:BERTANGGUNG_JAWAB_ATAS]-(ppk:PejabatPengadaan),
                   (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(a_coi:Individu)
    WHERE EXISTS { (ppk)-[:TERAFILIASI_KELUARGA*1..3]-(a_coi) }
    RETURN elementId(v) AS vendor_eid,
           elementId(alm) AS alm_eid,
           v.id_penyedia AS id_penyedia,
           v.nama_perusahaan AS nama_perusahaan,
           v.tahun_berdiri AS tahun_berdiri,
           alm.tipe_gedung AS tipe_kantor,
           actor_eids,
           actor_names,
           total_tender,
           total_menang,
           total_nilai_kontrak,
           subkon_keluar_count,
           cover_bid_count,
           count(DISTINCT t_coi) AS coi_win_count,
           v AS _v_node,
           alm AS _alm_node
    """
    raw = neo4j_client.run_read_query(vendor_query)

    scored_rows: list[dict[str, Any]] = []
    for row in raw["records"]:
        veid = row["vendor_eid"]
        aeid = row["alm_eid"]
        actor_eids = [x for x in (row.get("actor_eids") or []) if x]

        wcc_size = comp_sizes.get(veid, 1)
        if aeid and comp_sizes.get(aeid, 1) > wcc_size:
            wcc_size = comp_sizes[aeid]

        max_actor_bet = max([betweenness.get(eid, 0.0) for eid in actor_eids] + [betweenness.get(veid, 0.0)])

        # (a) WCC size score (max 25) - independent vendor with 1 office & 1-2 directors has wcc_size <= 4
        wcc_score = min(25, max(0, (wcc_size - 4) * 3))
        # (b) Centrality score (max 25)
        cent_score = min(25, round(max_actor_bet * 0.45))
        # (c) Anomaly signals (max 35)
        cover_rate = (row["cover_bid_count"] / row["total_tender"]) if row["total_tender"] > 0 else 0.0
        anomaly_score = min(
            35,
            round(cover_rate * 20)
            + (15 if row["subkon_keluar_count"] > 0 else 0)
            + (15 if row["coi_win_count"] > 0 else 0)
            + (10 if row.get("tipe_kantor") in {"Virtual Office", "Ruko Bersama"} else 0),
        )
        # (d) New company (>= 2024) winning high-value contract (>= 5B IDR) (max 15)
        new_co_score = 15 if (row["tahun_berdiri"] >= 2024 and row["total_nilai_kontrak"] >= 5_000_000_000) else 0

        total_score = min(100, wcc_score + cent_score + anomaly_score + new_co_score)
        risk_tier = "KRITIS" if total_score >= 70 else ("TINGGI" if total_score >= 45 else ("SEDANG" if total_score >= 20 else "RENDAH"))

        flags: list[str] = []
        if row["cover_bid_count"] > 0:
            flags.append(f"Cover Bid ({row['cover_bid_count']}x)")
        if row["coi_win_count"] > 0:
            flags.append(f"Konflik PPK ({row['coi_win_count']}x)")
        if row["subkon_keluar_count"] > 0:
            flags.append("Subkon Semu")
        if new_co_score > 0:
            flags.append(f"Perusahaan Baru ({row['tahun_berdiri']})")
        if wcc_size > 5:
            flags.append(f"Klaster WCC ({wcc_size} node)")

        scored_rows.append(
            {
                "id_penyedia": row["id_penyedia"],
                "nama_perusahaan": row["nama_perusahaan"],
                "tahun_berdiri": row["tahun_berdiri"],
                "wcc_cluster_size": wcc_size,
                "max_betweenness": max_actor_bet,
                "total_tender": row["total_tender"],
                "total_menang": row["total_menang"],
                "total_nilai_kontrak": row["total_nilai_kontrak"],
                "fraud_risk_score": total_score,
                "kategori_risiko": risk_tier,
                "indikator_risiko": flags if flags else ["Independen / Bersih"],
            }
        )

    scored_rows.sort(key=lambda x: (-x["fraud_risk_score"], -x["total_nilai_kontrak"]))

    # Fetch subgraph of high-risk vendors (>= 45) so graph highlights risk clusters cleanly
    top_ids = [r["id_penyedia"] for r in scored_rows if r["fraud_risk_score"] >= 45]
    sub_res = neo4j_client.run_read_query(
        """
        MATCH (v:Penyedia)
        WHERE v.id_penyedia IN $ids
        OPTIONAL MATCH (v)-[r1:BERKANTOR_DI]->(alm:AlamatKantor)
        OPTIONAL MATCH (v)<-[r2:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)
        OPTIONAL MATCH (v)-[r3:SUBKONTRAK_KE]->(v2:Penyedia)
        RETURN v, r1, alm, r2, ind, r3, v2
        """,
        {"ids": top_ids},
    )

    return {
        "records": scored_rows,
        "graph": sub_res["graph"],
        "row_count": len(scored_rows),
        "engine": engine_used,
    }


def execute_vital_query(query_id: int, params: dict[str, Any] | None = None) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise KeyError(f"Query ID {query_id} tidak ditemukan (harus 1-8).")

    meta = VITAL_QUERIES_META[query_id]
    merged_params = {**meta["default_params"], **(params or {})}

    if query_id == 7:
        result = compute_query_7_composite_risk()
    else:
        result = neo4j_client.run_read_query(meta["cypher"], merged_params)

    return {
        "id": meta["id"],
        "module": meta["module"],
        "author": meta["author"],
        "title": meta["title"],
        "business_question": meta["business_question"],
        "cypher": meta["cypher"],
        "params": merged_params,
        "row_count": result["row_count"],
        "records": result["records"],
        "graph": result["graph"],
        "engine": result.get("engine", "Neo4j Cypher"),
    }


def get_graph_algorithms_summary() -> dict[str, Any]:
    """Summary metrics from Graph Reasoning algorithms for dashboard & modal insights."""
    q7 = compute_query_7_composite_risk()
    records = q7["records"]
    high_risk = [r for r in records if r["fraud_risk_score"] >= 45]
    critical_risk = [r for r in records if r["fraud_risk_score"] >= 70]
    clusters = sorted({r["wcc_cluster_size"] for r in records if r["wcc_cluster_size"] > 5}, reverse=True)
    return {
        "engine": q7["engine"],
        "total_vendors_analyzed": len(records),
        "high_risk_count": len(high_risk),
        "critical_risk_count": len(critical_risk),
        "distinct_collusion_cluster_sizes": clusters,
        "top_risk_vendors": records[:8],
    }
