# AuditLPSE: Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik

Aplikasi web forensik pengadaan publik berbasis **Neo4j Graph Database**, **FastAPI (Python)**, dan **React (Vite + Tailwind CSS + Lucide Icons + `react-force-graph-2d`)** untuk mendeteksi jaringan afiliasi tersembunyi, *cover bidding*, *bid rotation*, konflik kepentingan Pejabat Pengadaan (PPK), serta *pass-through subcontracting*.

---

## 1. Pemenuhan Spesifikasi Akademik (RSBP 2026)

| Kriteria Ketentuan | Target / Minimal | Implementasi pada AuditLPSE |
|---|---|---|
| **Kelas / Label Node & Hierarki** | &ge; 8 label, &ge; 2 tingkat | **14 Label** dalam **Hierarki 3-Tingkat** (Multi-Label Neo4j) |
| **Tipe Relasi** | &ge; 8 jenis | **9 Tipe Relasi** |
| **Atribut / Properti** | &ge; 10 properti | **34 Properti Unik** pada node dan relasi |
| **Jumlah Instance / Node** | &ge; 80 node | **175 Nodes** |
| **Jumlah Hubungan** | &ge; 100 relasi | **389 Relationships** |
| **Kueri Vital** | 8 kueri (2 per anggota) | **8 Kueri Vital** (Anggota 1–4) + **Live Read-Only Cypher Sandbox** |
| **Penalaran / Algoritma Graf** | &ge; 1 algoritma/reasoner | **4 Algoritma:** WCC, Betweenness Centrality, Cycle/Rotation Detection, dan Shortest Path (`shortestPath` 1–3 hop) |

### Hierarki Label 3-Tingkat
1. **Tier 1 `:Aktor` &rarr; Tier 2 `:Individu` &rarr; Tier 3 Peran:**
   - `:Aktor:Individu:Direktur`
   - `:Aktor:Individu:Komisaris`
   - `:Aktor:Individu:PejabatPengadaan` (PPK)
2. **Tier 1 `:Organisasi` &rarr; Tier 2 `:Penyedia` &rarr; Tier 3 Spesialisasi:**
   - `:Organisasi:Penyedia:KontraktorKonstruksi`
   - `:Organisasi:Penyedia:PenyediaIT`
   - `:Organisasi:InstansiPemerintah`
3. **Tier 1 `:Pengadaan` &rarr; Tier 2 `:PaketTender`**
4. **Tier 1 `:EntitasPendukung` &rarr; Tier 2 `:AlamatKantor`**

### 9 Tipe Relasi
1. `(:Individu)-[:MENJABAT_DI {jabatan, tanggal_mulai}]->(:Penyedia)`
2. `(:Individu)-[:MEMILIKI_SAHAM {persentase_saham}]->(:Penyedia)`
3. `(:Individu)-[:TERAFILIASI_KELUARGA {hubungan}]->(:Individu)`
4. `(:Penyedia)-[:MENGAJUKAN_PENAWARAN {nilai_penawaran, selisih_hps_persen, waktu_submit}]->(:PaketTender)`
5. `(:Penyedia)-[:MEMENANGKAN {nilai_kontrak, tanggal_penetapan}]->(:PaketTender)`
6. `(:Penyedia)-[:BERKANTOR_DI {status_sewa}]->(:AlamatKantor)`
7. `(:Penyedia)-[:SUBKONTRAK_KE {nilai_subkon, persentase_kontrak}]->(:Penyedia)`
8. `(:InstansiPemerintah)-[:MENGADAKAN {tahun_anggaran}]->(:PaketTender)`
9. `(:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(:PaketTender)`

### 34 Properti Unik
- **`:PaketTender`**: `kode_rup`, `nama_paket`, `nilai_pagu`, `nilai_hps`, `tahun_anggaran`, `metode_lelang`, `kategori`
- **`:Penyedia`**: `id_penyedia`, `nama_perusahaan`, `npwp_hash`, `tahun_berdiri`, `kualifikasi_usaha`
- **`:Individu`**: `id_individu`, `nama`, `nik_hash`
- **`:InstansiPemerintah`**: `kode_satker`, `nama_instansi`, `wilayah`
- **`:AlamatKantor`**: `id_alamat`, `alamat_lengkap`, `kota`, `tipe_gedung`
- **Relasi**: `jabatan`, `tanggal_mulai`, `persentase_saham`, `hubungan`, `nilai_penawaran`, `selisih_hps_persen`, `waktu_submit`, `nilai_kontrak`, `tanggal_penetapan`, `status_sewa`, `nilai_subkon`, `persentase_kontrak`, `tahun_anggaran`

---

## 2. Struktur Folder Proyek

```text
audit-lpse/
├── database/
│   ├── csv/                         # Ekspor CSV (nodes_*.csv & relationships.csv)
│   ├── dump/
│   │   └── audit-lpse.dump          # Dump database Neo4j siap-import untuk Neo4j Desktop
│   ├── generate_dataset.py          # Generator data OCDS + template LPSE & pola kolusi tertanam
│   ├── seed_neo4j.cypher            # Skrip Cypher lengkap (constraints, 175 node, 389 relasi)
│   ├── seed_neo4j_desktop.cypher    # Skrip Cypher 1-query tunggal untuk Neo4j Desktop Browser
│   └── seed_runner.py               # Skrip Python untuk seed otomatis ke Neo4j
├── backend/
│   ├── Dockerfile
│   ├── main.py                      # Server FastAPI + CORS + endpoint KPI, graf, Q1-Q8, Live Cypher
│   ├── neo4j_client.py              # Wrapper driver Neo4j + connection pool + guard read-only Cypher
│   ├── queries.py                   # 8 Kueri Vital + GDS WCC & Betweenness (fallback Pure-Cypher)
│   ├── .env.example                 # Template NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE
│   └── requirements.txt             # fastapi, uvicorn, neo4j, pydantic, python-dotenv, pandas, requests
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── index.html
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       ├── utils/formatters.js      # Format mata uang Rupiah (IDR)
│       └── components/
│           ├── DashboardSummary.jsx # Header, status Neo4j, quick tender jump, 4 KPI cards
│           ├── GraphExplorer.jsx    # Graf 2D interaktif, pencarian node, 1-hop spotlight, filter legenda
│           ├── AuditModules.jsx     # 4 Tab Anggota (Q1-Q8), Live Cypher Sandbox, filter & CSV export
│           └── TenderInspector.jsx  # Drawer properti node, penelusuran 1-hop, bid comparison & red-flags
├── docker-compose.yml               # Setup Neo4j 5.26 Community + APOC + GDS + backend + frontend
└── README.md
```

---

## 3. Tata Cara Menjalankan Aplikasi

### Prasyarat
- **Python 3.10+**
- **Node.js 18+** & **npm**
- Salah satu dari: **Docker Desktop**, **Neo4j Desktop 2.x**, atau **Neo4j AuraDB Free**

---

### Opsi A: Menjalankan dengan Docker Neo4j Lokal (Direkomendasikan)

1. Masuk ke folder `audit-lpse`:
   ```cmd
   cd /d C:\GitHub\Final-Project-RSBP\audit-lpse
   ```
2. Nyalakan Neo4j 5 Community + APOC + GDS (tunggu ~30–60 detik di run pertama hingga status `healthy`):
   ```cmd
   docker compose up -d neo4j --wait
   ```
   *(Atau jalankan seluruh stack sekaligus dengan `docker compose up -d --build`.)*
3. Siapkan `.env`, environment Python, dan seed database:
   ```cmd
   copy backend\.env.example backend\.env
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   .venv\Scripts\python.exe database\seed_runner.py
   ```
   *(Opsional)* Generate ulang dataset sebelum seed:
   ```cmd
   .venv\Scripts\python.exe database\generate_dataset.py
   ```
4. **Terminal 1 — Jalankan Backend FastAPI:**
   ```cmd
   cd /d C:\GitHub\Final-Project-RSBP\audit-lpse\backend
   ..\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
   ```
5. **Terminal 2 — Jalankan Frontend React Vite:**
   ```cmd
   cd /d C:\GitHub\Final-Project-RSBP\audit-lpse\frontend
   npm install
   npm run dev
   ```
6. Buka browser: **http://localhost:5173** (Swagger API: **http://localhost:8000/docs** | Neo4j Browser: **http://localhost:7474**, user `neo4j`, pass `auditlpse123`).

---

### Opsi B: Menjalankan dengan Neo4j Desktop 2.x (Untuk Anggota Kelompok)

1. *(Jika memakai Docker sebelumnya)* Hentikan Neo4j Docker agar port `7687` tidak bentrok:
   ```cmd
   cd /d C:\GitHub\Final-Project-RSBP\audit-lpse
   docker compose stop
   ```
2. Buka **Neo4j Desktop 2.x**, masuk ke project Anda, lalu pilih salah satu cara memuat database:
   - **Cara 1 — Import Dump:** Klik **`+ Create ▾`** &rarr; **Import / Create from dump**, pilih file `audit-lpse/database/dump/audit-lpse.dump`, set password `auditlpse123`, lalu klik **Start**.
   - **Cara 2 — Universal (Semua Versi Neo4j 5.x / 2025.x):** Klik **`+ Create ▾`** &rarr; **Local instance** (nama `audit-lpse`, password `auditlpse123`) &rarr; **Start**. Lalu buka menu **Studio &rarr; Query**, paste seluruh isi [database/seed_neo4j_desktop.cypher](database/seed_neo4j_desktop.cypher), dan klik **Run** (atau jalankan `.venv\Scripts\python.exe database\seed_runner.py`).
   - *(Opsional)* Install plugin **APOC** dan **Graph Data Science**; jika tidak dipasang, backend otomatis menggunakan **Pure-Cypher + Brandes/Union-Find Reasoner**.
3. Pastikan `backend/.env` berisi `NEO4J_URI=bolt://localhost:7687`, `NEO4J_USER=neo4j`, dan `NEO4J_PASSWORD=auditlpse123`.
4. Jalankan Terminal 1 (Backend) dan Terminal 2 (Frontend) seperti pada Opsi A, lalu buka **http://localhost:5173**.

---

### Opsi C: Menjalankan dengan Neo4j AuraDB Free (Cloud)

1. Buat instance **AuraDB Free** di [console.neo4j.io](https://console.neo4j.io) dan simpan kredensialnya.
2. Salin `backend/.env.example` menjadi `backend/.env` dan isi:
   ```env
   NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your-auradb-password
   NEO4J_DATABASE=neo4j
   ```
3. Jalankan seed otomatis:
   ```cmd
   .venv\Scripts\python.exe database\seed_runner.py
   ```
4. Jalankan Backend dan Frontend. Karena AuraDB Free tidak menyertakan plugin GDS, Query 7 dan ringkasan algoritma otomatis berjalan menggunakan **Pure-Cypher + Brandes/Union-Find Reasoner**.

---

## 4. Daftar 8 Kueri Vital & Pembagian Modul Tim

| Modul | Anggota | Kueri & Endpoint | Pertanyaan Bisnis / Fokus Deteksi |
|---|---|---|---|
| **Cover Bidding** | Anggota 1 | **Q1** (`/api/queries/1`) | Mendeteksi tender dengan &ge; 2 peserta yang berbagi `:Direktur`, `:Komisaris`, pemegang saham, atau `:AlamatKantor` bersama |
| **Cover Bidding** | Anggota 1 | **Q2** (`/api/queries/2`) | Mendeteksi pasangan terafiliasi dengan jarak `selisih_hps_persen` &lt; `threshold` (default `1.5%`) sebagai indikasi persaingan semu |
| **Bid Rotation** | Anggota 2 | **Q3** (`/api/queries/3`) | Mendeteksi klaster vendor terafiliasi yang berpartisipasi bersama di &ge; 3 tender pada instansi yang sama dan bergantian menang secara siklikal |
| **Bid Rotation** | Anggota 2 | **Q4** (`/api/queries/4`) | Mendeteksi peserta pendamping serial (*puppet bidder*) dengan &ge; 5 penawaran, 0 kemenangan, dan *co-occurrence* &gt; 80% dengan klaster pemenang |
| **Conflict & Subkon** | Anggota 3 | **Q5** (`/api/queries/5`) | Menemukan `shortestPath` (1–3 hop) hubungan kekeluargaan antara `:PejabatPengadaan` (PPK) dan pengurus/pemegang saham vendor pemenang |
| **Conflict & Subkon** | Anggota 3 | **Q6** (`/api/queries/6`) | Mendeteksi pemenang tender yang mensubkontrakkan &gt; 60% nilai kontrak kepada peserta yang kalah pada tender yang sama (*pass-through*) |
| **Risk & Clean Vendors** | Anggota 4 | **Q7** (`/api/queries/7`) | Menghitung **Fraud Risk Score (0–100)** menggabungkan ukuran klaster **WCC**, **Betweenness Centrality** pengurus, anomali ko-bidding/subkon/COI, dan perusahaan baru (&ge; 2024) pemenang kontrak besar |
| **Risk & Clean Vendors** | Anggota 4 | **Q8** (`/api/queries/8`) | Merekomendasikan vendor mapan (`tahun_berdiri < 2020`) dengan **0 jalur afiliasi** untuk benchmarking HPS yang sehat |

### Endpoint API Tambahan & Fitur Interaktif UI
- `GET /api/health` — Cek status koneksi & jumlah node/relasi Neo4j
- `GET /api/stats` — Ringkasan KPI dashboard & nilai HPS terindikasi
- `GET /api/tenders` — Daftar paket tender untuk inspeksi cepat
- `GET /api/graph/overview` — Graf penuh 175 node & 389 relasi
- `GET /api/graph/tender/{kode_rup}` — *Ego-network* tender, perbandingan penawaran, dan diagnostik *red-flag*
- `POST /api/queries/live-cypher` — Sandbox eksekusi Cypher read-only secara live untuk evaluasi demo
- `GET /api/graph/algorithms/summary` — Ringkasan hasil WCC & Betweenness Centrality
- **Fitur UI Interaktif:** Pencarian node & *camera pan/zoom*, *hover 1-hop spotlight*, inspeksi properti relasi (*edge hover/click*), filter chip legenda & *"Jalur Merah Saja"*, klik baris tabel untuk sorot graf, filter tabel real-time, ekspor CSV, dan penelusuran 1-hop di drawer inspektor.

---

## 5. Deklarasi Penggunaan AI

Dalam pengembangan proyek **AuditLPSE** ini, asisten AI (**Antigravity / Gemini**) digunakan sebagai alat bantu (*coding & engineering assistant*) untuk:
1. Membantu merancang arsitektur monorepo (FastAPI + Neo4j Python Driver + React Vite + `react-force-graph-2d`) serta skema graf multi-label 3-tingkat.
2. Membantu menyusun skrip generator data sintetis/kalibrasi LPSE (`database/generate_dataset.py`), skrip seeding, implementasi 8 kueri Cypher, dan algoritma graf (*Brandes Betweenness Centrality* & *Union-Find WCC* sebagai fallback GDS).
3. Membantu debugging koneksi Docker/Neo4j Desktop, penyempurnaan tata letak UI, dan penyusunan dokumentasi teknis (`README.md`).

Seluruh logika kueri bisnis, validasi skema graf, integritas data, serta pengujian aplikasi telah diperiksa, dijalankan, dan diverifikasi oleh tim kelompok.

---

## 6. Daftar Pustaka

1. **Lyra, M. S., Damásio, B., Pinheiro, F. L., & Bação, F. (2022).** *Fraud, corruption, and collusion in public procurement activities: a systematic literature review on data-driven methods.* **Applied Network Science**, 7(1).
2. **Chassang, S., Kawai, K., Nakabayashi, J., & Ortner, J. (2022).** *Robust Screens for Noncompetitive Bidding in Procurement Auctions.* **Econometrica**, 90(1), 315–346.
3. **Kawai, K., Nakabayashi, J., Ortner, J., & Chassang, S. (2023).** *Using Bid Rotation and Incumbency to Detect Collusion: A Regression Discontinuity Approach.* **The Review of Economic Studies**, 90(6).
4. **Villamil, F., & Kertész, J. (2025).** *Recurrent losers: A network approach to cover-bidding patterns in public procurement.* **arXiv / Network Science**.
5. **Baránek, B., Musolff, L., & Titl, V. (2021–2025).** *Detection of Collusive Networks in E-procurement.* Working Paper / Empirical Procurement Analytics.
6. **Neo4j, Inc.** *Neo4j Cypher Manual & Neo4j Graph Data Science (GDS) Library Documentation (v5 / v2.13).* https://neo4j.com/docs/
7. **Open Contracting Partnership & OpenDataLab Jakarta.** *Open Contracting Data Standard (OCDS) — Indonesia Procurement Data.* https://standard.open-contracting.org/
8. **FastAPI & React Force Graph Documentation.** https://fastapi.tiangolo.com/ | https://github.com/vasturiano/react-force-graph
