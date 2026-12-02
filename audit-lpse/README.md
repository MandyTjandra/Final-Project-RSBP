# AuditLPSE: Deteksi Afiliasi Vendor & Pola Kolusi Tender Pengadaan Publik

Aplikasi forensik pengadaan publik berbasis **Neo4j Graph Database**, **FastAPI (Python)**, dan **React (Vite + Tailwind CSS + `react-force-graph-2d`)** untuk mendeteksi jaringan afiliasi tersembunyi, *cover bidding*, *bid rotation*, konflik kepentingan PPK, serta *pass-through subcontracting*.

---

## Ringkasan Skema Graf (Spesifikasi Akademik)

- **14 Node Labels (Hierarki 3-Tingkat):**
  1. `:Aktor` &rarr; `:Individu` &rarr; `:Direktur`, `:Komisaris`, `:PejabatPengadaan`
  2. `:Organisasi` &rarr; `:Penyedia` &rarr; `:KontraktorKonstruksi`, `:PenyediaIT`
  3. `:Organisasi` &rarr; `:InstansiPemerintah`
  4. `:Pengadaan` &rarr; `:PaketTender`
  5. `:EntitasPendukung` &rarr; `:AlamatKantor`
- **9 Tipe Relasi:** `MENJABAT_DI`, `MEMILIKI_SAHAM`, `TERAFILIASI_KELUARGA`, `MENGAJUKAN_PENAWARAN`, `MEMENANGKAN`, `BERKANTOR_DI`, `SUBKONTRAK_KE`, `MENGADAKAN`, `BERTANGGUNG_JAWAB_ATAS`
- **34 Properti Unik** di seluruh node dan relasi
- **162 Node & 389 Relasi** (gabungan skenario tender kompetitif bersih + pola kolusi tertanam)
- **8 Kueri Vital (2 per anggota tim across 4 modul investigasi)** + **Live Read-Only Cypher Sandbox**
- **Penalaran & Algoritma Graf:**
  - *Weakly Connected Components (WCC)*
  - *Betweenness Centrality*
  - *Cycle / Rotation Detection*
  - *Shortest Path* (`shortestPath` 1–3 hop)
  - Otomatis menggunakan **Neo4j GDS** jika tersedia, dan fallback mulus ke **Pure-Cypher + Brandes/Union-Find Reasoner** untuk **Neo4j AuraDB Free**.

---

## Opsi 1: Menjalankan dengan Docker Neo4j Lokal (Direkomendasikan)

### 1. Jalankan Neo4j 5 Community + APOC + GDS (atau seluruh stack)
Dari folder `audit-lpse/`:

```bash
# Menyalakan Neo4j saja (untuk mode development lokal)
docker compose up -d neo4j

# Atau menyalakan Neo4j + Backend + Frontend sekaligus
docker compose up -d --build
```

Neo4j Browser tersedia di `http://localhost:7474` (login: `neo4j` / `auditlpse123`).

### 2. Generate Dataset & Seed ke Neo4j

```bash
cd audit-lpse

# Buat environment Python dan install dependencies backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r backend/requirements.txt

# (Opsional) Generate ulang seed_neo4j.cypher dan CSV
python database/generate_dataset.py

# Konfigurasi environment backend
cp backend/.env.example backend/.env

# Seed database Neo4j secara otomatis
python database/seed_runner.py
```

### 3. Jalankan Backend (FastAPI) & Frontend (React Vite)

Terminal 1 (Backend):
```bash
cd audit-lpse/backend
uvicorn main:app --reload --port 8000
```

Terminal 2 (Frontend):
```bash
cd audit-lpse/frontend
npm install
npm run dev
```

Buka aplikasi di: **http://localhost:5173**  
Dokumentasi Swagger API tersedia di: **http://localhost:8000/docs**

---

## Opsi 2: Menjalankan dengan Neo4j AuraDB Free (Cloud)

1. Buat instance **AuraDB Free** di [console.neo4j.io](https://console.neo4j.io) dan simpan kredensial (`NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`).
2. Salin `backend/.env.example` menjadi `backend/.env` dan isi kredensial AuraDB Anda:
   ```env
   NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your-auradb-password
   NEO4J_DATABASE=neo4j
   ```
3. Jalankan seed otomatis dari folder `audit-lpse/`:
   ```bash
   pip install -r backend/requirements.txt
   python database/seed_runner.py
   ```
4. Jalankan backend dan frontend seperti langkah pada Opsi 1. Karena AuraDB Free tidak menyertakan plugin GDS, Query 7 dan ringkasan algoritma otomatis beralih ke **Pure-Cypher + Brandes/Union-Find Reasoner**.

---

## Opsi 3: Menjalankan dengan Neo4j Desktop 2.x (Untuk Semua Anggota Kelompok)

Opsi ini cocok agar seluruh anggota kelompok dapat langsung membuka database yang sama di laptop masing-masing menggunakan **Neo4j Desktop 2.x** (tampilan baru dengan menu **Instances** & **Studio -> Query**):

### A. Memuat Database dari File Dump (`database/dump/audit-lpse.dump`)
1. Clone / pull repository ini di perangkat masing-masing.
2. Buka **Neo4j Desktop 2.x**, masuk ke project Anda (misal `FINAL PROJECT RSBP`).
3. Klik tombol **`+ Create ▾`** &rarr; pilih **Import from dump** / **Create from dump** (atau klik `⋯` pada instance &rarr; **Load dump**), lalu arahkan ke file:
   ```text
   audit-lpse/database/dump/audit-lpse.dump
   ```
   *(Jika versi Neo4j Desktop Anda berbeda dengan versi dump, gunakan Cara B di bawah yang kompatibel untuk semua versi Neo4j 5.x / 2025.x).*
4. Set password instance (disarankan `auditlpse123` agar cocok dengan template `.env.example`), lalu klik **Start** hingga statusnya hijau (**Running**).

### B. Alternatif Memuat Database via Skrip Cypher / Python (Universal)
1. Klik **`+ Create ▾`** &rarr; **Local instance**, beri nama `audit-lpse`, password `auditlpse123`, lalu klik **Start**.
2. *(Opsional)* Install plugin **APOC** dan **Graph Data Science** jika tersedia; jika tidak dipasang pun backend otomatis memakai **Pure-Cypher + Brandes/Union-Find Reasoner**.
3. Pilih salah satu metode pengisian data:
   - **Lewat UI Neo4j Desktop:** Klik menu **Studio &rarr; Query** di sidebar kiri, salin seluruh isi [database/seed_neo4j_desktop.cypher](database/seed_neo4j_desktop.cypher) (1 query `CREATE` tunggal), paste ke editor, lalu klik **Run**.
   - **Lewat Python:** Jalankan `python database/seed_runner.py` setelah `backend/.env` diatur.

### C. Menjalankan Web Aplikasi Setelah Database Neo4j Desktop Aktif
1. Salin `backend/.env.example` menjadi `backend/.env` (pastikan `NEO4J_URI=bolt://localhost:7687`, `NEO4J_USER=neo4j`, dan `NEO4J_PASSWORD=auditlpse123`).
2. **Terminal 1 (Backend FastAPI):**
   ```bash
   cd audit-lpse/backend
   # Aktifkan venv atau install requirements: pip install -r requirements.txt
   uvicorn main:app --reload --port 8000
   ```
3. **Terminal 2 (Frontend React Vite):**
   ```bash
   cd audit-lpse/frontend
   npm install
   npm run dev
   ```
4. Buka browser di **http://localhost:5173** — pastikan badge di kanan atas bertuliskan **Neo4j Terhubung (175N / 389R)**.

---

## Daftar 8 Kueri Vital & Pembagian Modul Tim

| Modul | Anggota | Kueri | Fokus Deteksi |
|---|---|---|---|
| **Cover Bidding** | Anggota 1 | Q1 (`/api/queries/1`) | Tender dengan >= 2 peserta berbagi pengurus, saham, atau alamat kantor |
| **Cover Bidding** | Anggota 1 | Q2 (`/api/queries/2`) | Klaster penawaran semu (`abs(selisih_hps_1 - selisih_hps_2) < threshold%`) |
| **Bid Rotation** | Anggota 2 | Q3 (`/api/queries/3`) | Siklus rotasi pemenang di instansi yang sama (>= 3 tender bersama) |
| **Bid Rotation** | Anggota 2 | Q4 (`/api/queries/4`) | Peserta pendamping serial (>= 5 bid, 0 menang, > 80% co-occurrence) |
| **Conflict & Subkon** | Anggota 3 | Q5 (`/api/queries/5`) | *Shortest Path* hubungan keluarga (1–3 hop) PPK ke pengurus pemenang |
| **Conflict & Subkon** | Anggota 3 | Q6 (`/api/queries/6`) | *Pass-through subcontracting* (> 60% kontrak ke peserta kalah yang sama) |
| **Risk & Clean Vendors** | Anggota 4 | Q7 (`/api/queries/7`) | Skor Risiko 0–100 (WCC + Betweenness Centrality + Anomali Perusahaan Baru) |
| **Risk & Clean Vendors** | Anggota 4 | Q8 (`/api/queries/8`) | Rekomendasi vendor independen (0 jalur afiliasi) untuk benchmarking HPS |
