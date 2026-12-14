# AuditLPSE: Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik

Aplikasi web forensik pengadaan publik berbasis **Neo4j Graph Database**, **FastAPI (Python)**, dan **React (Vite + Tailwind CSS + Lucide Icons + `react-force-graph-2d`)** untuk mendeteksi jaringan afiliasi tersembunyi, *cover bidding*, *bid rotation*, konflik kepentingan Pejabat Pengadaan (PPK), serta *pass-through subcontracting*.

---

## Identitas Kelompok 3 — RSBP (B)

| Anggota | NRP | Peran & Fokus Modul |
|---|---|---|
| **Mandy Alphafyn Imanuel Tjandra** | `5025241173` | Setup Neo4j & skrip seed, Modul **Cover Bidding** (`Q1–Q2`), `DashboardSummary`, kajian paper Lyra (2021) & Chassang (2022) |
| **Muh. Aqil Alqadri Syahid** | `5025241161` | Pola **Bid Rotation** pada dataset, Modul `Q3–Q4`, `GraphExplorer` 2D, kajian paper Villamil dkk. (2024) |
| **Muhammad Nawfal Alfanni D** | `5025241185` | Relasi keluarga, subkontrak & alamat, Modul **Conflict & Subkon** (`Q5–Q6`), `TenderInspector`, kajian paper *Recurrent Losers* (2025) |
| **Afsal Murtaza** | `5025241190` | Hierarki label 3-tingkat, Modul **Risk & Clean Vendors** (`Q7–Q8`), Reasoner GDS/Pure-Cypher, *Live Cypher Sandbox*, kajian paper Genicolo-Martins dkk. (2026) |

---

## 1. Spesifikasi Graf & Fitur Utama

| Aspek | Detail Implementasi |
|---|---|
| **Hierarki Label Node** | **14 Label** dalam **Hierarki 3-Tingkat** (Multi-Label Neo4j) |
| **Tipe Relasi** | **9 Tipe Relasi** |
| **Atribut / Properti** | **34 Properti Unik** pada node dan relasi |
| **Volume Data** | **175 Nodes** &amp; **389 Relationships** |
| **Kueri Vital** | **8 Kueri Vital** (2 per anggota tim across 4 modul) + **Live Read-Only Cypher Sandbox** |
| **Penalaran / Algoritma Graf** | **4 Algoritma:** WCC, Betweenness Centrality, Cycle/Rotation Detection, dan Shortest Path (`shortestPath` 1–3 hop) |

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
│   │   └── audit-lpse.dump          # File dump Neo4j siap-import untuk Neo4j Desktop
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

Seluruh perintah di bawah dijalankan dari dalam folder `audit-lpse/` hasil clone repositori.

### Prasyarat
- **Python 3.10+**
- **Node.js 18+** &amp; **npm**
- Salah satu layanan Neo4j: **Docker Desktop**, **Neo4j Desktop 2.x**, atau **Neo4j AuraDB Free**

### Persiapan Awal Environment (Cukup Sekali)

1. Masuk ke folder `audit-lpse`, buat *virtual environment* Python, dan install dependensi backend:
   ```bash
   cd audit-lpse
   python -m venv .venv
   ```
   Aktifkan `.venv`:
   - **Windows (Command Prompt):** `.venv\Scripts\activate.bat`
   - **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
   - **macOS / Linux:** `source .venv/bin/activate`

   Lalu install paket Python dan siapkan file `.env` (salin `backend/.env.example` menjadi `backend/.env`):
   ```bash
   pip install -r backend/requirements.txt
   ```
   *(Di Windows CMD: `copy backend\.env.example backend\.env` | Di macOS/Linux/Git Bash: `cp backend/.env.example backend/.env`.)*

2. Install dependensi frontend:
   ```bash
   cd frontend
   npm install
   cd ..
   ```

---

### Pilih Salah Satu Cara Menjalankan Database Neo4j

#### Opsi A: Docker Neo4j Lokal (Direkomendasikan)
1. Nyalakan Neo4j 5 Community + APOC + GDS (tunggu ~30–60 detik di run pertama hingga status `healthy`):
   ```bash
   docker compose up -d neo4j --wait
   ```
   *(Atau jalankan seluruh stack Docker sekaligus: `docker compose up -d --build`.)*
2. Seed database dari folder `audit-lpse` (dengan `.venv` aktif):
   ```bash
   python database/seed_runner.py
   ```
   *(Opsional: jalankan `python database/generate_dataset.py` terlebih dahulu jika ingin meng-generate ulang skrip/CSV).*

#### Opsi B: Neo4j Desktop 2.x
*(Pastikan Docker Neo4j tidak aktif pada port `7687` agar tidak bentrok.)*
1. Buka **Neo4j Desktop 2.x**, masuk ke project Anda, lalu pilih salah satu cara memuat database:
   - **Cara 1 — Import Dump:** Klik **`+ Create ▾`** &rarr; **Import / Create from dump**, pilih `database/dump/audit-lpse.dump`, atur password `auditlpse123`, lalu klik **Start**.
   - **Cara 2 — Universal (Semua Versi Neo4j 5.x / 2025.x):** Klik **`+ Create ▾`** &rarr; **Local instance** (nama `audit-lpse`, password `auditlpse123`) &rarr; **Start**. Buka menu **Studio &rarr; Query**, salin seluruh isi `database/seed_neo4j_desktop.cypher`, paste ke editor, lalu klik **Run** (atau jalankan `python database/seed_runner.py` dari terminal).
   - *(Opsional)* Install plugin **APOC** dan **Graph Data Science**; jika tidak dipasang, backend otomatis menggunakan **Pure-Cypher + Brandes/Union-Find Reasoner**.
2. Pastikan nilai `NEO4J_URI`, `NEO4J_USER`, dan `NEO4J_PASSWORD` di `backend/.env` sesuai dengan instance Neo4j Desktop Anda.

#### Opsi C: Neo4j AuraDB Free (Cloud)
1. Buat instance **AuraDB Free** di [console.neo4j.io](https://console.neo4j.io) dan simpan kredensialnya.
2. Ubah isi `backend/.env` sesuai kredensial AuraDB:
   ```env
   NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your-auradb-password
   NEO4J_DATABASE=neo4j
   ```
3. Jalankan seed otomatis dari folder `audit-lpse`:
   ```bash
   python database/seed_runner.py
   ```
   *(Karena AuraDB Free tidak menyertakan plugin GDS, Query 7 dan ringkasan algoritma otomatis berjalan memakai **Pure-Cypher + Brandes/Union-Find Reasoner**.)*

---

### Menjalankan Backend & Frontend

Setelah database Neo4j berstatus aktif dan ter-seed, buka **2 terminal** di folder proyek:

- **Terminal 1 — Backend (FastAPI):**
  *(Pastikan `.venv` sudah aktif)*
  ```bash
  cd audit-lpse/backend
  uvicorn main:app --reload --port 8000
  ```
- **Terminal 2 — Frontend (React + Vite):**
  ```bash
  cd audit-lpse/frontend
  npm run dev
  ```

Buka browser dan kunjungi:
- **Aplikasi Web:** http://localhost:5173 (pastikan badge kanan atas berstatus **Neo4j Terhubung (175N / 389R)**)
- **Swagger API Docs:** http://localhost:8000/docs
- **Neo4j Browser (untuk Docker):** http://localhost:7474

---

## 4. Daftar 8 Kueri Vital &amp; Fokus Relasi Graf (4 Anggota Tim)

| Modul | Anggota | Kueri &amp; Endpoint | Pertanyaan Bisnis &amp; Fokus Relasi | Penalaran &amp; Pola Jalur Graf |
|---|---|---|---|---|
| **Cover Bidding** | Anggota 1 | **Q1** (`/api/queries/1`) | Bagaimana pola relasi tersembunyi (`:MENJABAT_DI`, `:MEMILIKI_SAHAM`, `:BERKANTOR_DI`) yang menghubungkan &ge; 2 penyedia pada paket tender yang sama? | *2-Hop Shared Entity Traversal* (`v1-[:MENGAJUKAN_PENAWARAN]->t<-v2` &amp; `v1-[r1]-(shared)-[r2]-v2`) |
| **Cover Bidding** | Anggota 1 | **Q2** (`/api/queries/2`) | Pasangan penyedia terafiliasi mana yang mengajukan relasi `:MENGAJUKAN_PENAWARAN` dengan jarak selisih HPS sangat rapat (&lt; `1.5%`) sebagai simulasi persaingan semu? | *Affiliated Bidding Triangle* (segitiga relasi penawaran + relasi afiliasi) |
| **Bid Rotation** | Anggota 2 | **Q3** (`/api/queries/3`) | Bagaimana rantai relasi `[:MENGADAKAN]`, `[:MENGAJUKAN_PENAWARAN]`, dan `[:MEMENANGKAN]` membentuk siklus giliran pemenang lintas-tahun di bawah satu `:Individu` pengendali? | *Multi-Hop Cyclic Rotation Path* (urutan kronologis relasi `:MEMENANGKAN`) |
| **Bid Rotation** | Anggota 2 | **Q4** (`/api/queries/4`) | Penyedia mana yang hanya memiliki relasi `:MENGAJUKAN_PENAWARAN` tanpa `:MEMENANGKAN` (&ge; 5 tender) dan jalurnya &gt; 80% selalu beririsan serta terafiliasi dengan klaster pemenang? | *Co-Bidding Companion Graph Pattern* (irisan jalur tender + relasi saham/pengurus) |
| **Conflict &amp; Subkon** | Anggota 3 | **Q5** (`/api/queries/5`) | Bagaimana jalur terpendek relasi `:TERAFILIASI_KELUARGA` (1–3 hop) yang menghubungkan `:PejabatPengadaan` (PPK) dengan pengurus/pemegang saham pemenang? | *Shortest Path* (`shortestPath((ppk)-[:TERAFILIASI_KELUARGA*1..3]-(aktor))`) |
| **Conflict &amp; Subkon** | Anggota 3 | **Q6** (`/api/queries/6`) | Pada paket tender mana pemenang (`:MEMENANGKAN`) mengalirkan &gt; 60% kontrak via relasi `:SUBKONTRAK_KE` ke peserta kalah (`:MENGAJUKAN_PENAWARAN`), beserta relasi keluarga pengurusnya? | *Pass-Through Triangle &amp; Family Link* (segitiga menang-kalah-subkon + `:TERAFILIASI_KELUARGA`) |
| **Risk &amp; Clean Vendors** | Anggota 4 | **Q7** (`/api/queries/7`) | Entitas penyedia dan aktor penghubung mana yang paling sentral dan berisiko tinggi berdasarkan ukuran klaster WCC, Betweenness Centrality, serta rantai relasi kolusifnya? | *WCC + Betweenness Centrality* (proyeksi relasi afiliasi via Neo4j GDS / Brandes fallback) |
| **Risk &amp; Clean Vendors** | Anggota 4 | **Q8** (`/api/queries/8`) | Penyedia mapan mana yang terbukti terisolasi dari seluruh jalur afiliasi mencurigakan (`0` jalur pengurus/saham, alamat bersama, keluarga, maupun subkon) dan memiliki jejak penawaran sehat? | *0-Path Isolation &amp; Verified Track-Record* (`NOT EXISTS` multi-hop + verifikasi pengurus &amp; penawaran) |

### Endpoint API Tambahan &amp; Fitur Interaktif UI
- `GET /api/health` — Cek status koneksi &amp; jumlah node/relasi Neo4j
- `GET /api/stats` — Ringkasan KPI dashboard &amp; nilai HPS terindikasi
- `GET /api/tenders` — Daftar paket tender untuk inspeksi cepat
- `GET /api/graph/overview` — Graf penuh 175 node &amp; 389 relasi
- `GET /api/graph/tender/{kode_rup}` — *Ego-network* tender, perbandingan penawaran, dan diagnostik *red-flag*
- `POST /api/queries/live-cypher` — Sandbox eksekusi Cypher read-only secara live untuk evaluasi demo
- `GET /api/graph/algorithms/summary` — Ringkasan hasil WCC &amp; Betweenness Centrality
- **Fitur UI Interaktif:** Pencarian node &amp; *camera pan/zoom*, *hover 1-hop spotlight*, inspeksi properti relasi (*edge hover/click*), filter chip legenda &amp; *"Jalur Merah Saja"*, klik baris tabel untuk sorot graf, filter tabel real-time, ekspor CSV, dan penelusuran 1-hop di drawer inspektor.

---

## 5. Tangkapan Layar Hasil Web Aplikasi (Live Neo4j GDS + Web UI)

Berikut hasil eksekusi langsung aplikasi web **AuditLPSE** yang terhubung ke database Neo4j (`175` nodes, `389` relationships) dengan engine **Neo4j GDS (`wcc + betweenness`)**:

### A. Dashboard KPI &amp; Graf Ekosistem Penuh (`175N / 389R`)
Menampilkan `32` paket diaudit (Pagu `Rp 369,10 M`), `18` paket bermasalah (HPS `Rp 232,85 M`), `5` klaster kolusi (WCC), serta `19/40` vendor berisiko tinggi (`Skor >= 45`).

![Dashboard KPI & Full Graph](docs/screenshots/01_dashboard_overview.png)

### B. Anggota 1 (Mandy) — Modul *Cover Bidding* (`Q1`: `43N / 101R`, `78` Temuan)
Menelusuri rantai 2-hop penyedia peserta tender yang berbagi direktur/komisaris, pemegang saham, atau alamat *virtual office* (tampak 5 klaster afiliasi terisolasi).

![Anggota 1 Q1 Cover Bidding](docs/screenshots/02_q1_cover_bidding.png)

### C. Anggota 2 (Aqil) — Modul *Bid Rotation* (`Q3`: `20N / 60R`, `2` Klaster)
Melacak siklus giliran pemenang lintas-tahun (`2024–2026`) di bawah satu aktor pengendali pada instansi yang sama (**Hadi Sucipto** di Dinas PU Surabaya &amp; **Yusuf Mansyuruddin** di Diskominfo DKI Jakarta).

![Anggota 2 Q3 Bid Rotation](docs/screenshots/03_q3_bid_rotation.png)

### D. Anggota 3 (Nawfal) — Modul *Conflict &amp; Subkon* (`Q5` &amp; *Tender Inspector* `RUP-2025-001`)
Menampilkan *ego-network* `16N / 31R` serta `4` diagnostik *red-flag* otomatis (3 pasangan *cover bidding* + 1 konflik kepentingan PPK `Ir. Hendra Wijaya, M.T.` dalam 2 hop ke `Dewi Kartika Sari`).

![Anggota 3 Q5 & Tender Inspector](docs/screenshots/04_q5_coi_tender_inspector.png)

### E. Anggota 4 (Afsal) — Modul *Graph Reasoner* (`Q7`: WCC &amp; *Betweenness Centrality*)
Pemeringkatan risiko komposit (`54N / 87R`) dengan skor tertinggi **95 (`KRITIS`)** pada `PT Surya Beton Perkasa` dan aktor jembatan sentral **Hadi Sucipto (`Bet: 135.0`)**.

![Anggota 4 Q7 Graph Reasoner](docs/screenshots/05_q7_graph_reasoner.png)

---

## 6. Sumber Data &amp; Credit

Dataset dalam proyek ini mengacu pada standar data pengadaan terbuka Indonesia dengan kredit kepada repositori dan sumber berikut:

- **OpenDataLabJakarta / `ocds-indonesia`** — https://github.com/OpenDataLabJakarta/ocds-indonesia  
  Repositori sumber terbuka yang dikelola oleh **Open Data Lab Jakarta** berisi data pengadaan publik Indonesia (LPSE) yang telah dipetakan ke format **Open Contracting Data Standard (OCDS)** (lisensi **ODC-ODbL**). Skrip `database/generate_dataset.py` mengacu pada struktur OCDS dari repositori ini sebagai dasar referensi pengadaan Indonesia, kemudian menggabungkannya dengan templat paket tender LPSE terkalibrasi serta pola anomali kolusi sintetis untuk keperluan pengujian dan demonstrasi forensik.
- **Open Contracting Partnership (OCDS Standard)** — https://standard.open-contracting.org/  
  Spesifikasi skema standar kontrak terbuka untuk pemetaan entitas pengadaan publik (`InstansiPemerintah`, `PaketTender`, `Penyedia`, nilai penawaran, dan kontrak).

---

## 7. Deklarasi Penggunaan AI

Dalam pengembangan proyek **AuditLPSE** (Final Project Rekayasa Sistem Berbasis Pengetahuan), tim memanfaatkan asisten AI generatif secara bertanggung jawab dengan ruang lingkup sebagai berikut:

1. **Diskusi Ide & Perancangan Sistem:**
   - Eksplorasi skenario kecurangan pengadaan publik (*cover bidding*, *bid rotation*, *companion bidding*, konflik kepentingan PPK, dan *pass-through subcontracting*).
   - Perancangan model pengetahuan berbasis graf (*knowledge graph*) 3-tingkat beserta penentuan 14 label, 9 tipe relasi, 34 properti, dan perumusan 8 kueri investigatif (`Q1–Q8`).
2. **Pencarian & Verifikasi Referensi:**
   - Penelusuran dan sintesis literatur ilmiah yang relevan dengan analisis jaringan pengadaan publik (*Lyra dkk. 2021*, *Chassang dkk. 2022*, *Kawai dkk. 2023*, *Villamil dkk. 2024 & 2025*, *Galletta, Genicolo-Martins & Giommoni 2026*) serta dokumentasi teknis **OCDS Indonesia**, **Neo4j Cypher**, dan **Neo4j Graph Data Science (GDS)**.
3. **Pembuatan & Pemahaman File Teknis yang Belum Dipahami:**
   - Membantu penyusunan kerangka awal dan penjelasan baris kode pada komponen teknis yang belum sepenuhnya dikuasai oleh tim, meliputi:
     - Backend REST API (`backend/main.py`) dan guardrail kueri read-only (`backend/neo4j_client.py`).
     - Implementasi algoritma penalaran graf (*Graph Reasoner*) dengan dukungan Neo4j GDS dan fallback **Pure-Cypher + Brandes/Union-Find** (`backend/queries.py`).
     - Antarmuka web interaktif berbasis **React**, **Tailwind CSS**, dan **`react-force-graph-2d`** (`frontend/src/components/*`).
     - Otomasi generator dataset terkalibrasi (`database/generate_dataset.py`), seed runner (`database/seed_runner.py`), serta konfigurasi kontainer (`docker-compose.yml` & `Dockerfile`).
   - Seluruh kode, skrip Cypher, referensi pustaka, dan materi presentasi telah diperiksa, disesuaikan, serta diverifikasi kembali oleh seluruh anggota kelompok.

---

## 8. Daftar Pustaka

1. **Lyra, M., Curado, A., Damásio, B., Bação, F., &amp; Pinheiro, F. L. (2021).** *Characterization of the firm–firm public procurement co-bidding network from the State of Ceará (Brazil) municipalities.* **Applied Network Science**, 6(1). https://link.springer.com/article/10.1007/s41109-021-00418-y
2. **Chassang, S., Kawai, K., Nakabayashi, J., &amp; Ortner, J. (2022).** *Robust Screens for Noncompetitive Bidding in Procurement Auctions.* **Econometrica**, 90(1), 315–346. https://doi.org/10.3982/ECTA17155
3. **Kawai, K., Nakabayashi, J., Ortner, J., &amp; Chassang, S. (2023).** *Using Bid Rotation and Incumbency to Detect Collusion: A Regression Discontinuity Approach.* **The Review of Economic Studies**, 90(6).
4. **Villamil, I., Kertész, J., &amp; Fazekas, M. (2024).** *Collusion risk in corporate networks.* **Scientific Reports**, 14. https://www.nature.com/articles/s41598-024-53625-9
5. **Villamil, I., &amp; Kertész, J. (2025).** *Recurrent losers: A network approach to cover-bidding patterns in public procurement.* **arXiv / Network Science**.
6. **Galletta, S., Genicolo-Martins, D., &amp; Giommoni, T. (2026).** *Beneath the Surface: Investigating Anti-Competitive Signals in Brazilian Public Procurement.* **SIOE Annual Conference 2026**. https://www.sioe.org/conference/2026/program/paper/2070-beneath-the-surface-investigating-anti-competitive-signals-in
7. **Baránek, B., Musolff, L., &amp; Titl, V. (2021–2025).** *Detection of Collusive Networks in E-procurement.* Working Paper / Empirical Procurement Analytics.
8. **Neo4j, Inc.** *Neo4j Cypher Manual &amp; Neo4j Graph Data Science (GDS) Library Documentation (v5 / v2.13).* https://neo4j.com/docs/
9. **Open Data Lab Jakarta &amp; Open Contracting Partnership.** *OCDS Indonesia Public Procurement Dataset (`OpenDataLabJakarta/ocds-indonesia`).* https://github.com/OpenDataLabJakarta/ocds-indonesia | https://standard.open-contracting.org/
10. **FastAPI &amp; React Force Graph Documentation.** https://fastapi.tiangolo.com/ | https://github.com/vasturiano/react-force-graph
