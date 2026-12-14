# Final-Project-RSBP — AuditLPSE

Repository Final Project **Rekayasa Sistem Berbasis Pengetahuan (RSBP) 2026 — Kelas B (Kelompok 3)**:  
**AuditLPSE: Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik** berbasis **Neo4j Graph Database**, **FastAPI**, dan **React + `react-force-graph-2d`**.

## Anggota Kelompok 3
- **Mandy Alphafyn Imanuel Tjandra** (`5025241173`) — Neo4j setup & seed, Q1–Q2 (Cover Bidding), Dashboard KPI
- **Muh. Aqil Alqadri Syahid** (`5025241161`) — Pola Bid Rotation, Q3–Q4, Graph Explorer 2D
- **Muhammad Nawfal Alfanni D** (`5025241185`) — Relasi keluarga/subkon/alamat, Q5–Q6 (Conflict & Subkon), Tender Inspector
- **Afsal Murtaza** (`5025241190`) — Hierarki 3-tier, Q7–Q8 (Risk & Clean Vendors), Reasoner GDS/Pure-Cypher, Live Cypher Sandbox

## Struktur Utama
- [`audit-lpse/`](audit-lpse/) — Monorepo aplikasi lengkap:
  - `database/dump/audit-lpse.dump` — File dump Neo4j siap-import untuk Neo4j Desktop (`175` nodes, `389` relationships)
  - `database/seed_neo4j_desktop.cypher` — Skrip Cypher 1-klik khusus Neo4j Desktop Browser
  - `database/seed_neo4j.cypher` & `database/seed_runner.py` — Skrip & runner seed otomatis
  - `database/generate_dataset.py` & `database/csv/` — Generator dataset & export CSV
  - `backend/` — Server REST API FastAPI + 8 Kueri Vital (`Q1–Q8`) + Live Read-Only Cypher Sandbox + GDS/Pure-Cypher Graph Reasoner
  - `frontend/` — Dashboard forensik React + Vite + Tailwind CSS + Force-Directed Graph
  - `docker-compose.yml` — Setup opsional Neo4j 5.26 Community + APOC + GDS

## Ringkasan Tata Cara Running Aplikasi
1. Masuk ke folder `audit-lpse/`, siapkan `.venv` Python (`pip install -r backend/requirements.txt`), salin `backend/.env.example` menjadi `backend/.env`, dan jalankan `npm install` di `frontend/`.
2. Jalankan Neo4j melalui salah satu opsi:
   - **Docker (Direkomendasikan):** `docker compose up -d neo4j --wait` lalu `python database/seed_runner.py`
   - **Neo4j Desktop 2.x:** Import `database/dump/audit-lpse.dump` (password `auditlpse123`) atau jalankan `database/seed_neo4j_desktop.cypher`
   - **Neo4j AuraDB Free:** Isi kredensial di `backend/.env` lalu jalankan `python database/seed_runner.py`
3. Jalankan backend (`cd audit-lpse/backend && uvicorn main:app --reload --port 8000`) dan frontend (`cd audit-lpse/frontend && npm run dev`), lalu buka `http://localhost:5173`.

Panduan lengkap (termasuk opsi Docker full-stack, daftar 8 kueri vital, dan endpoint API) tersedia di [**`audit-lpse/README.md`**](audit-lpse/README.md).

## Tangkapan Layar Hasil Web Aplikasi
1. **Dashboard KPI & Graf Penuh (`175N / 389R`):**  
   ![Dashboard Overview](audit-lpse/docs/screenshots/01_dashboard_overview.png)
2. **Anggota 1 — Q1 *Cover Bidding* (`43N / 101R`, `78` Temuan):**  
   ![Q1 Cover Bidding](audit-lpse/docs/screenshots/02_q1_cover_bidding.png)
3. **Anggota 2 — Q3 *Bid Rotation* (`20N / 60R`, `2` Klaster):**  
   ![Q3 Bid Rotation](audit-lpse/docs/screenshots/03_q3_bid_rotation.png)
4. **Anggota 3 — Q5 Konflik PPK & *Tender Inspector* (`RUP-2025-001`, `16N / 31R`):**  
   ![Q5 Tender Inspector](audit-lpse/docs/screenshots/04_q5_coi_tender_inspector.png)
5. **Anggota 4 — Q7 *Graph Reasoner* WCC & *Betweenness Centrality* (`54N / 87R`):**  
   ![Q7 Graph Reasoner](audit-lpse/docs/screenshots/05_q7_graph_reasoner.png)

## Deklarasi Penggunaan AI
Dalam pengerjaan proyek ini, tim menggunakan asisten AI secara bertanggung jawab untuk:
1. **Diskusi ide & perancangan sistem:** eksplorasi skema ontologi 3-tingkat (14 label, 9 relasi, 34 properti) dan pemetaan pola kolusi tender LPSE (`Q1–Q8`).
2. **Pencarian & verifikasi referensi:** penelusuran serta verifikasi jurnal ilmiah acuan (*Lyra dkk. 2021*, *Chassang dkk. 2022*, *Kawai dkk. 2023*, *Villamil dkk. 2024 & 2025*, *Galletta, Genicolo-Martins & Giommoni 2026*) dan dokumentasi OCDS/Neo4j.
3. **Pembuatan & pemahaman file teknis yang belum dipahami:** membantu menyusun serta menjelaskan komponen implementasi yang sebelumnya belum dikuasai (REST API FastAPI, guardrail Cypher read-only, fallback Pure-Cypher + Brandes/Union-Find Reasoner, React Force-Graph UI, Docker setup, dan skrip generator/seed). Seluruh hasil telah ditinjau dan diuji oleh tim.

## Daftar Pustaka
1. **Lyra, M., Curado, A., Damásio, B., Bação, F., & Pinheiro, F. L. (2021).** *Characterization of the firm–firm public procurement co-bidding network from the State of Ceará (Brazil) municipalities.* **Applied Network Science**, 6(1).
2. **Chassang, S., Kawai, K., Nakabayashi, J., & Ortner, J. (2022).** *Robust Screens for Noncompetitive Bidding in Procurement Auctions.* **Econometrica**, 90(1), 315–346.
3. **Kawai, K., Nakabayashi, J., Ortner, J., & Chassang, S. (2023).** *Using Bid Rotation and Incumbency to Detect Collusion: A Regression Discontinuity Approach.* **The Review of Economic Studies**, 90(6).
4. **Villamil, I., Kertész, J., & Fazekas, M. (2024).** *Collusion risk in corporate networks.* **Scientific Reports**, 14.
5. **Villamil, I., & Kertész, J. (2025).** *Recurrent losers: A network approach to cover-bidding patterns in public procurement.* **arXiv / Network Science**.
6. **Galletta, S., Genicolo-Martins, D., & Giommoni, T. (2026).** *Beneath the Surface: Investigating Anti-Competitive Signals in Brazilian Public Procurement.* **SIOE Annual Conference 2026**.
7. **Baránek, B., Musolff, L., & Titl, V. (2021–2025).** *Detection of Collusive Networks in E-procurement.* Working Paper.
8. **Neo4j, Inc.** *Neo4j Cypher Manual & Neo4j Graph Data Science (GDS) Documentation.* https://neo4j.com/docs/
9. **Open Data Lab Jakarta & Open Contracting Partnership.** *OCDS Indonesia Public Procurement Dataset (`OpenDataLabJakarta/ocds-indonesia`).* https://github.com/OpenDataLabJakarta/ocds-indonesia | https://standard.open-contracting.org/
10. **FastAPI & React Force Graph Documentation.** https://fastapi.tiangolo.com/ | https://github.com/vasturiano/react-force-graph
