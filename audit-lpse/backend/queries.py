"""
AuditLPSE Vital Audit Queries & Graph Algorithms
------------------------------------------------
Implements all 8 vital investigative Cypher queries across 4 team modules,
emphasizing multi-hop relationship traversal, path patterns, and Graph Reasoning
Algorithms (WCC, Betweenness Centrality, Cycle Detection, Shortest Path)
with seamless GDS-to-Pure-Cypher fallback for AuraDB Free.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from neo4j.exceptions import ClientError

from neo4j_client import neo4j_client

# =============================================================================
# 12 VITAL QUERIES METADATA & CYPHER DEFINITIONS (3 PER ANGGOTA)
#   Mandy  : Q1-Q3
#   Aqil   : Q4-Q6
#   Nawfal : Q7-Q9
#   Afsal  : Q10-Q12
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
     collect(DISTINCT
       v1.nama_perusahaan + ' <-[:' + type(r1) + ']- ' +
       coalesce(shared.nama, shared.alamat_lengkap) +
       ' -[:' + type(r2) + ']-> ' + v2.nama_perusahaan
     ) AS rantai_relasi_afiliasi,
     collect(DISTINCT shared) AS _shared_nodes,
     collect(DISTINCT r1) + collect(DISTINCT r2) AS _shared_rels
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       t.nilai_hps AS nilai_hps,
       v1.nama_perusahaan AS penyedia_1,
       b1.nilai_penawaran AS penawaran_1,
       v2.nama_perusahaan AS penyedia_2,
       b2.nilai_penawaran AS penawaran_2,
       rantai_relasi_afiliasi,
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
     collect(DISTINCT
       '[:' + type(r1) + ' & :' + type(r2) + '] via ' +
       coalesce(shared.nama, shared.alamat_lengkap)
     ) AS jalur_relasi_terafiliasi,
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
       jalur_relasi_terafiliasi,
       [t, v1, v2] + _shared_nodes AS _graph_nodes,
       [b1, b2] + _shared_rels AS _graph_rels
ORDER BY selisih_antar_penawar_persen ASC, t.kode_rup
""".strip()

QUERY_3_CYPHER = """
MATCH (inst:InstansiPemerintah)-[m:MENGADAKAN]->(t:PaketTender)<-[b:MENGAJUKAN_PENAWARAN]-(v:Penyedia)<-[r:MENJABAT_DI|MEMILIKI_SAHAM]-(shared:Individu)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
WITH inst, shared, v,
     collect(DISTINCT type(r)) AS rel_pengendali,
     collect(DISTINCT r) AS r_rels_v,
     count(DISTINCT t) AS jumlah_ikut,
     count(DISTINCT w) AS jumlah_menang
WHERE jumlah_ikut >= $min_tenders AND jumlah_menang >= 1
WITH inst, shared,
     collect(v) AS vendor_nodes,
     reduce(acc = [], x IN collect(r_rels_v) | acc + x) AS _r_rels,
     collect(v.nama_perusahaan + ' (' + toString(jumlah_menang) + '/' + toString(jumlah_ikut) + ' menang)') AS anggota_klaster,
     collect(
       shared.nama + ' -[' +
       reduce(s = '', x IN rel_pengendali | CASE WHEN s = '' THEN ':' + x ELSE s + '|:' + x END) +
       ']-> ' + v.nama_perusahaan
     ) AS relasi_aktor_ke_vendor,
     count(DISTINCT v) AS jumlah_anggota_rotasi
WHERE jumlah_anggota_rotasi >= 2
UNWIND vendor_nodes AS v_rot
MATCH (inst)-[m:MENGADAKAN]->(t:PaketTender)<-[w:MEMENANGKAN]-(v_rot)
MATCH (v_rot)-[:MENGAJUKAN_PENAWARAN]->(t)
WITH inst, shared, vendor_nodes, _r_rels, anggota_klaster, relasi_aktor_ke_vendor, t, m, w, v_rot
ORDER BY t.tahun_anggaran ASC, w.tanggal_penetapan ASC, t.kode_rup ASC
WITH inst, shared, vendor_nodes, _r_rels, anggota_klaster, relasi_aktor_ke_vendor,
     collect(DISTINCT t.tahun_anggaran) AS daftar_tahun,
     collect(DISTINCT t) AS _tenders,
     collect(DISTINCT m) AS _m_rels,
     collect(DISTINCT w) AS _w_rels,
     collect({
       tahun: t.tahun_anggaran,
       tanggal: w.tanggal_penetapan,
       kode_rup: t.kode_rup,
       id_vendor: v_rot.id_penyedia,
       nama_vendor: v_rot.nama_perusahaan
     }) AS win_events
WHERE size(daftar_tahun) >= $min_years
WITH inst, shared, vendor_nodes, _r_rels, anggota_klaster, relasi_aktor_ke_vendor,
     daftar_tahun, _tenders, _m_rels, _w_rels, win_events,
     [i IN range(0, size(win_events) - 2)
      WHERE win_events[i].id_vendor <> win_events[i + 1].id_vendor |
      win_events[i].nama_vendor + ' -> ' + win_events[i + 1].nama_vendor] AS transisi_giliran,
     size([i IN range(0, size(win_events) - 1)
           WHERE any(j IN range(i + 2, size(win_events) - 1)
                     WHERE win_events[j].id_vendor = win_events[i].id_vendor
                       AND win_events[i + 1].id_vendor <> win_events[i].id_vendor)]) > 0 AS ada_siklus_kembali
OPTIONAL MATCH (v_bid:Penyedia)-[b_all:MENGAJUKAN_PENAWARAN]->(t_all:PaketTender)
WHERE v_bid IN vendor_nodes AND t_all IN _tenders
WITH inst, shared, vendor_nodes, _r_rels, anggota_klaster, relasi_aktor_ke_vendor,
     daftar_tahun, _tenders, _m_rels, _w_rels, win_events, transisi_giliran, ada_siklus_kembali,
     collect(DISTINCT b_all) AS _all_b_rels
RETURN inst.nama_instansi AS instansi,
       shared.nama AS aktor_pengendali,
       daftar_tahun,
       anggota_klaster,
       relasi_aktor_ke_vendor,
       [e IN win_events |
         toString(e.tahun) + ' (' + coalesce(e.tanggal, '-') + ') ' +
         e.kode_rup + ' <-[:MEMENANGKAN]- ' + e.nama_vendor
       ] AS urutan_kronologis_menang,
       size(transisi_giliran) AS jumlah_pergantian_pemenang,
       transisi_giliran,
       ada_siklus_kembali,
       [inst, shared] + vendor_nodes + _tenders AS _graph_nodes,
       _r_rels + _m_rels + _all_b_rels + _w_rels AS _graph_rels
ORDER BY size(win_events) DESC, size(daftar_tahun) DESC
""".strip()

QUERY_4_CYPHER = """
MATCH (inst:InstansiPemerintah)-[m:MENGADAKAN]->(t:PaketTender)<-[b:MENGAJUKAN_PENAWARAN]-(v:Penyedia)<-[r:MENJABAT_DI|MEMILIKI_SAHAM]-(shared:Individu)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
WITH inst, shared, v,
     collect(DISTINCT type(r)) AS rel_pengendali,
     count(DISTINCT t) AS jumlah_ikut,
     count(DISTINCT w) AS jumlah_menang,
     collect(DISTINCT CASE WHEN w IS NOT NULL THEN toString(t.tahun_anggaran) + ' ' + t.kode_rup + ' <-[:MEMENANGKAN]- ' + v.nama_perusahaan ELSE null END) AS kemenangan_v,
     collect(DISTINCT t) AS _tenders,
     collect(DISTINCT m) AS _m_rels,
     collect(DISTINCT b) AS _b_rels,
     collect(DISTINCT w) AS _w_rels,
     collect(DISTINCT r) AS _r_rels
WHERE jumlah_ikut >= $min_tenders AND jumlah_menang >= 1
WITH inst, shared,
     collect(v.nama_perusahaan + ' (' + toString(jumlah_menang) + '/' + toString(jumlah_ikut) + ' menang)') AS anggota_klaster,
     collect(
       shared.nama + ' -[' +
       reduce(s = '', x IN rel_pengendali | CASE WHEN s = '' THEN ':' + x ELSE s + '|:' + x END) +
       ']-> ' + v.nama_perusahaan
     ) AS relasi_aktor_ke_vendor,
     reduce(acc = [], x IN collect(kemenangan_v) | acc + [y IN x WHERE y IS NOT NULL]) AS urutan_relasi_menang,
     count(DISTINCT v) AS jumlah_anggota_rotasi,
     collect(v) AS _vendors,
     reduce(acc = [], x IN collect(_tenders) | acc + x) AS _all_tenders,
     reduce(acc = [], x IN collect(_m_rels) | acc + x) AS _all_m,
     reduce(acc = [], x IN collect(_b_rels) | acc + x) AS _all_b,
     reduce(acc = [], x IN collect(_w_rels) | acc + x) AS _all_w,
     reduce(acc = [], x IN collect(_r_rels) | acc + x) AS _all_r
WHERE jumlah_anggota_rotasi >= 2
RETURN inst.nama_instansi AS instansi,
       shared.nama AS aktor_pengendali,
       relasi_aktor_ke_vendor,
       urutan_relasi_menang,
       anggota_klaster,
       [inst, shared] + _vendors + _all_tenders AS _graph_nodes,
       _all_m + _all_b + _all_w + _all_r AS _graph_rels
ORDER BY size(urutan_relasi_menang) DESC
""".strip()

QUERY_5_CYPHER = """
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
     collect(DISTINCT CASE
       WHEN shared IS NOT NULL THEN comp.nama_perusahaan + ' <-[:' + type(r1) + ']- ' + shared.nama + ' -[:' + type(r2) + ']-> ' + winner.nama_perusahaan
       ELSE comp.nama_perusahaan + ' -[:MENGAJUKAN_PENAWARAN]-> ' + t.kode_rup + ' <-[:MEMENANGKAN]- ' + winner.nama_perusahaan
     END) AS rantai_relasi_pendamping,
     count(DISTINCT t) AS tender_bersama_klaster
WITH comp, total_penawaran, tender_bersama_klaster,
     round((toFloat(tender_bersama_klaster) / total_penawaran) * 100, 1) AS co_occurrence_persen,
     [x IN cluster_winners | x.nama_perusahaan] AS klaster_pemenang_terkait,
     rantai_relasi_pendamping,
     comp_tenders, _bc_rels, cluster_winners, _w_rels, _shared_nodes, _aff_rels
WHERE (toFloat(tender_bersama_klaster) / total_penawaran) > $min_cooccurrence
RETURN comp.id_penyedia AS id_penyedia,
       comp.nama_perusahaan AS peserta_pendamping,
       co_occurrence_persen,
       klaster_pemenang_terkait,
       rantai_relasi_pendamping,
       total_penawaran,
       0 AS total_kemenangan,
       [comp] + comp_tenders + cluster_winners + _shared_nodes AS _graph_nodes,
       _bc_rels + _w_rels + _aff_rels AS _graph_rels
ORDER BY total_penawaran DESC, co_occurrence_persen DESC
""".strip()

QUERY_6_CYPHER = """
MATCH (comp:Penyedia)-[:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
WHERE NOT EXISTS { (comp)-[:MEMENANGKAN]->(:PaketTender) }
WITH comp, collect(DISTINCT t) AS comp_tenders
WHERE size(comp_tenders) >= $min_bids
UNWIND comp_tenders AS t
MATCH (winner:Penyedia)-[:MEMENANGKAN]->(t)
WHERE winner <> comp
WITH comp, size(comp_tenders) AS total_penawaran, winner,
     collect(DISTINCT t.kode_rup) AS daftar_kode_rup,
     count(DISTINCT t) AS jumlah_kalah_oleh_winner
WHERE jumlah_kalah_oleh_winner >= $min_same_winner
OPTIONAL MATCH (comp)<-[r1:MENJABAT_DI|MEMILIKI_SAHAM]-(shared:Individu)-[r2:MENJABAT_DI|MEMILIKI_SAHAM]->(winner)
WITH comp, winner, total_penawaran, jumlah_kalah_oleh_winner, daftar_kode_rup,
     round((toFloat(jumlah_kalah_oleh_winner) / total_penawaran) * 100, 1) AS persentase_bersama,
     collect(DISTINCT shared.nama) AS individu_sama,
     collect(DISTINCT shared) AS _shared_nodes,
     collect(DISTINCT r1) + collect(DISTINCT r2) AS _aff_rels,
     collect(DISTINCT
       CASE
         WHEN shared IS NOT NULL THEN shared.nama + ' (comp :' + type(r1) + ' | winner :' + type(r2) + ')'
         ELSE null
       END
     ) AS detail_relasi_individu
MERGE (comp)-[pb:PUPPET_BIDDER_OF]->(winner)
SET pb.total_penawaran_puppet = total_penawaran,
    pb.jumlah_tender_bersama = jumlah_kalah_oleh_winner,
    pb.persentase_bersama = persentase_bersama,
    pb.daftar_kode_rup = daftar_kode_rup,
    pb.terafiliasi_individu = size(individu_sama) > 0,
    pb.individu_sama = individu_sama,
    pb.detail_relasi_individu = [x IN detail_relasi_individu WHERE x IS NOT NULL],
    pb.updated_at = datetime()
RETURN comp.id_penyedia AS id_puppet,
       comp.nama_perusahaan AS puppet_bidder,
       winner.id_penyedia AS id_winner,
       winner.nama_perusahaan AS pemenang_berulang,
       pb.jumlah_tender_bersama AS tender_bersama,
       pb.total_penawaran_puppet AS total_penawaran,
       pb.persentase_bersama AS persentase_bersama,
       pb.daftar_kode_rup AS daftar_kode_rup,
       pb.terafiliasi_individu AS ada_individu_sama,
       pb.individu_sama AS individu_sama,
       pb.detail_relasi_individu AS detail_relasi_individu,
       [comp, winner] + _shared_nodes AS _graph_nodes,
       [pb] + _aff_rels AS _graph_rels
ORDER BY pb.jumlah_tender_bersama DESC, pb.persentase_bersama DESC, comp.id_penyedia
""".strip()

QUERY_7_CYPHER = """
MATCH (ppk:PejabatPengadaan)-[resp:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender)<-[win:MEMENANGKAN]-(v:Penyedia)<-[gov:MENJABAT_DI|MEMILIKI_SAHAM]-(aktor:Individu)
MATCH p = shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(aktor))
WITH ppk, resp, t, win, v, aktor, p,
     collect(DISTINCT coalesce(gov.jabatan, 'Pemegang Saham ' + toString(gov.persentase_saham) + '%')) AS peran_di_vendor,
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
       (ppk.nama + ' -[:BERTANGGUNG_JAWAB_ATAS]-> ' + t.kode_rup + ' <-[:MEMENANGKAN]- ' + v.nama_perusahaan + ' <-[' +
        reduce(s = '', x IN peran_di_vendor | CASE WHEN s = '' THEN x ELSE s + ', ' + x END) + ']- ' + aktor.nama) AS jalur_konflik_lengkap,
       p AS _path_coi,
       [ppk, t, v, aktor] AS _graph_nodes,
       [resp, win] + _gov_rels AS _graph_rels
ORDER BY jarak_hop_keluarga ASC, nilai_kontrak DESC
""".strip()

QUERY_8_CYPHER = """
MATCH (pemenang:Penyedia)-[win:MEMENANGKAN]->(t:PaketTender)<-[bid_kalah:MENGAJUKAN_PENAWARAN]-(subkon:Penyedia)
MATCH (pemenang)-[sub:SUBKONTRAK_KE]->(subkon)
WHERE NOT EXISTS { (subkon)-[:MEMENANGKAN]->(t) }
  AND sub.persentase_kontrak > $min_subkon_pct
OPTIONAL MATCH (pemenang)<-[r1:MENJABAT_DI]-(d1:Individu)-[fam:TERAFILIASI_KELUARGA]-(d2:Individu)-[r2:MENJABAT_DI]->(subkon)
RETURN t.kode_rup AS kode_rup,
       t.nama_paket AS nama_paket,
       pemenang.nama_perusahaan AS pemenang_utama,
       subkon.nama_perusahaan AS subkontraktor_eks_peserta,
       win.nilai_kontrak AS nilai_kontrak,
       sub.nilai_subkon AS nilai_subkon,
       sub.persentase_kontrak AS persentase_subkon,
       coalesce(fam.hubungan, 'Tidak Terdeteksi') AS afiliasi_keluarga_pengurus,
       (pemenang.nama_perusahaan + ' -[:MEMENANGKAN]-> ' + t.kode_rup + ' <-[:MENGAJUKAN_PENAWARAN]- ' +
        subkon.nama_perusahaan + ' | [:SUBKONTRAK_KE ' + toString(sub.persentase_kontrak) + '%]') AS rantai_relasi_subkon,
       [t, pemenang, subkon, d1, d2] AS _graph_nodes,
       [win, bid_kalah, sub, r1, fam, r2] AS _graph_rels
ORDER BY sub.persentase_kontrak DESC
""".strip()

QUERY_9_CYPHER = """
MATCH (ppk:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender)<-[win:MEMENANGKAN]-(v:Penyedia)<-[gov:MENJABAT_DI|MEMILIKI_SAHAM]-(aktor:Individu)
WHERE ppk <> aktor
MATCH p = shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(aktor))
WITH ppk, aktor, t, win, v, p,
     v.nama_perusahaan + ' [' +
       reduce(s = '', x IN collect(DISTINCT coalesce(gov.jabatan, 'Pemegang Saham ' + toString(gov.persentase_saham) + '%')) |
              CASE WHEN s = '' THEN x ELSE s + ', ' + x END) +
     ']' AS peran_vendor_str
ORDER BY length(p) ASC, t.kode_rup ASC
WITH ppk, aktor,
     head(collect(p)) AS _fam_path,
     head(collect(length(p))) AS jarak_hop_keluarga,
     head(collect([r IN relationships(p) | r.hubungan])) AS rantai_hubungan,
     collect(DISTINCT t.kode_rup) AS daftar_kode_rup,
     collect(DISTINCT v.nama_perusahaan) AS daftar_vendor_pemenang,
     collect(DISTINCT peran_vendor_str) AS peran_aktor_di_vendor,
     count(DISTINCT t) AS jumlah_tender_konflik,
     sum(win.nilai_kontrak) AS total_nilai_kontrak
MERGE (ppk)-[rel:TERINDIKASI_KONFLIK_KEPENTINGAN]->(aktor)
SET rel.jarak_hop_keluarga = jarak_hop_keluarga,
    rel.rantai_hubungan = rantai_hubungan,
    rel.daftar_kode_rup = daftar_kode_rup,
    rel.daftar_vendor_pemenang = daftar_vendor_pemenang,
    rel.peran_aktor_di_vendor = peran_aktor_di_vendor,
    rel.jumlah_tender_konflik = jumlah_tender_konflik,
    rel.total_nilai_kontrak = total_nilai_kontrak,
    rel.sumber_query = 'Q7',
    rel.updated_at = datetime()
RETURN ppk.id_individu AS id_ppk,
       ppk.nama AS pejabat_pengadaan,
       aktor.id_individu AS id_aktor,
       aktor.nama AS aktor_perusahaan,
       rel.jarak_hop_keluarga AS jarak_hop,
       rel.rantai_hubungan AS rantai_hubungan,
       rel.peran_aktor_di_vendor AS peran_aktor_di_vendor,
       rel.jumlah_tender_konflik AS jumlah_tender,
       rel.daftar_kode_rup AS daftar_kode_rup,
       rel.total_nilai_kontrak AS total_nilai_kontrak,
       [ppk, aktor] + nodes(_fam_path) AS _graph_nodes,
       [rel] + relationships(_fam_path) AS _graph_rels
ORDER BY rel.jarak_hop_keluarga ASC, rel.total_nilai_kontrak DESC
""".strip()

# Pure Cypher version of Query 10 (used in Live Cypher Editor)
QUERY_10_CYPHER = """
MATCH (v:Penyedia)
OPTIONAL MATCH (v)-[:BERKANTOR_DI]->(alm:AlamatKantor)<-[:BERKANTOR_DI]-(v_alm:Penyedia)
WHERE v_alm <> v
WITH v, alm, collect(DISTINCT v_alm.nama_perusahaan) AS rekan_sealamat_list
OPTIONAL MATCH (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v_ind:Penyedia)
WHERE v_ind <> v
WITH v, alm, rekan_sealamat_list,
     collect(DISTINCT ind.nama) AS aktor_penghubung,
     collect(DISTINCT v_ind.nama_perusahaan) AS rekan_pengurus_list
OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
OPTIONAL MATCH (v)-[sub:SUBKONTRAK_KE]->(sub_t:Penyedia)
WITH v, alm, rekan_sealamat_list, aktor_penghubung, rekan_pengurus_list,
     count(DISTINCT t) AS total_tender,
     count(DISTINCT w) AS total_menang,
     reduce(s = 0, x IN collect(DISTINCT w) | s + coalesce(x.nilai_kontrak, 0)) AS total_nilai_kontrak,
     collect(DISTINCT sub_t.nama_perusahaan) AS target_subkon
WITH v, alm, rekan_sealamat_list, aktor_penghubung, rekan_pengurus_list,
     total_tender, total_menang, total_nilai_kontrak, target_subkon,
     CASE WHEN v.tahun_berdiri >= 2024 AND total_nilai_kontrak >= 5000000000 THEN 15 ELSE 0 END AS skor_perusahaan_baru,
     CASE WHEN size(rekan_sealamat_list) > 0 THEN 20 ELSE 0 END AS skor_alamat_bersama,
     CASE WHEN size(rekan_pengurus_list) > 0 THEN 30 ELSE 0 END AS skor_afiliasi_pengurus,
     CASE WHEN size(target_subkon) > 0 THEN 25 ELSE 0 END AS skor_subkon_semu
RETURN v.id_penyedia AS id_penyedia,
       v.nama_perusahaan AS nama_perusahaan,
       v.tahun_berdiri AS tahun_berdiri,
       aktor_penghubung,
       rekan_pengurus_list + rekan_sealamat_list AS vendor_terhubung_relasi,
       total_nilai_kontrak,
       (skor_perusahaan_baru + skor_alamat_bersama + skor_afiliasi_pengurus + skor_subkon_semu) AS fraud_risk_score,
       v AS _v_node,
       alm AS _alm_node
ORDER BY fraud_risk_score DESC, total_nilai_kontrak DESC
LIMIT 20
""".strip()

QUERY_11_CYPHER = """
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
OPTIONAL MATCH (v)<-[rm:MENJABAT_DI]-(pengurus:Individu)
OPTIONAL MATCH (v)-[bk:BERKANTOR_DI]->(alm:AlamatKantor)
OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
WITH v, alm, bk,
     collect(DISTINCT pengurus.nama + ' (' + rm.jabatan + ')') AS pengurus_independen,
     collect(DISTINCT pengurus) AS _p_nodes,
     collect(DISTINCT rm) AS _rm_rels,
     count(DISTINCT b) AS jumlah_tender_diikuti,
     count(DISTINCT w) AS jumlah_kemenangan,
     round(avg(b.selisih_hps_persen), 2) AS rata_selisih_hps_persen,
     collect(DISTINCT b) AS _b_rels,
     collect(DISTINCT t) AS _t_nodes
RETURN v.id_penyedia AS id_penyedia,
       v.nama_perusahaan AS nama_perusahaan,
       CASE WHEN v:PenyediaIT THEN 'Penyedia IT' ELSE 'Kontraktor Konstruksi' END AS spesialisasi,
       v.tahun_berdiri AS tahun_berdiri,
       alm.kota AS kota,
       pengurus_independen,
       ('0 relasi afiliasi | Kantor ' + coalesce(alm.tipe_gedung, '-') + ' | ' + toString(jumlah_kemenangan) + '/' + toString(jumlah_tender_diikuti) + ' menang') AS jejak_relasi_terverifikasi,
       rata_selisih_hps_persen,
       [v, alm] + _p_nodes + _t_nodes AS _graph_nodes,
       [bk] + _rm_rels + _b_rels AS _graph_rels
ORDER BY jumlah_kemenangan DESC, rata_selisih_hps_persen ASC
""".strip()

QUERY_12_CYPHER = """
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
WITH v,
     count(DISTINCT b) AS jumlah_tender_diikuti,
     count(DISTINCT w) AS jumlah_kemenangan,
     round(avg(b.selisih_hps_persen), 2) AS rata_selisih_hps_persen
WHERE jumlah_kemenangan >= $min_wins
MERGE (rv:EntitasPendukung:RekomendasiVendor {id_rekomendasi: 'REKOM-HPS-GLOBAL'})
  ON CREATE SET rv.nama = 'Rekomendasi Vendor Bersih (Benchmarking HPS)',
                rv.kriteria = 'Q11: Berdiri < max_tahun_berdiri, 0 afiliasi pengurus/saham, 0 alamat bersama, 0 keluarga 1-3 hop, 0 subkon',
                rv.created_at = datetime()
MERGE (v)-[r:DIREKOMENDASIKAN_KE]->(rv)
SET r.spesialisasi = CASE WHEN v:PenyediaIT THEN 'Penyedia IT' ELSE 'Kontraktor Konstruksi' END,
    r.tahun_berdiri = v.tahun_berdiri,
    r.jumlah_tender_diikuti = jumlah_tender_diikuti,
    r.jumlah_kemenangan = jumlah_kemenangan,
    r.rata_selisih_hps_persen = rata_selisih_hps_persen,
    r.sumber_query = 'Q11',
    r.updated_at = datetime()
RETURN v.id_penyedia AS id_penyedia,
       v.nama_perusahaan AS nama_perusahaan,
       r.spesialisasi AS spesialisasi,
       r.tahun_berdiri AS tahun_berdiri,
       r.jumlah_tender_diikuti AS jumlah_tender,
       r.jumlah_kemenangan AS jumlah_kemenangan,
       r.rata_selisih_hps_persen AS rata_selisih_hps_persen,
       rv.id_rekomendasi AS node_tujuan,
       [v, rv] AS _graph_nodes,
       [r] AS _graph_rels
ORDER BY r.jumlah_kemenangan DESC, r.rata_selisih_hps_persen ASC
""".strip()


VITAL_QUERIES_META: dict[int, dict[str, Any]] = {
    1: {
        "id": 1,
        "module": "Mandy — Cover Bidding & Siklus",
        "author": "Mandy",
        "title": "Q1: Penelusuran Relasi Afiliasi Co-Bidding",
        "business_question": "Bagaimana pola relasi tersembunyi (berbagi relasi :MENJABAT_DI, :MEMILIKI_SAHAM, atau :BERKANTOR_DI) yang menghubungkan dua atau lebih penyedia peserta pada paket tender yang sama?",
        "relationship_pattern": "(:Penyedia)-[:MENGAJUKAN_PENAWARAN]->(:PaketTender)<-[:MENGAJUKAN_PENAWARAN]-(:Penyedia)  &  [:MENJABAT_DI | :MEMILIKI_SAHAM | :BERKANTOR_DI]",
        "reasoning_type": "2-Hop Shared Entity Traversal",
        "relationship_focus": "Menelusuri rantai relasi 2-hop antar-kompetitor melalui entitas pengendali (:Individu) atau lokasi (:AlamatKantor) yang sama.",
        "cypher": QUERY_1_CYPHER,
        "default_params": {},
        "is_write": False,
    },
    2: {
        "id": 2,
        "module": "Mandy — Cover Bidding & Siklus",
        "author": "Mandy",
        "title": "Q2: Korelasi Afiliasi & Klaster Harga Semu (< Threshold%)",
        "business_question": "Pasangan penyedia mana yang terhubung oleh relasi afiliasi sekaligus mengajukan relasi :MENGAJUKAN_PENAWARAN pada tender yang sama dengan jarak selisih HPS sangat rapat (< 1.5%) sebagai indikasi persaingan semu?",
        "relationship_pattern": "(v1)-[:MENGAJUKAN_PENAWARAN]->(t)<-[:MENGAJUKAN_PENAWARAN]-(v2)  WHERE  (v1)-[:MENJABAT_DI|:MEMILIKI_SAHAM|:BERKANTOR_DI*2]-(v2)",
        "reasoning_type": "Affiliated Bidding Triangle",
        "relationship_focus": "Menggabungkan pola segitiga relasi penawaran ke paket tender dengan jalur relasi kepemilikan/kepengurusan/domisili bersama.",
        "cypher": QUERY_2_CYPHER,
        "default_params": {"threshold": 1.5},
        "is_write": False,
    },
    3: {
        "id": 3,
        "module": "Mandy — Cover Bidding & Siklus",
        "author": "Mandy",
        "title": "Q3: Siklus Giliran Pemenang Lintas-Tahun (Kronologis)",
        "business_question": "Bagaimana rantai relasi [:MENGADAKAN], [:MENGAJUKAN_PENAWARAN], dan [:MEMENANGKAN] membentuk siklus giliran pemenang lintas-tahun di instansi yang sama antar-vendor yang dikendalikan satu :Individu?",
        "relationship_pattern": "(:InstansiPemerintah)-[:MENGADAKAN]->(:PaketTender)<-[:MENGAJUKAN_PENAWARAN|:MEMENANGKAN]-(:Penyedia)<-[:MENJABAT_DI|:MEMILIKI_SAHAM]-(:Individu)  [ORDER BY tahun_anggaran, tanggal_penetapan]",
        "reasoning_type": "Chronological Cross-Year Cycle",
        "relationship_focus": "Mengurutkan kronologis relasi :MEMENANGKAN lintas-tahun (>= 2 tahun) di instansi yang sama, menghitung transisi giliran, dan mendeteksi siklus kembali (A -> B -> C -> A).",
        "cypher": QUERY_3_CYPHER,
        "default_params": {"min_tenders": 3, "min_years": 2},
        "is_write": False,
    },
    4: {
        "id": 4,
        "module": "Aqil — Rotasi & Puppet Bidder",
        "author": "Aqil",
        "title": "Q4: Rantai Rotasi Kemenangan di Bawah Aktor Pengendali",
        "business_question": "Instansi dan aktor pengendali (:Individu) mana yang menunjukkan pola rotasi kemenangan antar-vendor dalam klaster yang sama melalui rantai :MENGADAKAN, :MENGAJUKAN_PENAWARAN, dan :MEMENANGKAN?",
        "relationship_pattern": "(:InstansiPemerintah)-[:MENGADAKAN]->(:PaketTender)<-[:MENGAJUKAN_PENAWARAN|:MEMENANGKAN]-(:Penyedia)<-[:MENJABAT_DI|:MEMILIKI_SAHAM]-(:Individu)",
        "reasoning_type": "Multi-Hop Rotation Cluster",
        "relationship_focus": "Mengelompokkan klaster vendor di bawah satu aktor pengendali pada instansi yang sama beserta riwayat rasio menang/ikut tender.",
        "cypher": QUERY_4_CYPHER,
        "default_params": {"min_tenders": 3},
        "is_write": False,
    },
    5: {
        "id": 5,
        "module": "Aqil — Rotasi & Puppet Bidder",
        "author": "Aqil",
        "title": "Q5: Pelacakan Peserta Pendamping Serial (Puppet Bidders)",
        "business_question": "Penyedia mana yang hanya memiliki relasi :MENGAJUKAN_PENAWARAN tanpa relasi :MEMENANGKAN (>= 5 tender) dan jalur penawarannya > 80% selalu beririsan serta terafiliasi saham/pengurus dengan klaster pemenang?",
        "relationship_pattern": "(comp)-[:MENGAJUKAN_PENAWARAN]->(t)<-[:MEMENANGKAN]-(winner)  &  (comp)<-[:MENJABAT_DI|:MEMILIKI_SAHAM]-(:Individu)-[:MEMILIKI_SAHAM]->(winner)",
        "reasoning_type": "Co-Bidding Companion Graph Pattern",
        "relationship_focus": "Mengungkap peran relasi pendampingan (shadow bidder) melalui keterhubungan ke paket tender pemenang dan irisan relasi pemegang saham.",
        "cypher": QUERY_5_CYPHER,
        "default_params": {"min_bids": 5, "min_cooccurrence": 0.8},
        "is_write": False,
    },
    6: {
        "id": 6,
        "module": "Aqil — Rotasi & Puppet Bidder",
        "author": "Aqil",
        "title": "Q6: Relasi Otomatis :PUPPET_BIDDER_OF Antar Penyedia",
        "business_question": "Penyedia mana yang berperan sebagai peserta pendamping (puppet bidder), yaitu rutin mengikuti tender melalui [:MENGAJUKAN_PENAWARAN] tetapi tidak pernah memiliki [:MEMENANGKAN], sementara tender yang diikutinya berulang kali dimenangkan oleh penyedia yang sama, dan apakah ada individu yang sama yang menjabat atau memiliki saham di kedua perusahaan?",
        "relationship_pattern": "MERGE (comp:Penyedia)-[:PUPPET_BIDDER_OF]->(winner:Penyedia)  &  OPTIONAL (:Individu)-[:MENJABAT_DI|:MEMILIKI_SAHAM]->(comp & winner)",
        "reasoning_type": "Auto-Materialized Puppet Edge (MERGE)",
        "relationship_focus": "Menarik relasi langsung antar :Penyedia (pendamping 0 kemenangan -> pemenang berulang) sekaligus menandai kesamaan pengurus/pemegang saham.",
        "cypher": QUERY_6_CYPHER,
        "default_params": {"min_bids": 3, "min_same_winner": 2},
        "is_write": True,
        "reset_cypher": "MATCH ()-[r:PUPPET_BIDDER_OF]->() DELETE r",
    },
    7: {
        "id": 7,
        "module": "Nawfal — Konflik & Subkontrak",
        "author": "Nawfal",
        "title": "Q7: Shortest Path Konflik Kepentingan PPK (1–3 Hop)",
        "business_question": "Bagaimana jalur terpendek relasi :TERAFILIASI_KELUARGA (1–3 hop) yang menghubungkan :PejabatPengadaan penanggung jawab tender dengan pengurus/pemegang saham vendor pemenang?",
        "relationship_pattern": "(ppk)-[:BERTANGGUNG_JAWAB_ATAS]->(t)<-[:MEMENANGKAN]-(v)<-[:MENJABAT_DI|:MEMILIKI_SAHAM]-(aktor)  &  shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(aktor))",
        "reasoning_type": "Shortest Path (1–3 Hop COI)",
        "relationship_focus": "Penalaran jalur terpendek (shortestPath) multi-hop lintas relasi keluarga dari pejabat pembuat komitmen ke aktor perusahaan pemenang.",
        "cypher": QUERY_7_CYPHER,
        "default_params": {},
        "is_write": False,
    },
    8: {
        "id": 8,
        "module": "Nawfal — Konflik & Subkontrak",
        "author": "Nawfal",
        "title": "Q8: Segitiga Subkontrak Pinjam Bendera (Pass-Through > 60%)",
        "business_question": "Pada paket tender mana pemenang (:MEMENANGKAN) langsung mengalirkan > 60% nilai kontrak melalui relasi :SUBKONTRAK_KE kepada peserta kalah (:MENGAJUKAN_PENAWARAN) pada tender yang sama, beserta keterkaitan keluarga pengurusnya?",
        "relationship_pattern": "(pemenang)-[:MEMENANGKAN]->(t)<-[:MENGAJUKAN_PENAWARAN]-(subkon)  &  (pemenang)-[:SUBKONTRAK_KE]->(subkon)  &  optional [:TERAFILIASI_KELUARGA]",
        "reasoning_type": "Pass-Through Triangle & Family Link",
        "relationship_focus": "Mendeteksi pola segitiga tertutup antara relasi menang, relasi kalah di tender yang sama, relasi subkontrak > 60%, dan relasi keluarga antar-direktur.",
        "cypher": QUERY_8_CYPHER,
        "default_params": {"min_subkon_pct": 60.0},
        "is_write": False,
    },
    9: {
        "id": 9,
        "module": "Nawfal — Konflik & Subkontrak",
        "author": "Nawfal",
        "title": "Q9: Relasi Otomatis Konflik Kepentingan Antar Individu",
        "business_question": "Bagaimana cara membuat relasi pintas otomatis antar :Individu (dari :PejabatPengadaan ke pengurus/pemegang saham vendor pemenang) berdasarkan kondisi konflik kepentingan Q7?",
        "relationship_pattern": "MERGE (ppk:PejabatPengadaan)-[:TERINDIKASI_KONFLIK_KEPENTINGAN]->(aktor:Individu)  [berdasarkan shortestPath Q7]",
        "reasoning_type": "Auto-Materialized COI Edge (MERGE)",
        "relationship_focus": "Mengagregasi seluruh tender konflik per pasangan (PPK, Aktor) tanpa hitung ganda nilai kontrak, lalu membentuk relasi langsung :TERINDIKASI_KONFLIK_KEPENTINGAN.",
        "cypher": QUERY_9_CYPHER,
        "default_params": {},
        "is_write": True,
        "reset_cypher": "MATCH ()-[r:TERINDIKASI_KONFLIK_KEPENTINGAN]->() DELETE r",
    },
    10: {
        "id": 10,
        "module": "Afsal — Risiko & Vendor Bersih",
        "author": "Afsal",
        "title": "Q10: Pemeringkatan Risiko (WCC & Betweenness Centrality)",
        "business_question": "Entitas penyedia dan aktor pengendali mana yang paling sentral dan berisiko tinggi berdasarkan ukuran komponen terhubung (WCC), Betweenness Centrality aktor penghubung, serta rantai relasi kolusifnya?",
        "relationship_pattern": "Proyeksi [:MENJABAT_DI | :MEMILIKI_SAHAM | :BERKANTOR_DI | :TERAFILIASI_KELUARGA | :SUBKONTRAK_KE] + Jejak Tender & Konflik",
        "reasoning_type": "WCC + Betweenness Centrality",
        "relationship_focus": "Menghitung posisi struktural tiap vendor dan aktor jembatan dalam graf afiliasi menggunakan WCC dan Betweenness Centrality (GDS / Brandes).",
        "cypher": QUERY_10_CYPHER,
        "default_params": {},
        "is_write": False,
    },
    11: {
        "id": 11,
        "module": "Afsal — Risiko & Vendor Bersih",
        "author": "Afsal",
        "title": "Q11: Isolasi Jalur & Rekomendasi Vendor Bersih (HPS)",
        "business_question": "Penyedia mapan mana yang terbukti terisolasi dari seluruh jalur afiliasi mencurigakan (0 jalur relasi pengurus/saham bersama, alamat bersama, keluarga, maupun subkon) dan memiliki rekam jejak relasi penawaran yang sehat?",
        "relationship_pattern": "NOT EXISTS 2-Hop [:MENJABAT_DI|:MEMILIKI_SAHAM|:BERKANTOR_DI]  &  NOT EXISTS [:TERAFILIASI_KELUARGA*1..3]  &  NOT EXISTS [:SUBKONTRAK_KE]",
        "reasoning_type": "0-Path Isolation & Verified Track-Record",
        "relationship_focus": "Membuktikan ketiadaan jalur afiliasi tersembunyi (path isolation) sekaligus memverifikasi relasi pengurus dan riwayat penawaran independen.",
        "cypher": QUERY_11_CYPHER,
        "default_params": {"kategori": "", "max_tahun_berdiri": 2020},
        "is_write": False,
    },
    12: {
        "id": 12,
        "module": "Afsal — Risiko & Vendor Bersih",
        "author": "Afsal",
        "title": "Q12: Relasi Otomatis Vendor Bersih → :RekomendasiVendor",
        "business_question": "Bagaimana cara membuat relasi otomatis dari setiap :Penyedia bersih hasil kondisi Q11 menuju node baru :RekomendasiVendor agar siap dipakai sebagai whitelist benchmarking HPS?",
        "relationship_pattern": "MERGE (v:Penyedia)-[:DIREKOMENDASIKAN_KE]->(rv:EntitasPendukung:RekomendasiVendor)  [berdasarkan syarat isolasi Q11]",
        "reasoning_type": "Auto-Materialized Clean Whitelist (MERGE)",
        "relationship_focus": "Mengevaluasi seluruh kondisi isolasi Q11 lalu mematerialisasikan node :RekomendasiVendor dan relasi :DIREKOMENDASIKAN_KE secara idempoten (sinkron otomatis saat parameter berubah).",
        "cypher": QUERY_12_CYPHER,
        "default_params": {"kategori": "", "max_tahun_berdiri": 2020, "min_wins": 0},
        "is_write": True,
        "reset_cypher": "MATCH (rv:RekomendasiVendor) DETACH DELETE rv",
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
    bridge actors, relationship paths, and new-company anomaly.
    Uses Neo4j GDS when available, falling back seamlessly to Pure-Cypher + Brandes/Union-Find.
    """
    gds_result = _try_gds_algorithms()
    if gds_result is not None:
        comp_sizes, betweenness, engine_used = gds_result
    else:
        engine_used = "Pure-Cypher + Brandes/Union-Find Reasoner"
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

    vendor_query = """
    MATCH (v:Penyedia)
    OPTIONAL MATCH (v)<-[r_ind:MENJABAT_DI|MEMILIKI_SAHAM]-(ind:Individu)
    OPTIONAL MATCH (v)-[r_alm:BERKANTOR_DI]->(alm:AlamatKantor)
    OPTIONAL MATCH (v)-[b:MENGAJUKAN_PENAWARAN]->(t:PaketTender)
    OPTIONAL MATCH (v)-[w:MEMENANGKAN]->(t)
    OPTIONAL MATCH (v)-[sub:SUBKONTRAK_KE]->(sub_target:Penyedia)
    WITH v, alm,
         collect(DISTINCT {eid: elementId(ind), nama: ind.nama}) AS actor_objs,
         count(DISTINCT t) AS total_tender,
         count(DISTINCT w) AS total_menang,
         reduce(s = 0, x IN collect(DISTINCT w) | s + coalesce(x.nilai_kontrak, 0)) AS total_nilai_kontrak,
         collect(DISTINCT sub_target.nama_perusahaan) AS subkon_targets
    OPTIONAL MATCH (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v_shared:Penyedia)
    WHERE v_shared <> v
    WITH v, alm, actor_objs, total_tender, total_menang, total_nilai_kontrak, subkon_targets,
         count(DISTINCT v_shared) AS rekan_pengurus_count
    OPTIONAL MATCH (v)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(v_alm:Penyedia)
    WHERE v_alm <> v
    WITH v, alm, actor_objs, total_tender, total_menang, total_nilai_kontrak, subkon_targets, rekan_pengurus_count,
         count(DISTINCT v_alm) AS rekan_alamat_count
    OPTIONAL MATCH (v)-[b1:MENGAJUKAN_PENAWARAN]->(t_cov:PaketTender)<-[b2:MENGAJUKAN_PENAWARAN]-(v2:Penyedia)
    WHERE v <> v2 AND abs(b1.selisih_hps_persen - b2.selisih_hps_persen) < 1.5
      AND (
        EXISTS { (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(:Individu)-[:MENJABAT_DI|MEMILIKI_SAHAM]->(v2) }
        OR EXISTS { (v)-[:BERKANTOR_DI]->(:AlamatKantor)<-[:BERKANTOR_DI]-(v2) }
      )
    WITH v, alm, actor_objs, total_tender, total_menang, total_nilai_kontrak, subkon_targets,
         rekan_pengurus_count, rekan_alamat_count, count(DISTINCT t_cov) AS cover_bid_count
    OPTIONAL MATCH (v)-[:MEMENANGKAN]->(t_coi:PaketTender)<-[:BERTANGGUNG_JAWAB_ATAS]-(ppk:PejabatPengadaan),
                   (v)<-[:MENJABAT_DI|MEMILIKI_SAHAM]-(a_coi:Individu)
    WHERE EXISTS { (ppk)-[:TERAFILIASI_KELUARGA*1..3]-(a_coi) }
    RETURN elementId(v) AS vendor_eid,
           elementId(alm) AS alm_eid,
           v.id_penyedia AS id_penyedia,
           v.nama_perusahaan AS nama_perusahaan,
           v.tahun_berdiri AS tahun_berdiri,
           alm.tipe_gedung AS tipe_kantor,
           actor_objs,
           total_tender,
           total_menang,
           total_nilai_kontrak,
           subkon_targets,
           rekan_pengurus_count,
           rekan_alamat_count,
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
        actor_objs = [x for x in (row.get("actor_objs") or []) if x and x.get("eid")]

        wcc_size = comp_sizes.get(veid, 1)
        if aeid and comp_sizes.get(aeid, 1) > wcc_size:
            wcc_size = comp_sizes[aeid]

        # Identify central bridge actor with highest Betweenness Centrality
        best_actor_name = "-"
        max_actor_bet = betweenness.get(veid, 0.0)
        for a in actor_objs:
            score_a = betweenness.get(a["eid"], 0.0)
            if score_a >= max_actor_bet:
                max_actor_bet = score_a
                best_actor_name = a.get("nama") or "-"
        if best_actor_name == "-" and actor_objs:
            best_actor_name = actor_objs[0].get("nama") or "-"

        wcc_score = min(25, max(0, (wcc_size - 4) * 3))
        cent_score = min(25, round(max_actor_bet * 0.45))
        cover_rate = (row["cover_bid_count"] / row["total_tender"]) if row["total_tender"] > 0 else 0.0
        subkon_list = [x for x in (row.get("subkon_targets") or []) if x]

        anomaly_score = min(
            35,
            round(cover_rate * 20)
            + (15 if len(subkon_list) > 0 else 0)
            + (15 if row["coi_win_count"] > 0 else 0)
            + (10 if row.get("tipe_kantor") in {"Virtual Office", "Ruko Bersama"} else 0),
        )
        new_co_score = 15 if (row["tahun_berdiri"] >= 2024 and row["total_nilai_kontrak"] >= 5_000_000_000) else 0

        total_score = min(100, wcc_score + cent_score + anomaly_score + new_co_score)
        risk_tier = "KRITIS" if total_score >= 70 else ("TINGGI" if total_score >= 45 else ("SEDANG" if total_score >= 20 else "RENDAH"))

        rel_evidence: list[str] = []
        if row["rekan_pengurus_count"] > 0:
            rel_evidence.append(f"[:MENJABAT_DI/:MEMILIKI_SAHAM] bersama ({row['rekan_pengurus_count']} vendor)")
        if row["rekan_alamat_count"] > 0:
            rel_evidence.append(f"[:BERKANTOR_DI] sama ({row['rekan_alamat_count']} vendor)")
        if row["coi_win_count"] > 0:
            rel_evidence.append(f"[:TERAFILIASI_KELUARGA] ke PPK ({row['coi_win_count']}x)")
        if len(subkon_list) > 0:
            rel_evidence.append(f"[:SUBKONTRAK_KE] -> {', '.join(subkon_list)}")
        if new_co_score > 0:
            rel_evidence.append(f"Vendor baru ({row['tahun_berdiri']}) menang proyek besar")
        if wcc_size > 5:
            rel_evidence.append(f"Klaster WCC ({wcc_size} node)")

        scored_rows.append(
            {
                "id_penyedia": row["id_penyedia"],
                "nama_perusahaan": row["nama_perusahaan"],
                "fraud_risk_score": total_score,
                "kategori_risiko": risk_tier,
                "aktor_penghubung_sentral": f"{best_actor_name} (Bet: {max_actor_bet})",
                "wcc_cluster_size": wcc_size,
                "rantai_relasi_risiko": rel_evidence if rel_evidence else ["0 Relasi Afiliasi (Independen)"],
                "total_nilai_kontrak": row["total_nilai_kontrak"],
                "tahun_berdiri": row["tahun_berdiri"],
            }
        )

    scored_rows.sort(key=lambda x: (-x["fraud_risk_score"], -x["total_nilai_kontrak"]))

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


def _cleanup_rekomendasi_vendor(tx, raw_records: list[dict[str, Any]]) -> None:
    valid_ids = [r["id_penyedia"] for r in raw_records if r.get("id_penyedia")]
    tx.run(
        """
        MATCH (v:Penyedia)-[r:DIREKOMENDASIKAN_KE]->(:RekomendasiVendor {id_rekomendasi: 'REKOM-HPS-GLOBAL'})
        WHERE NOT v.id_penyedia IN $valid_ids
        DELETE r
        """,
        valid_ids=valid_ids,
    ).consume()
    if not valid_ids:
        tx.run(
            """
            MATCH (rv:RekomendasiVendor {id_rekomendasi: 'REKOM-HPS-GLOBAL'})
            WHERE NOT (rv)--()
            DELETE rv
            """
        ).consume()


def _cleanup_coi_edges(tx, raw_records: list[dict[str, Any]]) -> None:
    valid_pairs = [
        [r["id_ppk"], r["id_aktor"]]
        for r in raw_records
        if r.get("id_ppk") and r.get("id_aktor")
    ]
    tx.run(
        """
        MATCH (ppk:Individu)-[r:TERINDIKASI_KONFLIK_KEPENTINGAN]->(aktor:Individu)
        WHERE NOT [ppk.id_individu, aktor.id_individu] IN $valid_pairs
        DELETE r
        """,
        valid_pairs=valid_pairs,
    ).consume()


def _cleanup_puppet_bidders(tx, raw_records: list[dict[str, Any]]) -> None:
    valid_pairs = [
        [r["id_puppet"], r["id_winner"]]
        for r in raw_records
        if r.get("id_puppet") and r.get("id_winner")
    ]
    tx.run(
        """
        MATCH (comp:Penyedia)-[r:PUPPET_BIDDER_OF]->(winner:Penyedia)
        WHERE NOT [comp.id_penyedia, winner.id_penyedia] IN $valid_pairs
        DELETE r
        """,
        valid_pairs=valid_pairs,
    ).consume()


_CLEANUP_BY_QUERY = {
    6: _cleanup_puppet_bidders,
    9: _cleanup_coi_edges,
    12: _cleanup_rekomendasi_vendor,
}


def execute_vital_query(query_id: int, params: dict[str, Any] | None = None) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise KeyError(f"Query ID {query_id} tidak ditemukan (harus 1-12).")

    meta = VITAL_QUERIES_META[query_id]
    merged_params = {**meta["default_params"], **(params or {})}

    if query_id == 10:
        result = compute_query_7_composite_risk()
    elif meta.get("is_write"):
        result = neo4j_client.run_write_query(
            meta["cypher"],
            merged_params,
            cleanup_fn=_CLEANUP_BY_QUERY.get(query_id),
        )
    else:
        result = neo4j_client.run_read_query(meta["cypher"], merged_params)

    return {
        "id": meta["id"],
        "module": meta["module"],
        "author": meta["author"],
        "title": meta["title"],
        "business_question": meta["business_question"],
        "relationship_pattern": meta["relationship_pattern"],
        "reasoning_type": meta["reasoning_type"],
        "relationship_focus": meta["relationship_focus"],
        "cypher": meta["cypher"],
        "params": merged_params,
        "is_write": bool(meta.get("is_write", False)),
        "row_count": result["row_count"],
        "records": result["records"],
        "graph": result["graph"],
        "engine": result.get("engine", "Neo4j Cypher (Write MERGE)" if meta.get("is_write") else "Neo4j Cypher"),
    }


def reset_vital_query(query_id: int) -> dict[str, Any]:
    if query_id not in VITAL_QUERIES_META:
        raise KeyError(f"Query ID {query_id} tidak ditemukan (harus 1-12).")
    meta = VITAL_QUERIES_META[query_id]
    reset_cypher = meta.get("reset_cypher")
    if not reset_cypher:
        raise ValueError(f"Query {query_id} bukan query tulis (tidak ada relasi untuk dihapus).")
    neo4j_client.run_write_query(reset_cypher)
    return {
        "id": query_id,
        "status": "reset",
        "message": f"Node/relasi hasil Q{query_id} berhasil dihapus.",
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
