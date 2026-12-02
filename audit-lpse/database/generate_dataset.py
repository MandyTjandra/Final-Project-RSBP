"""
AuditLPSE Dataset Generator
---------------------------
Attempts to fetch real Indonesian OCDS procurement data (OpenDataLabJakarta/ocds-indonesia)
and enriches/calibrates it with realistic Indonesian LPSE tenders plus planted forensic
collusion patterns (Cover Bidding, Bid Rotation, Companion Bidders, PPK Conflict of Interest,
and Pass-Through Subcontracting).

Outputs:
  - database/seed_neo4j.cypher
  - database/csv/*.csv
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from typing import Any

import requests

OCDS_CANDIDATE_URLS = [
    "https://raw.githubusercontent.com/OpenDataLabJakarta/ocds-indonesia/master/data/tenders.csv",
    "https://raw.githubusercontent.com/OpenDataLabJakarta/ocds-indonesia/main/data/tenders.csv",
]

BASE_DIR = Path(__file__).resolve().parent
CSV_DIR = BASE_DIR / "csv"
CYPHER_PATH = BASE_DIR / "seed_neo4j.cypher"
DESKTOP_CYPHER_PATH = BASE_DIR / "seed_neo4j_desktop.cypher"


def sha256_short(val: str) -> str:
    return hashlib.sha256(val.encode("utf-8")).hexdigest()[:16]


def fetch_ocds_records(timeout: int = 4) -> list[dict[str, str]]:
    """Attempt to fetch real OCDS Indonesian procurement records; return [] on failure."""
    for url in OCDS_CANDIDATE_URLS:
        try:
            resp = requests.get(url, timeout=timeout)
            if resp.status_code == 200 and len(resp.text) > 100:
                lines = resp.text.splitlines()
                reader = csv.DictReader(lines)
                records = [row for _, row in zip(range(20), reader)]
                if records:
                    print(f"[OCDS] Fetched {len(records)} sample records from {url}")
                    return records
        except Exception as exc:
            print(f"[OCDS] Could not fetch {url} ({exc.__class__.__name__}); using calibrated LPSE fallback.")
    return []


def cypher_str(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    escaped = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def format_props(props: dict[str, Any]) -> str:
    items = [f"{k}: {cypher_str(v)}" for k, v in props.items()]
    return "{ " + ", ".join(items) + " }"


def build_dataset() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ocds_records = fetch_ocds_records()

    nodes: list[dict[str, Any]] = []
    rels: list[dict[str, Any]] = []

    def add_node(var: str, labels: list[str], props: dict[str, Any]) -> None:
        nodes.append({"var": var, "labels": labels, "props": props})

    def add_rel(src: str, rel_type: str, dst: str, props: dict[str, Any] | None = None) -> None:
        rels.append({"src": src, "type": rel_type, "dst": dst, "props": props or {}})

    # =========================================================================
    # 1. INSTANSI PEMERINTAH (8 Agencies: :Organisasi:InstansiPemerintah)
    # =========================================================================
    agencies = [
        ("SATKER-01", "Dinas Pekerjaan Umum dan Penataan Ruang Kota Surabaya", "Jawa Timur"),
        ("SATKER-02", "Dinas Kesehatan Provinsi Jawa Barat", "Jawa Barat"),
        ("SATKER-03", "Dinas Komunikasi dan Informatika DKI Jakarta", "DKI Jakarta"),
        ("SATKER-04", "RSUD Dr. Soetomo Provinsi Jawa Timur", "Jawa Timur"),
        ("SATKER-05", "Kementerian Perhubungan - Ditjen Perhubungan Darat", "Nasional"),
        ("SATKER-06", "Dinas Pendidikan dan Kebudayaan Kota Semarang", "Jawa Tengah"),
        ("SATKER-07", "Dinas Bina Marga dan Sumber Daya Air Kota Bandung", "Jawa Barat"),
        ("SATKER-08", "Kementerian Komunikasi dan Digital - Badan Aksesibilitas", "Nasional"),
    ]
    for idx, (kode, nama, wilayah) in enumerate(agencies, start=1):
        add_node(
            f"inst_{idx}",
            ["Organisasi", "InstansiPemerintah"],
            {"kode_satker": kode, "nama_instansi": nama, "wilayah": wilayah},
        )

    # =========================================================================
    # 2. ALAMAT KANTOR (31 Offices: 4 Shared Virtual/Ruko + 27 Distinct Physical)
    # =========================================================================
    addresses = [
        # Shared Virtual Offices / Suspicious Addresses (used in Cover Bidding & Shell Subkon)
        ("ALM-01", "Jl. HR Muhammad No. 88 Suite 402 (Virtual Office)", "Surabaya", "Virtual Office"),
        ("ALM-02", "Ruko Mega Grosir Blok C-17, Jl. Ahmad Yani", "Bandung", "Ruko Bersama"),
        ("ALM-03", "Gedung Menara Kadin Lt. 12 Unit B (Serviced Office)", "Jakarta Selatan", "Virtual Office"),
        ("ALM-04", "Jl. Pemuda No. 45 Kav. 3", "Semarang", "Ruko Bersama"),
        # Distinct Independent Physical Offices (1 per physical vendor)
        ("ALM-05", "Jl. Basuki Rahmat No. 112", "Surabaya", "Gedung Sendiri"),
        ("ALM-06", "Jl. Diponegoro No. 54", "Bandung", "Kantor Komersial"),
        ("ALM-07", "Jl. TB Simatupang Kav. 22", "Jakarta Selatan", "Gedung Perkantoran"),
        ("ALM-08", "Jl. Sudirman No. 201", "Jakarta Pusat", "Gedung Perkantoran"),
        ("ALM-09", "Jl. Pandanaran No. 78", "Semarang", "Kantor Komersial"),
        ("ALM-10", "Jl. Gubeng Kertajaya VII No. 19", "Surabaya", "Gedung Sendiri"),
        ("ALM-11", "Jl. Asia Afrika No. 133", "Bandung", "Gedung Perkantoran"),
        ("ALM-12", "Jl. MT Haryono Kav. 10", "Jakarta Timur", "Kantor Komersial"),
        ("ALM-13", "Jl. Raya Darmo No. 95", "Surabaya", "Gedung Sendiri"),
        ("ALM-14", "Jl. Gajah Mada No. 66", "Semarang", "Kantor Komersial"),
        ("ALM-15", "Jl. Soekarno Hatta No. 412", "Bandung", "Gedung Sendiri"),
        ("ALM-16", "Jl. Gatot Subroto Kav. 53", "Jakarta Selatan", "Gedung Perkantoran"),
        ("ALM-17", "Jl. Ahmad Yani No. 210", "Surabaya", "Kantor Komersial"),
        ("ALM-18", "Jl. Malioboro No. 128", "Yogyakarta", "Kantor Komersial"),
        ("ALM-19", "Jl. Rasuna Said Kav. C-11", "Jakarta Selatan", "Gedung Perkantoran"),
        ("ALM-20", "Jl. Thamrin No. 44", "Jakarta Pusat", "Gedung Perkantoran"),
        ("ALM-21", "Jl. Mayjen Sungkono No. 101", "Surabaya", "Gedung Sendiri"),
        ("ALM-22", "Jl. Dago No. 89", "Bandung", "Kantor Komersial"),
        ("ALM-23", "Jl. Imam Bonjol No. 32", "Semarang", "Gedung Sendiri"),
        ("ALM-24", "Jl. Kertajaya Indah No. 15", "Surabaya", "Gedung Sendiri"),
        ("ALM-25", "Jl. Pasteur No. 77", "Bandung", "Kantor Komersial"),
        ("ALM-26", "Jl. Mega Kuningan Lot 5.1", "Jakarta Selatan", "Gedung Perkantoran"),
        ("ALM-27", "Jl. Ahmad Yani No. 88", "Semarang", "Kantor Komersial"),
        ("ALM-28", "Jl. Jend. Sudirman No. 12", "Yogyakarta", "Gedung Sendiri"),
        ("ALM-29", "Jl. Braga No. 50", "Bandung", "Kantor Komersial"),
        ("ALM-30", "Jl. Kemang Raya No. 25", "Jakarta Selatan", "Kantor Komersial"),
        ("ALM-31", "Jl. Tunjungan No. 64", "Surabaya", "Gedung Perkantoran"),
    ]
    for idx, (id_alm, alamat, kota, tipe) in enumerate(addresses, start=1):
        add_node(
            f"alm_{idx}",
            ["EntitasPendukung", "AlamatKantor"],
            {"id_alamat": id_alm, "alamat_lengkap": alamat, "kota": kota, "tipe_gedung": tipe},
        )

    # =========================================================================
    # 3. INDIVIDU (:Aktor:Individu:{Direktur|Komisaris|PejabatPengadaan})
    # =========================================================================
    # 3A. Pejabat Pengadaan / PPK (12 PPKs)
    ppk_list = [
        ("IND-PPK-01", "Ir. Hendra Wijaya, M.T.", "3578011204750001"),        # COI Case 1
        ("IND-PPK-02", "Drs. Bambang Sutrisno, M.Si.", "3273021506720002"),  # COI Case 2
        ("IND-PPK-03", "Dra. Ratna Kusumawardhani", "3174032208780003"),
        ("IND-PPK-04", "dr. Agus Prasetiyo, MARS", "3578041011760004"),
        ("IND-PPK-05", "Ahmad Fauzi Rahman, S.T., M.Sc.", "3171050503800005"),
        ("IND-PPK-06", "Sri Wahyuningsih, S.E., M.M.", "3374061809790006"),
        ("IND-PPK-07", "Ir. Budi Santoso, M.Eng.", "3578072401740007"),
        ("IND-PPK-08", "Dedi Kurniawan, S.Kom., M.TI.", "3174083007820008"),
        ("IND-PPK-09", "Ir. Gunawan Wibisono", "3273091203760009"),
        ("IND-PPK-10", "Nuning Setiawati, S.Kom., M.M.", "3171102509810010"),
        ("IND-PPK-11", "Haryanto Nugroho, S.T.", "3578111406780011"),
        ("IND-PPK-12", "Dr. Kartika Sari Dewi, M.Kom.", "3174120812800012"),
    ]
    for idx, (id_ind, nama, nik) in enumerate(ppk_list, start=1):
        add_node(
            f"ppk_{idx}",
            ["Aktor", "Individu", "PejabatPengadaan"],
            {"id_individu": id_ind, "nama": nama, "nik_hash": sha256_short(nik)},
        )

    # 3B. Directors & Commissioners (52 individuals)
    individuals_spec = [
        # Ring 1 actors (Cover Ring 1 + COI Case 1)
        ("ind_1", "Direktur", "IND-001", "Hartono Salim", "3578010101800011"),
        ("ind_2", "Komisaris", "IND-002", "Dewi Kartika Sari", "3578010202820012"),
        ("ind_3", "Direktur", "IND-003", "Rudi Hartawan", "3578010303850013"),
        ("ind_4", "Direktur", "IND-004", "Surya Dharma Putra", "3578010404870014"),
        ("ind_5", "Komisaris", "IND-005", "Lestari Wijaya", "3578010505770015"),

        # Ring 2 actors (Bandung Cover Ring 2 + COI Case 2)
        ("ind_6", "Direktur", "IND-006", "Asep Saepudin", "3273020101810016"),
        ("ind_7", "Komisaris", "IND-007", "Taufik Hidayatullah", "3273020202790017"),
        ("ind_8", "Direktur", "IND-008", "Rina Marlina", "3273020303840018"),
        ("ind_9", "Direktur", "IND-009", "Dian Permana", "3273020404880019"),

        # Ring 3 actors (Jakarta IT Cover Ring 3)
        ("ind_10", "Direktur", "IND-010", "Kevin Pratama", "3174030101900020"),
        ("ind_11", "Komisaris", "IND-011", "Jessica Tanuwijaya", "3174030202910021"),
        ("ind_12", "Direktur", "IND-012", "Fajar Nugroho", "3174030303890022"),

        # Rotation Ring A (Instansi 1 - Dinas PU Surabaya)
        ("ind_13", "Direktur", "IND-013", "Bambang Eko Prasetyo", "3578040101780023"),
        ("ind_14", "Direktur", "IND-014", "Slamet Riyadi", "3578040202800024"),
        ("ind_15", "Direktur", "IND-015", "Wahyu Utomo", "3578040303830025"),
        ("ind_16", "Komisaris", "IND-016", "Hadi Sucipto", "3578040404750026"),

        # Rotation Ring B (Instansi 3 - Diskominfo DKI)
        ("ind_17", "Direktur", "IND-017", "Reza Pahlevi", "3171050101860027"),
        ("ind_18", "Direktur", "IND-018", "Andika Mahendra", "3171050202880028"),
        ("ind_19", "Direktur", "IND-019", "Nadia Putri Larasati", "3171050303920029"),
        ("ind_20", "Komisaris", "IND-020", "Yusuf Mansyuruddin", "3171050404760030"),

        # Companion Bidders (V16, V17)
        ("ind_21", "Direktur", "IND-021", "Joko Susilo", "3578060101850031"),
        ("ind_22", "Direktur", "IND-022", "Mochammad Ilham", "3171060202870032"),

        # Pass-Through Subcontracting Actors (V18->V19, V20->V21)
        ("ind_23", "Direktur", "IND-023", "Arif Budiman", "3374070101940033"),
        ("ind_24", "Direktur", "IND-024", "Teguh Santosa", "3374070202800034"),
        ("ind_25", "Direktur", "IND-025", "Bagus Prakoso", "3578080101950035"),
        ("ind_26", "Direktur", "IND-026", "Rendra Gunawan", "3578080202810036"),

        # Clean Independent Vendors (V22..V40) - Directors & Commissioners
        ("ind_27", "Direktur", "IND-027", "Ir. Darmawan Putra", "3578090101720037"),
        ("ind_28", "Direktur", "IND-028", "Dra. Siti Aminah", "3273090202760038"),
        ("ind_29", "Direktur", "IND-029", "Bayu Anggara, S.T.", "3174090303810039"),
        ("ind_30", "Direktur", "IND-030", "Ratna Sari Dewi, S.Kom.", "3171090404830040"),
        ("ind_31", "Direktur", "IND-031", "Hendra Gunawan, S.T.", "3374090505790041"),
        ("ind_32", "Direktur", "IND-032", "Maya Puspita, M.T.", "3578090606840042"),
        ("ind_33", "Direktur", "IND-033", "Galih Permadi, S.T.", "3273090707800043"),
        ("ind_34", "Direktur", "IND-034", "Anisa Rahmawati, S.Kom.", "3174090808860044"),
        ("ind_35", "Direktur", "IND-035", "Eko Wahyudi, S.T.", "3374090909770045"),
        ("ind_36", "Direktur", "IND-036", "Yudi Prasetya, S.T.", "3273100101780046"),
        ("ind_37", "Direktur", "IND-037", "Wulan Handayani, S.Kom.", "3174100202840047"),
        ("ind_38", "Direktur", "IND-038", "Firman Syahputra, M.T.", "3578100303750048"),
        ("ind_39", "Direktur", "IND-039", "Rizky Ramadhan, S.Kom.", "3171100404880049"),
        ("ind_40", "Direktur", "IND-040", "Nurul Hidayah, S.T.", "3471100505810050"),
        ("ind_41", "Direktur", "IND-041", "Agung Nugraha, M.T.", "3273100606790051"),
        ("ind_42", "Direktur", "IND-042", "Putri Amelia, S.Kom.", "3174100707860052"),
        ("ind_43", "Direktur", "IND-043", "Satria Wibawa, S.T.", "3578100808760053"),
        ("ind_44", "Direktur", "IND-044", "Dina Kartikasari, S.T.", "3374100909830054"),
        ("ind_45", "Direktur", "IND-045", "Irfan Hakim, S.Kom.", "3171101010820055"),
        # Independent Commissioners for clean vendors (so every clean vendor has a distinct governance pair)
        ("ind_46", "Komisaris", "IND-046", "Prof. Suharto Hadi", "3578110101650056"),
        ("ind_47", "Komisaris", "IND-047", "Ir. Kusuma Wardana", "3273110202680057"),
        ("ind_48", "Komisaris", "IND-048", "Drs. Mulyadi", "3174110303690058"),
        ("ind_49", "Komisaris", "IND-049", "Hj. Rahmawati", "3171110404700059"),
        ("ind_50", "Komisaris", "IND-050", "Ir. Hermawan Susanto", "3374110505670060"),
        ("ind_51", "Komisaris", "IND-051", "Dra. Endang Sulistyowati", "3578110606710061"),
        ("ind_52", "Komisaris", "IND-052", "H. Ahmad Zaini", "3273110707660062"),
    ]

    for var, role_label, id_ind, nama, nik in individuals_spec:
        add_node(
            var,
            ["Aktor", "Individu", role_label],
            {"id_individu": id_ind, "nama": nama, "nik_hash": sha256_short(nik)},
        )

    # Family Affiliations (:TERAFILIASI_KELUARGA)
    add_rel("ppk_1", "TERAFILIASI_KELUARGA", "ind_5", {"hubungan": "Suami-Istri"})
    add_rel("ind_5", "TERAFILIASI_KELUARGA", "ind_2", {"hubungan": "Saudara Kandung"})
    add_rel("ppk_2", "TERAFILIASI_KELUARGA", "ind_7", {"hubungan": "Sepupu"})
    add_rel("ind_1", "TERAFILIASI_KELUARGA", "ind_3", {"hubungan": "Saudara Ipar"})
    add_rel("ind_10", "TERAFILIASI_KELUARGA", "ind_11", {"hubungan": "Pasangan"})
    add_rel("ind_23", "TERAFILIASI_KELUARGA", "ind_24", {"hubungan": "Keponakan"})

    # =========================================================================
    # 4. PENYEDIA / VENDORS (40 Vendors: :Organisasi:Penyedia:{KontraktorKonstruksi|PenyediaIT})
    # =========================================================================
    vendors_spec = [
        # Cover Ring 1 (Surabaya Construction)
        ("v_1", "KontraktorKonstruksi", "VND-001", "PT Jaya Konstruksi Nusantara", "01.234.567.8-601.000", 2018, "Menengah", "alm_1"),
        ("v_2", "KontraktorKonstruksi", "VND-002", "CV Karya Mandiri Abadi", "01.234.568.9-601.000", 2021, "Kecil", "alm_1"),
        ("v_3", "KontraktorKonstruksi", "VND-003", "PT Surya Beton Perkasa", "01.234.569.0-601.000", 2024, "Menengah", "alm_1"),

        # Cover Ring 2 (Bandung Construction)
        ("v_4", "KontraktorKonstruksi", "VND-004", "PT Bina Medika Infrastruktur", "02.345.678.1-422.000", 2019, "Menengah", "alm_2"),
        ("v_5", "KontraktorKonstruksi", "VND-005", "CV Cipta Sarana Prima", "02.345.679.2-422.000", 2022, "Kecil", "alm_2"),
        ("v_6", "KontraktorKonstruksi", "VND-006", "PT Dian Karya Sentosa", "02.345.680.3-422.000", 2020, "Menengah", "alm_2"),

        # Cover Ring 3 (Jakarta IT)
        ("v_7", "PenyediaIT", "VND-007", "PT Solusi Digital Nusantara", "03.456.789.1-012.000", 2020, "Menengah", "alm_3"),
        ("v_8", "PenyediaIT", "VND-008", "PT Awan Data Mandiri", "03.456.790.2-012.000", 2024, "Kecil", "alm_3"),
        ("v_9", "PenyediaIT", "VND-009", "CV Cakra Teknologi Indonesia", "03.456.791.3-012.000", 2021, "Kecil", "alm_3"),

        # Bid Rotation Ring A (Surabaya Konstruksi)
        ("v_10", "KontraktorKonstruksi", "VND-010", "PT Tri Pilar Konstruksi", "04.111.222.3-602.000", 2015, "Besar", "alm_5"),
        ("v_11", "KontraktorKonstruksi", "VND-011", "PT Dharma Karya Utama", "04.111.223.4-602.000", 2016, "Besar", "alm_10"),
        ("v_12", "KontraktorKonstruksi", "VND-012", "PT Jatim Graha Sejahtera", "04.111.224.5-602.000", 2017, "Menengah", "alm_13"),

        # Bid Rotation Ring B (Jakarta IT)
        ("v_13", "PenyediaIT", "VND-013", "PT Siber Integrasi Sistem", "05.222.333.4-013.000", 2016, "Besar", "alm_7"),
        ("v_14", "PenyediaIT", "VND-014", "PT Nusantara Cloud Teknika", "05.222.334.5-013.000", 2017, "Besar", "alm_8"),
        ("v_15", "PenyediaIT", "VND-015", "PT Garuda Digital Solusi", "05.222.335.6-013.000", 2018, "Menengah", "alm_12"),

        # Companion Bidders
        ("v_16", "KontraktorKonstruksi", "VND-016", "CV Mitra Pendamping Jaya", "06.333.444.5-603.000", 2022, "Kecil", "alm_1"),
        ("v_17", "PenyediaIT", "VND-017", "CV Pelengkap Sistem Info", "06.333.445.6-014.000", 2023, "Kecil", "alm_3"),

        # Pass-Through Subcontracting Cases
        ("v_18", "KontraktorKonstruksi", "VND-018", "PT Anugerah Kilat Sejati", "07.444.555.6-503.000", 2024, "Menengah", "alm_4"),
        ("v_19", "KontraktorKonstruksi", "VND-019", "PT Bumi Putra Konstruksi", "07.444.556.7-503.000", 2012, "Besar", "alm_9"),
        ("v_20", "KontraktorKonstruksi", "VND-020", "CV Bintang Baru Mandiri", "07.444.557.8-604.000", 2025, "Kecil", "alm_4"),
        ("v_21", "KontraktorKonstruksi", "VND-021", "PT Adhi Karya Daerah", "07.444.558.9-604.000", 2011, "Besar", "alm_14"),

        # Clean Independent Vendors (V22..V40 - each with its own distinct physical office)
        ("v_22", "KontraktorKonstruksi", "VND-022", "PT Waskita Graha Mandiri", "08.555.666.1-605.000", 2010, "Besar", "alm_6"),
        ("v_23", "KontraktorKonstruksi", "VND-023", "PT Cipta Bangun Persada", "08.555.666.2-423.000", 2013, "Besar", "alm_11"),
        ("v_24", "PenyediaIT", "VND-024", "PT Telkomunikasi Integrasi Prima", "08.555.666.3-015.000", 2011, "Besar", "alm_15"),
        ("v_25", "PenyediaIT", "VND-025", "PT Data Analitika Indonesia", "08.555.666.4-016.000", 2014, "Menengah", "alm_16"),
        ("v_26", "KontraktorKonstruksi", "VND-026", "PT Semeru Konstruksi Sejati", "08.555.666.5-504.000", 2012, "Menengah", "alm_17"),
        ("v_27", "KontraktorKonstruksi", "VND-027", "PT Brantas Abipraya Regional", "08.555.666.6-606.000", 2009, "Besar", "alm_18"),
        ("v_28", "KontraktorKonstruksi", "VND-028", "PT Parahyangan Infrastruktur", "08.555.666.7-424.000", 2015, "Menengah", "alm_19"),
        ("v_29", "PenyediaIT", "VND-029", "PT Indosat Teknologi Solusi", "08.555.666.8-017.000", 2013, "Besar", "alm_20"),
        ("v_30", "KontraktorKonstruksi", "VND-030", "PT Kalimas Karya Sipil", "08.555.666.9-505.000", 2016, "Menengah", "alm_21"),
        ("v_31", "KontraktorKonstruksi", "VND-031", "PT Pasundan Raya Konstruksi", "08.555.667.0-425.000", 2011, "Besar", "alm_22"),
        ("v_32", "PenyediaIT", "VND-032", "PT Sentosa Jaringan Nusantara", "08.555.667.1-018.000", 2014, "Besar", "alm_23"),
        ("v_33", "KontraktorKonstruksi", "VND-033", "PT Majapahit Beton Utama", "08.555.667.2-607.000", 2012, "Menengah", "alm_24"),
        ("v_34", "PenyediaIT", "VND-034", "PT DigitalGov Sistemindo", "08.555.667.3-019.000", 2015, "Menengah", "alm_25"),
        ("v_35", "KontraktorKonstruksi", "VND-035", "PT Mataram Karya Konstruksi", "08.555.667.4-541.000", 2013, "Besar", "alm_26"),
        ("v_36", "KontraktorKonstruksi", "VND-036", "PT Siliwangi Bangun Sarana", "08.555.667.5-426.000", 2017, "Menengah", "alm_27"),
        ("v_37", "PenyediaIT", "VND-037", "PT Cendekia Informatika Utama", "08.555.667.6-020.000", 2012, "Besar", "alm_28"),
        ("v_38", "KontraktorKonstruksi", "VND-038", "PT Tanjung Perak Engineering", "08.555.667.7-608.000", 2010, "Besar", "alm_29"),
        ("v_39", "KontraktorKonstruksi", "VND-039", "PT Diponegoro Sipil Mandiri", "08.555.667.8-506.000", 2014, "Menengah", "alm_30"),
        ("v_40", "PenyediaIT", "VND-040", "PT Nusantara Cyber Solusindo", "08.555.667.9-021.000", 2016, "Menengah", "alm_31"),
    ]

    for var, spec, id_v, nama, npwp, thn, kual, alm_var in vendors_spec:
        add_node(
            var,
            ["Organisasi", "Penyedia", spec],
            {
                "id_penyedia": id_v,
                "nama_perusahaan": nama,
                "npwp_hash": sha256_short(npwp),
                "tahun_berdiri": thn,
                "kualifikasi_usaha": kual,
            },
        )
        status_sewa = "Virtual Office" if alm_var in {"alm_1", "alm_2", "alm_3", "alm_4"} else "Milik Sendiri"
        add_rel(var, "BERKANTOR_DI", alm_var, {"status_sewa": status_sewa})

    # Governance & Ownership Links (:MENJABAT_DI & :MEMILIKI_SAHAM)
    governance = [
        # Cover Ring 1
        ("ind_1", "v_1", "Direktur Utama", "2018-03-15", 60.0),
        ("ind_2", "v_1", "Komisaris Utama", "2018-03-15", 40.0),
        ("ind_3", "v_2", "Direktur", "2021-06-01", 55.0),
        ("ind_2", "v_2", "Komisaris", "2021-06-01", 25.0),
        ("ind_1", "v_2", None, None, 20.0),
        ("ind_4", "v_3", "Direktur", "2024-01-10", 50.0),
        ("ind_2", "v_3", "Komisaris", "2024-01-10", 50.0),

        # Cover Ring 2
        ("ind_6", "v_4", "Direktur", "2019-04-20", 35.0),
        ("ind_7", "v_4", "Komisaris Utama", "2019-04-20", 65.0),
        ("ind_8", "v_5", "Direktur", "2022-02-14", 40.0),
        ("ind_7", "v_5", None, None, 60.0),
        ("ind_9", "v_6", "Direktur", "2020-08-01", 50.0),
        ("ind_7", "v_6", "Komisaris", "2020-08-01", 50.0),

        # Cover Ring 3
        ("ind_10", "v_7", "Direktur Utama", "2020-05-11", 70.0),
        ("ind_11", "v_7", "Komisaris", "2020-05-11", 30.0),
        ("ind_10", "v_8", "Direktur", "2024-02-05", 80.0),
        ("ind_12", "v_9", "Direktur", "2021-09-12", 55.0),
        ("ind_11", "v_9", "Komisaris", "2021-09-12", 45.0),

        # Rotation Ring A
        ("ind_13", "v_10", "Direktur Utama", "2015-07-01", 60.0),
        ("ind_16", "v_10", "Komisaris", "2015-07-01", 40.0),
        ("ind_14", "v_11", "Direktur Utama", "2016-08-19", 65.0),
        ("ind_16", "v_11", None, None, 35.0),
        ("ind_15", "v_12", "Direktur", "2017-11-03", 70.0),
        ("ind_16", "v_12", "Komisaris", "2017-11-03", 30.0),

        # Rotation Ring B
        ("ind_17", "v_13", "Direktur Utama", "2016-04-12", 60.0),
        ("ind_20", "v_13", "Komisaris", "2016-04-12", 40.0),
        ("ind_18", "v_14", "Direktur", "2017-05-22", 65.0),
        ("ind_20", "v_14", "Komisaris", "2017-05-22", 35.0),
        ("ind_19", "v_15", "Direktur", "2018-10-08", 75.0),
        ("ind_20", "v_15", None, None, 25.0),

        # Companion Bidders
        ("ind_21", "v_16", "Direktur", "2022-01-15", 80.0),
        ("ind_16", "v_16", None, None, 20.0),
        ("ind_22", "v_17", "Direktur", "2023-03-20", 85.0),
        ("ind_20", "v_17", None, None, 15.0),

        # Pass-Through Cases
        ("ind_23", "v_18", "Direktur", "2024-03-01", 90.0),
        ("ind_24", "v_19", "Direktur Utama", "2012-06-15", 75.0),
        ("ind_25", "v_20", "Direktur", "2025-01-20", 95.0),
        ("ind_26", "v_21", "Direktur Utama", "2011-04-10", 80.0),

        # Clean Independent Vendors (each strictly independent)
        ("ind_27", "v_22", "Direktur Utama", "2010-02-01", 70.0),
        ("ind_46", "v_22", "Komisaris", "2010-02-01", 30.0),
        ("ind_28", "v_23", "Direktur Utama", "2013-05-14", 65.0),
        ("ind_47", "v_23", "Komisaris", "2013-05-14", 35.0),
        ("ind_29", "v_24", "Direktur Utama", "2011-09-23", 60.0),
        ("ind_48", "v_24", "Komisaris", "2011-09-23", 40.0),
        ("ind_30", "v_25", "Direktur", "2014-07-11", 75.0),
        ("ind_49", "v_25", "Komisaris", "2014-07-11", 25.0),
        ("ind_31", "v_26", "Direktur", "2012-11-30", 80.0),
        ("ind_50", "v_26", "Komisaris", "2012-11-30", 20.0),
        ("ind_32", "v_27", "Direktur Utama", "2009-01-19", 70.0),
        ("ind_51", "v_27", "Komisaris", "2009-01-19", 30.0),
        ("ind_33", "v_28", "Direktur", "2015-03-27", 65.0),
        ("ind_52", "v_28", "Komisaris", "2015-03-27", 35.0),
        ("ind_34", "v_29", "Direktur Utama", "2013-08-05", 60.0),
        ("ind_35", "v_30", "Direktur", "2016-12-01", 85.0),
        ("ind_36", "v_31", "Direktur Utama", "2011-05-10", 75.0),
        ("ind_37", "v_32", "Direktur Utama", "2014-04-18", 70.0),
        ("ind_38", "v_33", "Direktur", "2012-08-22", 80.0),
        ("ind_39", "v_34", "Direktur", "2015-09-14", 75.0),
        ("ind_40", "v_35", "Direktur Utama", "2013-03-01", 85.0),
        ("ind_41", "v_36", "Direktur", "2017-01-25", 70.0),
        ("ind_42", "v_37", "Direktur Utama", "2012-10-12", 65.0),
        ("ind_43", "v_38", "Direktur Utama", "2010-06-30", 80.0),
        ("ind_44", "v_39", "Direktur", "2014-11-05", 75.0),
        ("ind_45", "v_40", "Direktur", "2016-07-19", 80.0),
    ]

    for ind_var, v_var, jabatan, tgl, saham in governance:
        if jabatan is not None:
            add_rel(ind_var, "MENJABAT_DI", v_var, {"jabatan": jabatan, "tanggal_mulai": tgl})
        if saham is not None:
            add_rel(ind_var, "MEMILIKI_SAHAM", v_var, {"persentase_saham": saham})

    # =========================================================================
    # 5. PAKET TENDER (32 Tenders: :Pengadaan:PaketTender)
    # =========================================================================
    ocds_titles = [
        r.get("tender/title") or r.get("title") or ""
        for r in ocds_records
        if (r.get("tender/title") or r.get("title"))
    ]

    tenders_spec = [
        # --- Cover Bidding Ring 1 + COI Case 1 ---
        ("t_1", "RUP-2025-001", "Pembangunan Gedung Laboratorium Terpadu Dinas PU Surabaya", 12_500_000_000, 12_200_000_000, 2025, "Tender Cepat", "Pekerjaan Konstruksi", "inst_1", "ppk_1"),
        ("t_2", "RUP-2025-002", "Rehabilitasi Jembatan Kalimas Timur Tahap II", 8_400_000_000, 8_150_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_7"),

        # --- Cover Bidding Ring 2 + COI Case 2 ---
        ("t_3", "RUP-2025-003", "Renovasi Gedung IGD dan Rawat Inap Terpadu Jawa Barat", 18_000_000_000, 17_600_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_2", "ppk_2"),
        ("t_4", "RUP-2025-004", "Pembangunan Gudang Farmasi Provinsi Jawa Barat", 6_500_000_000, 6_350_000_000, 2025, "Tender Cepat", "Pekerjaan Konstruksi", "inst_2", "ppk_2"),

        # --- Cover Bidding Ring 3 ---
        ("t_5", "RUP-2025-005", "Pengadaan Infrastruktur Cloud Data Center Terpadu DKI", 22_000_000_000, 21_450_000_000, 2025, "Tender Umum", "Pengadaan IT", "inst_3", "ppk_3"),
        ("t_6", "RUP-2025-006", "Sistem Informasi Monitoring Lalu Lintas Angkutan Darat", 9_200_000_000, 8_950_000_000, 2025, "Tender Umum", "Pengadaan IT", "inst_5", "ppk_5"),

        # --- Bid Rotation Ring A (Instansi 1: Dinas PU Surabaya) ---
        ("t_7", "RUP-2024-007", "Peningkatan Jalan Lingkar Barat Surabaya Seksi 1", 14_000_000_000, 13_700_000_000, 2024, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_7"),
        ("t_8", "RUP-2024-008", "Pembangunan Saluran Drainase Primer Wilayah Timur", 9_800_000_000, 9_500_000_000, 2024, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_7"),
        ("t_9", "RUP-2025-009", "Revitalisasi Trotoar dan Utilitas Koridor Darmo", 11_200_000_000, 10_900_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_7"),
        ("t_10", "RUP-2025-010", "Normalisasi Kali Wonokromo dan Tanggul Penahan Banjir", 15_500_000_000, 15_100_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_1"),
        ("t_11", "RUP-2026-011", "Pembangunan Flyover Bundaran Waru Akses Kota", 24_500_000_000, 23_900_000_000, 2026, "Tender Umum", "Pekerjaan Konstruksi", "inst_1", "ppk_11"),

        # --- Bid Rotation Ring B (Instansi 3: Diskominfo DKI Jakarta) ---
        ("t_12", "RUP-2024-012", "Pengembangan Platform Smart City Jakarta Data Hub", 16_000_000_000, 15_600_000_000, 2024, "Tender Umum", "Pengadaan IT", "inst_3", "ppk_8"),
        ("t_13", "RUP-2024-013", "Integrasi Jaringan Fiber Optik Kecamatan DKI Jakarta", 10_500_000_000, 10_200_000_000, 2024, "Tender Umum", "Pengadaan IT", "inst_3", "ppk_8"),
        ("t_14", "RUP-2025-014", "Pengadaan Security Operations Center (SOC) Pemprov DKI", 13_800_000_000, 13_450_000_000, 2025, "Tender Umum", "Pengadaan IT", "inst_3", "ppk_3"),
        ("t_15", "RUP-2025-015", "Modernisasi Portal Layanan Publik Jakarta Kini", 7_600_000_000, 7_400_000_000, 2025, "Tender Cepat", "Pengadaan IT", "inst_3", "ppk_8"),
        ("t_16", "RUP-2026-016", "Sistem Manajemen Arsip Elektronik Terpusat DKI", 8_900_000_000, 8_650_000_000, 2026, "Tender Umum", "Pengadaan IT", "inst_3", "ppk_10"),

        # --- Pass-Through Subcontracting Cases ---
        ("t_17", "RUP-2025-017", "Pembangunan Gedung Unit Sekolah Baru SMPN Terpadu Semarang", 11_000_000_000, 10_750_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_6", "ppk_6"),
        ("t_18", "RUP-2025-018", "Konstruksi Gedung Instalasi Bedah Sentral RSUD Dr. Soetomo", 19_500_000_000, 19_000_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_4", "ppk_4"),

        # --- Clean Competitive Tenders (t_19..t_32) ---
        ("t_19", "RUP-2025-019", ocds_titles[0] if len(ocds_titles) > 0 else "Pembangunan Ruang Kelas Baru SDN Unggulan Semarang", 4_200_000_000, 4_050_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_6", "ppk_6"),
        ("t_20", "RUP-2025-020", ocds_titles[1] if len(ocds_titles) > 1 else "Renovasi Poliklinik Rawat Jalan RSUD Dr. Soetomo", 5_800_000_000, 5_650_000_000, 2025, "Tender Cepat", "Pekerjaan Konstruksi", "inst_4", "ppk_4"),
        ("t_21", "RUP-2025-021", "Pengembangan Sistem Rekam Medis Elektronik Terintegrasi", 6_200_000_000, 6_000_000_000, 2025, "Tender Umum", "Pengadaan IT", "inst_4", "ppk_4"),
        ("t_22", "RUP-2025-022", "Pembangunan Terminal Tipe A Terpadu Jawa Tengah", 21_000_000_000, 20_400_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_5", "ppk_5"),
        ("t_23", "RUP-2026-023", "Audit Keamanan Infrastruktur SPBE Nasional", 3_500_000_000, 3_400_000_000, 2026, "Tender Cepat", "Pengadaan IT", "inst_5", "ppk_5"),
        ("t_24", "RUP-2026-024", "Pemeliharaan Berkala Jalan Provinsi Jawa Barat Paket IV", 7_200_000_000, 7_000_000_000, 2026, "Tender Umum", "Pekerjaan Konstruksi", "inst_2", "ppk_9"),
        ("t_25", "RUP-2025-025", "Pembangunan Kolam Retensi Pengendali Banjir Gedebage", 14_800_000_000, 14_400_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_7", "ppk_9"),
        ("t_26", "RUP-2025-026", "Pelebaran Jalan Soekarno Hatta Bandung Koridor Timur", 12_100_000_000, 11_800_000_000, 2025, "Tender Umum", "Pekerjaan Konstruksi", "inst_7", "ppk_9"),
        ("t_27", "RUP-2026-027", "Pengadaan Jaringan Backbone BTS Daerah 3T Wilayah Timur", 24_000_000_000, 23_400_000_000, 2026, "Tender Umum", "Pengadaan IT", "inst_8", "ppk_12"),
        ("t_28", "RUP-2025-028", "Pengembangan Portal Satu Data Indonesia Regional", 5_400_000_000, 5_250_000_000, 2025, "Tender Cepat", "Pengadaan IT", "inst_8", "ppk_12"),
        ("t_29", "RUP-2026-029", "Rehabilitasi Gedung Sekolah Menengah Kejuruan Kota Semarang", 4_900_000_000, 4_750_000_000, 2026, "Tender Umum", "Pekerjaan Konstruksi", "inst_6", "ppk_6"),
        ("t_30", "RUP-2026-030", "Pembangunan Jembatan Penyeberangan Orang Stasiun Gubeng", 8_100_000_000, 7_900_000_000, 2026, "Tender Cepat", "Pekerjaan Konstruksi", "inst_1", "ppk_11"),
        ("t_31", "RUP-2026-031", "Implementasi Sistem Manajemen Keamanan Informasi ISO 27001", 2_800_000_000, 2_720_000_000, 2026, "Tender Cepat", "Pengadaan IT", "inst_3", "ppk_10"),
        ("t_32", "RUP-2026-032", "Pembangunan Gedung Laboratorium Kesehatan Daerah Jawa Barat", 10_200_000_000, 9_950_000_000, 2026, "Tender Umum", "Pekerjaan Konstruksi", "inst_2", "ppk_9"),
    ]

    hps_map: dict[str, int] = {}
    for var, kode_rup, nama, pagu, hps, thn, metode, kat, inst_var, ppk_var in tenders_spec:
        hps_map[var] = hps
        add_node(
            var,
            ["Pengadaan", "PaketTender"],
            {
                "kode_rup": kode_rup,
                "nama_paket": nama,
                "nilai_pagu": pagu,
                "nilai_hps": hps,
                "tahun_anggaran": thn,
                "metode_lelang": metode,
                "kategori": kat,
            },
        )
        add_rel(inst_var, "MENGADAKAN", var, {"tahun_anggaran": thn})
        add_rel(ppk_var, "BERTANGGUNG_JAWAB_ATAS", var, {})

    def place_bid(v_var: str, t_var: str, selisih_pct: float, waktu: str, is_winner: bool = False, tgl_win: str = "") -> None:
        hps = hps_map[t_var]
        nilai = int(round(hps * (1.0 + selisih_pct / 100.0)))
        add_rel(
            v_var,
            "MENGAJUKAN_PENAWARAN",
            t_var,
            {
                "nilai_penawaran": nilai,
                "selisih_hps_persen": round(selisih_pct, 2),
                "waktu_submit": waktu,
            },
        )
        if is_winner:
            add_rel(
                v_var,
                "MEMENANGKAN",
                t_var,
                {
                    "nilai_kontrak": nilai,
                    "tanggal_penetapan": tgl_win,
                },
            )

    # =========================================================================
    # 6. BIDDING & FRAUD PATTERNS
    # =========================================================================
    # --- Cover Bidding Ring 1 (v_1, v_2, v_3 + clean v_22) ---
    place_bid("v_3", "t_1", -0.85, "2025-03-10T10:12:00", is_winner=True, tgl_win="2025-03-20")
    place_bid("v_1", "t_1", -0.55, "2025-03-10T10:18:00")
    place_bid("v_2", "t_1", -0.30, "2025-03-10T10:21:00")
    place_bid("v_22", "t_1", -6.40, "2025-03-10T14:05:00")

    place_bid("v_1", "t_2", -1.10, "2025-04-05T09:30:00", is_winner=True, tgl_win="2025-04-16")
    place_bid("v_2", "t_2", -0.60, "2025-04-05T09:34:00")
    place_bid("v_3", "t_2", -0.25, "2025-04-05T09:39:00")

    # --- Cover Bidding Ring 2 (v_4, v_5, v_6) ---
    place_bid("v_4", "t_3", -1.20, "2025-05-02T11:01:00", is_winner=True, tgl_win="2025-05-14")
    place_bid("v_5", "t_3", -0.75, "2025-05-02T11:06:00")
    place_bid("v_6", "t_3", -0.40, "2025-05-02T11:11:00")
    place_bid("v_23", "t_3", -7.80, "2025-05-02T15:20:00")

    place_bid("v_5", "t_4", -1.35, "2025-06-10T13:15:00", is_winner=True, tgl_win="2025-06-21")
    place_bid("v_4", "t_4", -0.90, "2025-06-10T13:19:00")
    place_bid("v_6", "t_4", -0.45, "2025-06-10T13:24:00")

    # --- Cover Bidding Ring 3 (v_7, v_8, v_9) ---
    place_bid("v_8", "t_5", -0.95, "2025-07-08T16:02:00", is_winner=True, tgl_win="2025-07-19")
    place_bid("v_7", "t_5", -0.60, "2025-07-08T16:05:00")
    place_bid("v_9", "t_5", -0.20, "2025-07-08T16:09:00")
    place_bid("v_24", "t_5", -8.50, "2025-07-08T10:15:00")

    place_bid("v_7", "t_6", -1.15, "2025-08-11T14:40:00", is_winner=True, tgl_win="2025-08-22")
    place_bid("v_8", "t_6", -0.70, "2025-08-11T14:44:00")
    place_bid("v_9", "t_6", -0.35, "2025-08-11T14:49:00")

    # --- Bid Rotation Ring A (Instansi 1: t_7..t_11; v_10, v_11, v_12 rotate + companion v_16) ---
    rotation_a = [
        ("t_7", "v_10", "2024-03-25", -1.80, -1.10, -0.70, -0.40),
        ("t_8", "v_11", "2024-06-18", -1.20, -1.95, -0.80, -0.50),
        ("t_9", "v_12", "2025-02-14", -1.15, -0.85, -1.75, -0.30),
        ("t_10", "v_10", "2025-09-09", -1.90, -1.30, -0.95, -0.45),
        ("t_11", "v_11", "2026-03-12", -1.05, -1.85, -0.75, -0.35),
    ]
    for t_var, winner, tgl_win, p10, p11, p12, p16 in rotation_a:
        place_bid("v_10", t_var, p10, f"{tgl_win}T09:10:00", is_winner=(winner == "v_10"), tgl_win=tgl_win)
        place_bid("v_11", t_var, p11, f"{tgl_win}T09:15:00", is_winner=(winner == "v_11"), tgl_win=tgl_win)
        place_bid("v_12", t_var, p12, f"{tgl_win}T09:20:00", is_winner=(winner == "v_12"), tgl_win=tgl_win)
        place_bid("v_16", t_var, p16, f"{tgl_win}T09:25:00", is_winner=False)

    # --- Bid Rotation Ring B (Instansi 3: t_12..t_16; v_13, v_14, v_15 rotate + companion v_17) ---
    rotation_b = [
        ("t_12", "v_13", "2024-04-12", -1.70, -1.00, -0.60, -0.25),
        ("t_13", "v_14", "2024-08-21", -1.05, -1.85, -0.65, -0.30),
        ("t_14", "v_15", "2025-03-30", -1.10, -0.70, -1.65, -0.20),
        ("t_15", "v_13", "2025-10-15", -1.95, -1.25, -0.80, -0.35),
        ("t_16", "v_14", "2026-04-08", -0.95, -1.75, -0.60, -0.25),
    ]
    for t_var, winner, tgl_win, p13, p14, p15, p17 in rotation_b:
        place_bid("v_13", t_var, p13, f"{tgl_win}T10:10:00", is_winner=(winner == "v_13"), tgl_win=tgl_win)
        place_bid("v_14", t_var, p14, f"{tgl_win}T10:15:00", is_winner=(winner == "v_14"), tgl_win=tgl_win)
        place_bid("v_15", t_var, p15, f"{tgl_win}T10:20:00", is_winner=(winner == "v_15"), tgl_win=tgl_win)
        place_bid("v_17", t_var, p17, f"{tgl_win}T10:25:00", is_winner=False)

    # --- Pass-Through Subcontracting Cases (t_17 and t_18) ---
    place_bid("v_18", "t_17", -1.40, "2025-05-18T11:00:00", is_winner=True, tgl_win="2025-05-29")
    place_bid("v_19", "t_17", -0.50, "2025-05-18T11:10:00")
    place_bid("v_26", "t_17", -6.20, "2025-05-18T14:20:00")
    t17_contract = int(round(hps_map["t_17"] * (1.0 - 1.40 / 100.0)))
    add_rel("v_18", "SUBKONTRAK_KE", "v_19", {"nilai_subkon": int(round(t17_contract * 0.78)), "persentase_kontrak": 78.0})

    place_bid("v_20", "t_18", -1.55, "2025-07-12T13:00:00", is_winner=True, tgl_win="2025-07-24")
    place_bid("v_21", "t_18", -0.45, "2025-07-12T13:08:00")
    place_bid("v_27", "t_18", -5.90, "2025-07-12T16:15:00")
    t18_contract = int(round(hps_map["t_18"] * (1.0 - 1.55 / 100.0)))
    add_rel("v_20", "SUBKONTRAK_KE", "v_21", {"nilai_subkon": int(round(t18_contract * 0.72)), "persentase_kontrak": 72.0})

    # --- Clean Competitive Tenders (t_19..t_32) ---
    clean_bidding = [
        ("t_19", "v_26", "2025-04-10", [("v_26", -9.5), ("v_28", -7.2), ("v_30", -4.8), ("v_39", -3.9)]),
        ("t_20", "v_27", "2025-05-22", [("v_27", -11.2), ("v_22", -8.4), ("v_23", -5.5), ("v_38", -4.2)]),
        ("t_21", "v_24", "2025-06-18", [("v_24", -12.0), ("v_25", -9.1), ("v_29", -6.3), ("v_32", -4.5)]),
        ("t_22", "v_22", "2025-08-05", [("v_22", -10.5), ("v_23", -7.9), ("v_27", -5.1), ("v_35", -4.0)]),
        ("t_23", "v_25", "2026-02-14", [("v_25", -13.4), ("v_24", -9.8), ("v_29", -6.0), ("v_37", -4.4)]),
        ("t_24", "v_28", "2026-03-28", [("v_28", -8.7), ("v_23", -6.2), ("v_30", -4.1), ("v_31", -3.4)]),
        ("t_25", "v_31", "2025-09-12", [("v_31", -10.8), ("v_36", -8.1), ("v_28", -5.4), ("v_33", -3.8)]),
        ("t_26", "v_36", "2025-11-03", [("v_36", -9.2), ("v_31", -7.0), ("v_35", -4.9), ("v_30", -3.6)]),
        ("t_27", "v_32", "2026-01-20", [("v_32", -11.5), ("v_37", -8.9), ("v_34", -6.1), ("v_40", -4.2)]),
        ("t_28", "v_34", "2025-10-18", [("v_34", -10.1), ("v_39", -7.5), ("v_40", -5.2), ("v_25", -3.9)]),
        ("t_29", "v_39", "2026-04-02", [("v_39", -9.8), ("v_35", -7.1), ("v_30", -5.0), ("v_26", -3.5)]),
        ("t_30", "v_38", "2026-05-11", [("v_38", -12.3), ("v_33", -9.0), ("v_27", -6.2), ("v_22", -4.7)]),
        ("t_31", "v_37", "2026-06-09", [("v_37", -10.9), ("v_40", -8.3), ("v_34", -5.8), ("v_29", -4.1)]),
        ("t_32", "v_35", "2026-07-15", [("v_35", -11.0), ("v_33", -8.2), ("v_36", -5.6), ("v_31", -4.0)]),
    ]
    for t_var, winner, tgl_win, bids in clean_bidding:
        for idx_b, (v_var, pct) in enumerate(bids):
            hour = 9 + idx_b * 2
            place_bid(v_var, t_var, pct, f"{tgl_win}T{hour:02d}:15:00", is_winner=(v_var == winner), tgl_win=tgl_win)

    return nodes, rels


def write_outputs(nodes: list[dict[str, Any]], rels: list[dict[str, Any]]) -> None:
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    lines: list[str] = [
        "// ============================================================================",
        "// AuditLPSE: Neo4j 3-Tier Multi-Label Graph Database Seed Script",
        f"// Nodes: {len(nodes)} | Relationships: {len(rels)}",
        "// Compatible with Neo4j 5 Community & Neo4j AuraDB Free",
        "// ============================================================================",
        "",
        "// --- Schema Constraints ---",
        "CREATE CONSTRAINT constraint_instansi IF NOT EXISTS FOR (n:InstansiPemerintah) REQUIRE n.kode_satker IS UNIQUE;",
        "CREATE CONSTRAINT constraint_alamat IF NOT EXISTS FOR (n:AlamatKantor) REQUIRE n.id_alamat IS UNIQUE;",
        "CREATE CONSTRAINT constraint_individu IF NOT EXISTS FOR (n:Individu) REQUIRE n.id_individu IS UNIQUE;",
        "CREATE CONSTRAINT constraint_penyedia IF NOT EXISTS FOR (n:Penyedia) REQUIRE n.id_penyedia IS UNIQUE;",
        "CREATE CONSTRAINT constraint_tender IF NOT EXISTS FOR (n:PaketTender) REQUIRE n.kode_rup IS UNIQUE;",
        "",
        "// --- Nodes ---",
    ]

    node_lookup: dict[str, tuple[str, str, Any]] = {}
    unique_keys = {
        "InstansiPemerintah": "kode_satker",
        "AlamatKantor": "id_alamat",
        "Individu": "id_individu",
        "Penyedia": "id_penyedia",
        "PaketTender": "kode_rup",
    }

    for n in nodes:
        label_str = ":" + ":".join(n["labels"])
        lines.append(f"CREATE ({n['var']}{label_str} {format_props(n['props'])});")
        for lbl in reversed(n["labels"]):
            if lbl in unique_keys:
                ukey = unique_keys[lbl]
                node_lookup[n["var"]] = (lbl, ukey, n["props"][ukey])
                break

    lines.append("")
    lines.append("// --- Relationships ---")
    for r in rels:
        src_lbl, src_key, src_val = node_lookup[r["src"]]
        dst_lbl, dst_key, dst_val = node_lookup[r["dst"]]
        props_str = f" {format_props(r['props'])}" if r["props"] else ""
        lines.append(
            f"MATCH (a:{src_lbl} {{{src_key}: {cypher_str(src_val)}}}), "
            f"(b:{dst_lbl} {{{dst_key}: {cypher_str(dst_val)}}}) "
            f"CREATE (a)-[:{r['type']}{props_str}]->(b);"
        )

    CYPHER_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 1B. Write seed_neo4j_desktop.cypher (single CREATE block for Neo4j Desktop Browser)
    desktop_lines: list[str] = [
        "// ============================================================================",
        "// AuditLPSE: Skrip Seed Khusus Neo4j Desktop / Neo4j Browser",
        f"// Nodes: {len(nodes)} | Relationships: {len(rels)}",
        "// Catatan: Jalankan Blok 1 (atau langsung Blok 2) di Neo4j Browser.",
        "// ============================================================================",
        "",
        "// --- BLOK 1 (Opsional): Jalankan jika Multi-Statement Query Editor aktif ---",
        "// CREATE CONSTRAINT constraint_instansi IF NOT EXISTS FOR (n:InstansiPemerintah) REQUIRE n.kode_satker IS UNIQUE;",
        "// CREATE CONSTRAINT constraint_alamat IF NOT EXISTS FOR (n:AlamatKantor) REQUIRE n.id_alamat IS UNIQUE;",
        "// CREATE CONSTRAINT constraint_individu IF NOT EXISTS FOR (n:Individu) REQUIRE n.id_individu IS UNIQUE;",
        "// CREATE CONSTRAINT constraint_penyedia IF NOT EXISTS FOR (n:Penyedia) REQUIRE n.id_penyedia IS UNIQUE;",
        "// CREATE CONSTRAINT constraint_tender IF NOT EXISTS FOR (n:PaketTender) REQUIRE n.kode_rup IS UNIQUE;",
        "",
        "// --- BLOK 2: 1 Query Tunggal (Copy-Paste langsung ke Neo4j Browser & klik Play) ---",
        "CREATE",
    ]
    create_items: list[str] = []
    for n in nodes:
        label_str = ":" + ":".join(n["labels"])
        create_items.append(f"  ({n['var']}{label_str} {format_props(n['props'])})")
    for r in rels:
        props_str = f" {format_props(r['props'])}" if r["props"] else ""
        create_items.append(f"  ({r['src']})-[:{r['type']}{props_str}]->({r['dst']})")
    desktop_lines.append(",\n".join(create_items) + ";")
    DESKTOP_CYPHER_PATH.write_text("\n".join(desktop_lines) + "\n", encoding="utf-8")

    buckets: dict[str, list[dict[str, Any]]] = {
        "instansi": [],
        "alamat": [],
        "individu": [],
        "penyedia": [],
        "tender": [],
    }
    for n in nodes:
        labels = set(n["labels"])
        row = {"labels": ";".join(n["labels"]), **n["props"]}
        if "InstansiPemerintah" in labels:
            buckets["instansi"].append(row)
        elif "AlamatKantor" in labels:
            buckets["alamat"].append(row)
        elif "Individu" in labels:
            buckets["individu"].append(row)
        elif "Penyedia" in labels:
            buckets["penyedia"].append(row)
        elif "PaketTender" in labels:
            buckets["tender"].append(row)

    for name, rows in buckets.items():
        if not rows:
            continue
        path = CSV_DIR / f"nodes_{name}.csv"
        fieldnames = list(rows[0].keys())
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    rel_rows = []
    all_rel_prop_keys: list[str] = []
    for r in rels:
        for k in r["props"]:
            if k not in all_rel_prop_keys:
                all_rel_prop_keys.append(k)
    for r in rels:
        _, _, src_val = node_lookup[r["src"]]
        _, _, dst_val = node_lookup[r["dst"]]
        row = {"source_id": src_val, "type": r["type"], "target_id": dst_val}
        for k in all_rel_prop_keys:
            row[k] = r["props"].get(k, "")
        rel_rows.append(row)

    with (CSV_DIR / "relationships.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["source_id", "type", "target_id", *all_rel_prop_keys])
        writer.writeheader()
        writer.writerows(rel_rows)

    unique_labels = sorted({lbl for n in nodes for lbl in n["labels"]})
    unique_rel_types = sorted({r["type"] for r in rels})
    unique_props = sorted(
        {k for n in nodes for k in n["props"].keys()}
        | {k for r in rels for k in r["props"].keys()}
    )
    print(f"[Dataset] Generated {len(nodes)} nodes and {len(rels)} relationships.")
    print(f"[Dataset] Distinct Labels ({len(unique_labels)}): {', '.join(unique_labels)}")
    print(f"[Dataset] Distinct Rel Types ({len(unique_rel_types)}): {', '.join(unique_rel_types)}")
    print(f"[Dataset] Distinct Properties ({len(unique_props)}): {', '.join(unique_props)}")
    print(f"[Output] Wrote {CYPHER_PATH}")
    print(f"[Output] Wrote {DESKTOP_CYPHER_PATH}")
    print(f"[Output] Wrote CSVs to {CSV_DIR}")


if __name__ == "__main__":
    nodes, rels = build_dataset()
    write_outputs(nodes, rels)
