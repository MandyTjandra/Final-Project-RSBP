# Panduan Database Graf Neo4j (`database/`)

Folder ini berisi seluruh file pembentuk database graf **AuditLPSE** (**175 nodes**, **389 relationships**, **14 labels hierarki 3-tingkat**, **9 tipe relasi**, **34 properti unik**) agar setiap anggota kelompok dapat langsung menjalankan graf yang sama di perangkat masing-masing.

---

## Isi Folder `database/`

| File / Folder | Kegunaan |
|---|---|
| `dump/audit-lpse.dump` | File dump Neo4j siap-import (paling cepat untuk **Neo4j Desktop**) |
| `seed_neo4j_desktop.cypher` | Skrip Cypher 1-query tunggal untuk langsung di-copy-paste ke **Neo4j Browser / Query** |
| `seed_neo4j.cypher` | Skrip Cypher lengkap beserta schema *constraints* |
| `seed_runner.py` | Skrip Python otomatis untuk mengisi database ke Neo4j lokal, Docker, maupun AuraDB Free |
| `generate_dataset.py` | Skrip generator dataset &amp; pola kolusi (menghasilkan ulang `.cypher` dan `csv/`) |
| `csv/` | Data node dan relasi dalam format CSV (`nodes_*.csv` &amp; `relationships.csv`) |

---

## Tutorial Memasukkan Dump ke Neo4j di Perangkat Masing-Masing

### Metode 1 — Menggunakan Neo4j Desktop 2.x (Via File `.dump`)

1. Buka **Neo4j Desktop 2.x** di laptop Anda, lalu masuk ke project yang diinginkan (atau buat project baru).
2. *(Pastikan tidak ada container Docker Neo4j yang sedang memakai port `7687`.)*
3. Di halaman **Instances**, klik tombol **`+ Create ▾`** &rarr; pilih **Import / Create from dump** (atau jika sudah ada instance kosong dalam kondisi *Stopped*, klik ikon **`⋯`** &rarr; **Load dump** / **Restore**).
4. Pilih file dump dari repositori ini:
   ```text
   audit-lpse/database/dump/audit-lpse.dump
   ```
5. Beri nama instance (misalnya `audit-lpse`), atur password (disarankan **`auditlpse123`** agar langsung cocok dengan `backend/.env.example`), lalu klik **Create / Import**.
6. Klik tombol **Start** pada instance tersebut hingga berstatus hijau (**Running**).
7. Verifikasi isi graf dengan membuka menu **Studio &rarr; Query** di sidebar kiri, lalu jalankan:
   ```cypher
   MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 100
   ```
   Pastikan pada panel **Database information** tertulis **Nodes (175)** dan **Relationships (389)**.

---

### Metode 2 — Menggunakan CLI `neo4j-admin` (Untuk Neo4j Server / Docker / Terminal)

Jika Anda ingin me-load `.dump` langsung melalui command line `neo4j-admin` (Neo4j 5.x):

1. Hentikan service database Neo4j terlebih dahulu.
2. Perintah `neo4j-admin database load neo4j` mensyaratkan nama file dump di dalam folder sumber bernama `neo4j.dump`. Salin/rename sementara file `audit-lpse.dump` menjadi `neo4j.dump` di dalam sebuah folder (misalnya `temp_dump/neo4j.dump`).
3. Jalankan perintah load:
   ```bash
   neo4j-admin database load neo4j --from-path=./temp_dump --overwrite-destination=true
   ```
4. Nyalakan kembali service Neo4j.

---

### Metode 3 — Alternatif Jika File `.dump` Gagal karena Perbedaan Versi Neo4j

File `.dump` Neo4j terkadang tidak kompatibel jika versi Neo4j Desktop di perangkat Anda lebih lama daripada versi pembuat dump. Jika itu terjadi, gunakan salah satu cara universal berikut (berjalan di **semua versi Neo4j 5.x / 2025.x / AuraDB**):

- **Cara A (Copy-Paste di Neo4j Desktop Query — Tanpa Python):**
  1. Di Neo4j Desktop, klik **`+ Create ▾`** &rarr; **Local instance** kosong (nama `audit-lpse`, password `auditlpse123`), lalu klik **Start**.
  2. Buka menu **Studio &rarr; Query**.
  3. Buka file `database/seed_neo4j_desktop.cypher`, salin seluruh isinya (`Ctrl+A` lalu `Ctrl+C`), paste ke editor Query, dan klik **Run**.

- **Cara B (Otomatis via Python `seed_runner.py`):**
  1. Nyalakan Neo4j (Desktop / Docker / AuraDB) dan pastikan `backend/.env` sudah diisi `NEO4J_URI`, `NEO4J_USER`, dan `NEO4J_PASSWORD` yang benar.
  2. Dari folder `audit-lpse/`, jalankan:
     ```bash
     python database/seed_runner.py
     ```

---

## Menyambungkan ke Web Aplikasi (Setelah Database Berjalan)

Setelah Neo4j di perangkat Anda berstatus **Running** dan berisi 175 node &amp; 389 relasi:

1. Salin `backend/.env.example` menjadi `backend/.env`, lalu pastikan passwordnya sesuai dengan password instance Neo4j Anda:
   ```env
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=auditlpse123
   NEO4J_DATABASE=neo4j
   ```
2. Jalankan backend dan frontend (lihat panduan lengkap di [../README.md](../README.md)):
   - **Terminal 1 (Backend):** `cd audit-lpse/backend` &rarr; `uvicorn main:app --reload --port 8000`
   - **Terminal 2 (Frontend):** `cd audit-lpse/frontend` &rarr; `npm run dev`
3. Buka **http://localhost:5173** di browser.

---

## Sumber Data &amp; Credit

- **OpenDataLabJakarta / `ocds-indonesia`** (https://github.com/OpenDataLabJakarta/ocds-indonesia, lisensi **ODC-ODbL**): Referensi dataset pengadaan publik Indonesia (LPSE) berformat *Open Contracting Data Standard (OCDS)* yang digunakan sebagai acuan dalam `generate_dataset.py` bersama templat LPSE terkalibrasi dan skenario kolusi sintetis.
