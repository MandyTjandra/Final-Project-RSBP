# Final-Project-RSBP — AuditLPSE

Repository Final Project **Rekayasa Sistem Berbasis Pengetahuan (RSBP) 2026**:  
**AuditLPSE: Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik** berbasis **Neo4j Graph Database**, **FastAPI**, dan **React + `react-force-graph-2d`**.

## Struktur Utama
- [`audit-lpse/`](audit-lpse/) — Monorepo aplikasi lengkap:
  - `database/dump/audit-lpse.dump` — File dump Neo4j siap-import untuk Neo4j Desktop (175 nodes, 389 relationships)
  - `database/seed_neo4j_desktop.cypher` — Skrip Cypher 1-klik khusus Neo4j Desktop Browser
  - `database/seed_neo4j.cypher` & `database/seed_runner.py` — Skrip & runner seed otomatis
  - `database/generate_dataset.py` & `database/csv/` — Generator dataset & export CSV
  - `backend/` — Server REST API FastAPI + 8 Kueri Vital + Live Read-Only Cypher Sandbox + GDS/Pure-Cypher Graph Reasoner
  - `frontend/` — Dashboard forensik React + Vite + Tailwind CSS + Force-Directed Graph
  - `docker-compose.yml` — Setup opsional Neo4j 5.26 Community + APOC + GDS

## Panduan Menjalankan (Untuk Anggota Kelompok)
Silakan baca panduan lengkap pada [**`audit-lpse/README.md`**](audit-lpse/README.md).
