import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Code2,
  Download,
  GitFork,
  Play,
  RotateCcw,
  Search,
  Sparkles,
  Terminal,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import { api } from '../api';
import { formatCellValue, isCurrencyColumn } from '../utils/formatters';

const TEAM_TABS = [
  {
    id: 1,
    short: 'Mandy · Q1–Q3',
    subtitle: 'Cover & Siklus',
    queryIds: [1, 2, 3],
  },
  {
    id: 2,
    short: 'Aqil · Q4–Q6',
    subtitle: 'Rotasi & Puppet',
    queryIds: [4, 5, 6],
  },
  {
    id: 3,
    short: 'Nawfal · Q7–Q9',
    subtitle: 'Konflik & Subkon',
    queryIds: [7, 8, 9],
  },
  {
    id: 4,
    short: 'Afsal · Q10–Q12',
    subtitle: 'Risiko & Bersih',
    queryIds: [10, 11, 12],
  },
];

const SANDBOX_PRESETS = [
  {
    label: 'Pemenang & PPK',
    cypher: `MATCH (p:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender)<-[w:MEMENANGKAN]-(v:Penyedia)\nRETURN t.kode_rup AS kode_rup, t.nama_paket AS nama_paket, p.nama AS ppk, v.nama_perusahaan AS pemenang, w.nilai_kontrak AS nilai_kontrak\nORDER BY w.nilai_kontrak DESC\nLIMIT 15`,
  },
  {
    label: 'Vendor Baru (>=2024)',
    cypher: `MATCH (v:Penyedia)-[w:MEMENANGKAN]->(t:PaketTender)\nWHERE v.tahun_berdiri >= 2024\nRETURN v.nama_perusahaan AS vendor_baru, v.tahun_berdiri AS tahun_berdiri, t.kode_rup AS kode_rup, t.nama_paket AS paket, w.nilai_kontrak AS nilai_kontrak`,
  },
  {
    label: 'Alamat Virtual Office',
    cypher: `MATCH (v:Penyedia)-[bk:BERKANTOR_DI]->(a:AlamatKantor)\nWHERE a.tipe_gedung IN ['Virtual Office', 'Ruko Bersama']\nRETURN a.alamat_lengkap AS alamat, a.kota AS kota, a.tipe_gedung AS tipe, collect(v.nama_perusahaan) AS daftar_vendor, count(v) AS jumlah_vendor\nORDER BY jumlah_vendor DESC`,
  },
];

const RISK_BADGE = {
  KRITIS: 'bg-rose-100 text-rose-800 border-rose-300',
  TINGGI: 'bg-amber-100 text-amber-800 border-amber-300',
  SEDANG: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  RENDAH: 'bg-emerald-100 text-emerald-800 border-emerald-300',
};

export default function AuditModules({ onGraphResult, onSelectTender, onFocusEntity, onDataMutated }) {
  const [activeTab, setActiveTab] = useState(1);
  const [queriesMeta, setQueriesMeta] = useState({});
  const [paramValues, setParamValues] = useState({});
  const [cypherDrafts, setCypherDrafts] = useState({});
  const [expandedCypher, setExpandedCypher] = useState({});
  const [activeQueryResult, setActiveQueryResult] = useState(null);
  const [runningId, setRunningId] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const [tableFilter, setTableFilter] = useState('');
  const [overviewOpen, setOverviewOpen] = useState(false);

  // Standalone Live Cypher Drawer
  const [sandboxOpen, setSandboxOpen] = useState(false);
  const [sandboxCypher, setSandboxCypher] = useState(SANDBOX_PRESETS[0].cypher);

  useEffect(() => {
    api
      .getQueriesMeta()
      .then((res) => {
        const metaMap = {};
        const paramsMap = {};
        const draftsMap = {};
        for (const q of res.queries || []) {
          metaMap[q.id] = q;
          paramsMap[q.id] = { ...(q.default_params || {}) };
          draftsMap[q.id] = q.cypher;
        }
        setQueriesMeta(metaMap);
        setParamValues(paramsMap);
        setCypherDrafts(draftsMap);
      })
      .catch((err) => setErrorMsg(err.message));
  }, []);

  const handleRunQuery = async (queryId) => {
    setRunningId(queryId);
    setErrorMsg('');
    setStatusMsg('');
    setTableFilter('');
    try {
      const defaults = queriesMeta[queryId]?.default_params || {};
      const rawParams = paramValues[queryId] || {};
      const params = {};
      for (const [k, defVal] of Object.entries(defaults)) {
        const val = rawParams[k];
        params[k] = val === '' || val === undefined || val === null ? defVal : val;
      }
      const result = await api.runVitalQuery(queryId, params);
      setActiveQueryResult(result);
      if (result.graph && onGraphResult) {
        onGraphResult(result.graph, result.title);
      }
      if (result.is_write) {
        setStatusMsg(`Relasi/node graf berhasil dibuat atau diperbarui (${result.row_count} baris dari Q${queryId}).`);
        if (onDataMutated) await onDataMutated();
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunningId(null);
    }
  };

  const handleResetQuery = async (queryId) => {
    setRunningId(`reset-${queryId}`);
    setErrorMsg('');
    setStatusMsg('');
    try {
      const res = await api.resetVitalQuery(queryId);
      setStatusMsg(res.message || `Relasi hasil Q${queryId} berhasil dihapus.`);
      if (activeQueryResult?.id === queryId) {
        setActiveQueryResult(null);
      }
      if (onDataMutated) await onDataMutated();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunningId(null);
    }
  };

  const handleJumpAndRun = (queryId) => {
    const targetTab = TEAM_TABS.find((t) => t.queryIds.includes(queryId));
    if (targetTab) setActiveTab(targetTab.id);
    setSandboxOpen(false);
    setOverviewOpen(false);
    handleRunQuery(queryId);
  };

  const handleRunLiveCypher = async (cypherText, params = {}, label = 'Live Cypher Sandbox') => {
    setRunningId('live');
    setErrorMsg('');
    setTableFilter('');
    try {
      const res = await api.runLiveCypher(cypherText, params);
      setActiveQueryResult({
        id: 'live',
        title: label,
        engine: 'Neo4j Live Read-Only Sandbox',
        row_count: res.row_count,
        records: res.records,
        graph: res.graph,
      });
      if (res.graph && onGraphResult) {
        onGraphResult(res.graph, label);
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunningId(null);
    }
  };

  const currentTab = TEAM_TABS.find((t) => t.id === activeTab) || TEAM_TABS[0];

  const columns =
    activeQueryResult?.records && activeQueryResult.records.length > 0
      ? Object.keys(activeQueryResult.records[0])
      : [];

  const filteredRecords = useMemo(() => {
    const rows = activeQueryResult?.records || [];
    const q = tableFilter.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((row) =>
      Object.values(row).some((val) => String(val).toLowerCase().includes(q))
    );
  }, [activeQueryResult, tableFilter]);

  const handleExportCsv = () => {
    if (!filteredRecords.length || !columns.length) return;
    const escapeCsv = (val) => {
      const str = Array.isArray(val) ? val.join('; ') : String(val ?? '');
      return `"${str.replace(/"/g, '""')}"`;
    };
    const header = columns.map(escapeCsv).join(',');
    const body = filteredRecords.map((r) => columns.map((c) => escapeCsv(r[c])).join(','));
    const blob = new Blob([[header, ...body].join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `audit-lpse-query-${activeQueryResult.id || 'result'}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleRowClick = (row) => {
    if (row.kode_rup && onSelectTender) {
      onSelectTender(row.kode_rup);
      return;
    }
    const candidate =
      row.nama_perusahaan ||
      row.puppet_bidder ||
      row.peserta_pendamping ||
      row.pemenang_utama ||
      row.pejabat_pengadaan ||
      row.aktor_pengendali ||
      row.penyedia_1;
    if (candidate && onFocusEntity) {
      onFocusEntity(candidate);
    }
  };

  return (
    <>
      <section className="bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col min-w-0">
        {/* Header + 4-Member Tabs */}
        <div className="border-b border-slate-200 bg-slate-50/90 px-3 pt-2.5 shrink-0">
          <div className="flex flex-wrap items-center justify-between gap-1.5 mb-2 px-0.5">
            <div className="flex items-center gap-1.5 min-w-0">
              <Users className="h-4 w-4 text-blue-600 shrink-0" />
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-700 truncate">
                Modul Investigasi (12 Kueri Relasi)
              </h2>
            </div>
            <div className="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                onClick={() => setOverviewOpen(true)}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold border border-blue-200 bg-blue-50 text-blue-800 hover:bg-blue-100 transition-colors"
                title="Tampilkan ringkasan seluruh 12 pertanyaan bisnis & pola relasi untuk presentasi"
              >
                <BookOpen className="h-3.5 w-3.5 text-blue-600" />
                <span>12 Pertanyaan</span>
              </button>
              <button
                type="button"
                onClick={() => setSandboxOpen((prev) => !prev)}
                className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-colors ${
                  sandboxOpen
                    ? 'bg-slate-900 text-white border-slate-900 shadow-sm'
                    : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
                }`}
              >
                <Terminal className="h-3.5 w-3.5 text-emerald-500" />
                <span>Live Cypher</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-1">
            {TEAM_TABS.map((tab) => {
              const isActive = tab.id === activeTab && !sandboxOpen;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    setSandboxOpen(false);
                    setActiveTab(tab.id);
                  }}
                  className={`px-2 py-1.5 rounded-t-lg text-left border-t border-x transition-all min-w-0 ${
                    isActive
                      ? 'bg-white border-slate-200 text-slate-900 shadow-[0_2px_0_0_#fff] border-t-2 border-t-blue-600'
                      : 'bg-slate-100/70 border-transparent text-slate-600 hover:text-slate-900 hover:bg-slate-200/60'
                  }`}
                >
                  <div className="text-[11px] font-bold leading-tight truncate">{tab.short}</div>
                  <div className="text-[10px] text-slate-500 truncate">{tab.subtitle}</div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Queries + Results Area */}
        <div className="p-3.5 space-y-3 min-w-0">
          {errorMsg && (
            <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-2.5 flex items-start gap-2 text-xs">
              <AlertCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
              <span className="break-words">{errorMsg}</span>
            </div>
          )}

          {statusMsg && (
            <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg p-2.5 flex items-start justify-between gap-2 text-xs">
              <div className="flex items-start gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                <span className="break-words">{statusMsg}</span>
              </div>
              <button
                type="button"
                onClick={() => setStatusMsg('')}
                className="text-emerald-700 hover:underline text-[11px] font-medium shrink-0"
              >
                Tutup
              </button>
            </div>
          )}

          {/* Standalone Live Cypher Sandbox Drawer */}
          {sandboxOpen ? (
            <div className="border border-slate-700 rounded-xl bg-slate-900 text-slate-100 p-3.5 space-y-2.5 shadow-inner">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="text-xs font-bold text-white flex items-center gap-1.5">
                    <Terminal className="h-3.5 w-3.5 text-emerald-400" />
                    Live Read-Only Cypher Editor (Evaluasi Demo)
                  </h3>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    Pilih preset atau edit Cypher langsung. Operasi tulis diblokir otomatis.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {SANDBOX_PRESETS.map((preset) => (
                  <button
                    key={preset.label}
                    type="button"
                    onClick={() => setSandboxCypher(preset.cypher)}
                    className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-[10px] font-medium text-blue-300 transition-colors"
                  >
                    + {preset.label}
                  </button>
                ))}
              </div>

              <textarea
                value={sandboxCypher}
                onChange={(e) => setSandboxCypher(e.target.value)}
                rows={5}
                spellCheck={false}
                className="cypher-editor w-full rounded-lg bg-slate-950 border border-slate-700 p-2.5 text-xs text-emerald-300 focus:outline-none focus:border-blue-500"
              />
              <div className="flex items-center justify-end gap-2">
                <button
                  type="button"
                  disabled={runningId === 'live'}
                  onClick={() => handleRunLiveCypher(sandboxCypher, {}, 'Hasil Live Cypher Sandbox')}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5 fill-current" />
                  {runningId === 'live' ? 'Menjalankan...' : 'Jalankan Cypher Live'}
                </button>
              </div>
            </div>
          ) : (
            /* 2 Vital Query Cards for the selected Team Member */
            <div className="space-y-3">
              {currentTab.queryIds.map((qid) => {
                const q = queriesMeta[qid];
                if (!q) return null;
                const isExpanded = !!expandedCypher[qid];
                const isSelectedResult = activeQueryResult?.id === qid;
                const qParams = paramValues[qid] || {};

                return (
                  <div
                    key={qid}
                    className={`border rounded-xl p-3.5 transition-all ${
                      isSelectedResult
                        ? 'border-blue-500 bg-white ring-2 ring-blue-500/20 shadow-sm'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    {/* Title + Reasoning Badge */}
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-1 min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {q.reasoning_type && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-indigo-50 border border-indigo-200 text-indigo-800 text-[10px] font-semibold">
                              <Sparkles className="h-2.5 w-2.5 text-indigo-600" />
                              {q.reasoning_type}
                            </span>
                          )}
                          {q.is_write && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-amber-50 border border-amber-300 text-amber-800 text-[10px] font-bold">
                              Auto-Write MERGE
                            </span>
                          )}
                          {isSelectedResult && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-100 border border-emerald-200 text-emerald-800 text-[10px] font-bold">
                              <CheckCircle2 className="h-3 w-3" />
                              {activeQueryResult.row_count} temuan
                            </span>
                          )}
                        </div>
                        <h3 className="text-xs font-bold text-slate-900 leading-snug">{q.title}</h3>
                      </div>
                    </div>

                    {/* Highlighted Business & Relationship Question Callout */}
                    <div className="mt-2 bg-gradient-to-r from-blue-50/90 to-slate-50 border border-blue-200/80 border-l-4 border-l-blue-600 rounded-r-lg px-3 py-2">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-blue-800 mb-0.5">
                        Pertanyaan Bisnis &amp; Fokus Relasi
                      </p>
                      <p className="text-[12px] font-medium text-slate-800 leading-relaxed">
                        {q.business_question}
                      </p>
                    </div>

                    {/* Explicit Cypher Relationship Path Pattern */}
                    {q.relationship_pattern && (
                      <div className="mt-2 bg-slate-900 text-slate-100 rounded-lg px-2.5 py-1.5 border border-slate-800">
                        <div className="flex items-center gap-1.5 text-[10px] font-semibold text-amber-300 mb-0.5">
                          <GitFork className="h-3 w-3 shrink-0" />
                          <span>Pola Jalur Relasi Graf:</span>
                        </div>
                        <p className="font-mono text-[10px] text-emerald-300 break-words leading-relaxed">
                          {q.relationship_pattern}
                        </p>
                      </div>
                    )}

                    {/* Interactive Parameters */}
                    {Object.keys(qParams).length > 0 && (
                      <div className="mt-2 flex flex-wrap items-center gap-2 bg-slate-50 border border-slate-200/90 rounded-lg px-2.5 py-1.5">
                        {Object.entries(qParams).map(([pKey, pVal]) => (
                          <label key={pKey} className="flex items-center gap-1.5 text-[11px] text-slate-700">
                            <span className="font-mono text-slate-500">{pKey}:</span>
                            {pKey === 'kategori' ? (
                              <select
                                value={pVal}
                                onChange={(e) =>
                                  setParamValues((prev) => ({
                                    ...prev,
                                    [qid]: { ...prev[qid], [pKey]: e.target.value },
                                  }))
                                }
                                className="border border-slate-300 rounded px-1.5 py-0.5 text-[11px] bg-white focus:outline-none focus:border-blue-500"
                              >
                                <option value="">Semua Kategori</option>
                                <option value="Pekerjaan Konstruksi">Pekerjaan Konstruksi</option>
                                <option value="Pengadaan IT">Pengadaan IT</option>
                              </select>
                            ) : (
                              <input
                                type="number"
                                step={typeof pVal === 'number' && !Number.isInteger(pVal) ? '0.1' : '1'}
                                value={pVal}
                                onChange={(e) =>
                                  setParamValues((prev) => ({
                                    ...prev,
                                    [qid]: {
                                      ...prev[qid],
                                      [pKey]: e.target.value === '' ? '' : Number(e.target.value),
                                    },
                                  }))
                                }
                                className="w-20 border border-slate-300 rounded px-1.5 py-0.5 text-[11px] font-mono bg-white focus:outline-none focus:border-blue-500"
                              />
                            )}
                          </label>
                        ))}
                      </div>
                    )}

                    {/* Action Buttons */}
                    <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedCypher((prev) => ({ ...prev, [qid]: !prev[qid] }))
                        }
                        className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-600 hover:text-blue-700 transition-colors"
                      >
                        <Code2 className="h-3.5 w-3.5" />
                        <span>{isExpanded ? 'Tutup Editor Cypher' : 'Inspect / Edit Cypher Live'}</span>
                      </button>

                      <div className="flex items-center gap-1.5">
                        {q.is_write && (
                          <button
                            type="button"
                            disabled={runningId === `reset-${qid}` || runningId === qid}
                            onClick={() => handleResetQuery(qid)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[11px] font-semibold transition-colors disabled:opacity-50"
                            title="Hapus node/relasi yang dibuat oleh kueri ini (rollback)"
                          >
                            <Trash2 className="h-3 w-3" />
                            <span>{runningId === `reset-${qid}` ? 'Menghapus...' : 'Hapus Relasi'}</span>
                          </button>
                        )}
                        <button
                          type="button"
                          disabled={runningId === qid}
                          onClick={() => handleRunQuery(qid)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-white text-[11px] font-semibold transition-colors shadow-sm disabled:opacity-50 ${
                            q.is_write
                              ? 'bg-amber-600 hover:bg-amber-700'
                              : 'bg-slate-900 hover:bg-blue-700'
                          }`}
                        >
                          <Play className="h-3 w-3 fill-current" />
                          <span>
                            {runningId === qid
                              ? 'Memproses...'
                              : q.is_write
                              ? 'Jalankan & Buat Relasi'
                              : 'Run & Highlight Graph'}
                          </span>
                        </button>
                      </div>
                    </div>

                    {/* Expandable Live Cypher Box */}
                    {isExpanded && (
                      <div className="mt-2.5 bg-slate-900 rounded-lg p-2.5 space-y-2 border border-slate-700">
                        {q.is_write && (
                          <p className="text-[10px] text-amber-300 bg-amber-950/60 border border-amber-700/60 rounded px-2 py-1">
                            Sandbox edit live hanya mendukung kueri read-only; gunakan tombol <strong>Jalankan &amp; Buat Relasi</strong> untuk mengeksekusi MERGE ke Neo4j.
                          </p>
                        )}
                        <textarea
                          value={cypherDrafts[qid] ?? q.cypher}
                          onChange={(e) =>
                            setCypherDrafts((prev) => ({ ...prev, [qid]: e.target.value }))
                          }
                          rows={6}
                          spellCheck={false}
                          className="cypher-editor w-full rounded bg-slate-950 border border-slate-700 p-2 text-[11px] text-emerald-300 focus:outline-none focus:border-blue-500"
                        />
                        <div className="flex items-center justify-between gap-2">
                          <button
                            type="button"
                            onClick={() =>
                              setCypherDrafts((prev) => ({ ...prev, [qid]: q.cypher }))
                            }
                            className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-white"
                          >
                            <RotateCcw className="h-3 w-3" />
                            <span>Reset Asli</span>
                          </button>
                          {!q.is_write && (
                            <button
                              type="button"
                              disabled={runningId === 'live'}
                              onClick={() =>
                                handleRunLiveCypher(
                                  cypherDrafts[qid] ?? q.cypher,
                                  qParams,
                                  `${q.title} (Live Edit)`
                                )
                              }
                              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold"
                            >
                              <Play className="h-3 w-3 fill-current" />
                              <span>Jalankan Cypher Editan</span>
                            </button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Query Results Data Table */}
          {activeQueryResult ? (
            <div className="border border-slate-200 rounded-xl overflow-hidden bg-white shadow-sm min-w-0">
              <div className="px-3 py-2 bg-slate-100/90 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-xs font-bold text-slate-800 truncate">
                    {activeQueryResult.title}
                  </p>
                  <p className="text-[10px] text-slate-500 truncate">
                    <span className="font-semibold text-slate-700">{filteredRecords.length}</span>
                    {tableFilter ? ` / ${activeQueryResult.row_count}` : ''} baris &bull; Klik baris untuk sorot graf
                  </p>
                </div>

                <div className="flex items-center gap-1.5">
                  <div className="flex items-center gap-1 bg-white border border-slate-300 rounded-md px-2 py-0.5">
                    <Search className="h-3 w-3 text-slate-400" />
                    <input
                      type="text"
                      value={tableFilter}
                      onChange={(e) => setTableFilter(e.target.value)}
                      placeholder="Filter tabel..."
                      className="text-[11px] w-24 sm:w-28 focus:outline-none"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={handleExportCsv}
                    disabled={!filteredRecords.length}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white border border-slate-300 hover:bg-slate-50 text-[10px] font-semibold text-slate-700 disabled:opacity-40"
                    title="Unduh hasil tabel sebagai CSV"
                  >
                    <Download className="h-3 w-3" />
                    <span>CSV</span>
                  </button>
                </div>
              </div>

              {filteredRecords.length === 0 ? (
                <div className="p-5 text-center text-xs text-slate-500">
                  Tidak ada data yang cocok dengan filter atau parameter saat ini.
                </div>
              ) : (
                <div className="w-full overflow-x-auto overflow-y-auto max-h-[420px]">
                  <table className="w-full text-[11px] text-left border-collapse">
                    <thead className="bg-slate-50 sticky top-0 border-b border-slate-200 z-10 shadow-[0_1px_0_0_#e2e8f0]">
                      <tr>
                        {columns.map((col) => (
                          <th
                            key={col}
                            className={`px-2.5 py-2 font-semibold text-slate-600 uppercase tracking-wider whitespace-nowrap text-[10px] ${
                              isCurrencyColumn(col) ? 'text-right' : ''
                            }`}
                          >
                            {col.replace(/_/g, ' ')}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 bg-white">
                      {filteredRecords.map((row, idx) => (
                        <tr
                          key={idx}
                          onClick={() => handleRowClick(row)}
                          className="odd:bg-white even:bg-slate-50/50 hover:bg-blue-50/70 transition-colors cursor-pointer"
                        >
                          {columns.map((col) => {
                            const rawVal = row[col];
                            const formatted = formatCellValue(col, rawVal);

                            if (col === 'kode_rup' && typeof rawVal === 'string') {
                              return (
                                <td key={col} className="px-2.5 py-2 whitespace-nowrap">
                                  <button
                                    type="button"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      onSelectTender && onSelectTender(rawVal);
                                    }}
                                    className="px-1.5 py-0.5 rounded bg-blue-50 border border-blue-200 font-mono font-semibold text-blue-700 hover:bg-blue-100 transition-colors"
                                    title="Klik untuk inspeksi ego-network tender ini"
                                  >
                                    {rawVal}
                                  </button>
                                </td>
                              );
                            }

                            if (col === 'kategori_risiko') {
                              return (
                                <td key={col} className="px-2.5 py-2 whitespace-nowrap">
                                  <span
                                    className={`px-2 py-0.5 rounded border text-[10px] font-bold ${
                                      RISK_BADGE[rawVal] || 'bg-slate-100 text-slate-700'
                                    }`}
                                  >
                                    {rawVal}
                                  </span>
                                </td>
                              );
                            }

                            if (col === 'fraud_risk_score') {
                              const score = Number(rawVal);
                              const barColor =
                                score >= 70
                                  ? 'bg-rose-600'
                                  : score >= 45
                                  ? 'bg-amber-500'
                                  : 'bg-emerald-500';
                              return (
                                <td key={col} className="px-2.5 py-2 whitespace-nowrap">
                                  <div className="flex items-center gap-2">
                                    <span className="font-mono font-bold text-slate-900 w-6">
                                      {score}
                                    </span>
                                    <div className="w-14 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                                      <div
                                        className={`h-full ${barColor}`}
                                        style={{ width: `${Math.min(100, score)}%` }}
                                      />
                                    </div>
                                  </div>
                                </td>
                              );
                            }

                            if (Array.isArray(formatted)) {
                              return (
                                <td key={col} className="px-2.5 py-2 min-w-[210px]">
                                  <div className="flex flex-col gap-1">
                                    {formatted.map((item, i) => (
                                      <span
                                        key={i}
                                        className="inline-block px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-800 text-[10px] font-mono leading-snug"
                                      >
                                        {String(item)}
                                      </span>
                                    ))}
                                  </div>
                                </td>
                              );
                            }

                            return (
                              <td
                                key={col}
                                className={`px-2.5 py-2 text-slate-800 whitespace-nowrap max-w-[260px] truncate ${
                                  isCurrencyColumn(col) ? 'text-right font-mono font-medium' : ''
                                }`}
                                title={String(formatted)}
                              >
                                {formatted}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ) : (
            <div className="border border-dashed border-slate-300 rounded-xl p-5 text-center text-xs text-slate-500 bg-slate-50/50">
              Klik <strong className="text-slate-700">Run &amp; Highlight Graph</strong> pada salah satu kueri di atas, atau klik{' '}
              <button
                type="button"
                onClick={() => setOverviewOpen(true)}
                className="text-blue-600 font-semibold hover:underline"
              >
                12 Pertanyaan
              </button>{' '}
              untuk melihat seluruh daftar pertanyaan bisnis berbasis relasi.
            </div>
          )}
        </div>
      </section>

      {/* Modal Matriks 12 Pertanyaan Bisnis & Fokus Relasi (Presentation Overview) */}
      {overviewOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-5xl max-h-[88vh] flex flex-col overflow-hidden">
            <div className="px-5 py-4 bg-slate-900 text-white flex items-center justify-between gap-3 shrink-0">
              <div>
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <BookOpen className="h-4 w-4 text-blue-400" />
                  Matriks 12 Pertanyaan Bisnis &amp; Penalaran Relasi Graf (3 Soal per Anggota)
                </h3>
                <p className="text-xs text-slate-300 mt-0.5">
                  Setiap pertanyaan menekankan penelusuran rantai relasi multi-hop, pola graf, dan algoritma graf — bukan sekadar agregasi.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOverviewOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
                aria-label="Tutup ringkasan pertanyaan"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="p-5 overflow-y-auto grid grid-cols-1 md:grid-cols-2 gap-3.5 bg-slate-50">
              {Object.values(queriesMeta).map((q) => (
                <div
                  key={q.id}
                  className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-col justify-between gap-3"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="px-2 py-0.5 rounded bg-slate-900 text-white text-[10px] font-bold">
                        {q.module}
                      </span>
                      {q.reasoning_type && (
                        <span className="px-2 py-0.5 rounded bg-indigo-50 border border-indigo-200 text-indigo-800 text-[10px] font-semibold">
                          {q.reasoning_type}
                        </span>
                      )}
                    </div>

                    <h4 className="text-xs font-bold text-slate-900">{q.title}</h4>

                    <div className="bg-blue-50/80 border-l-4 border-l-blue-600 rounded-r-lg px-3 py-2">
                      <p className="text-xs font-medium text-slate-800 leading-relaxed">
                        {q.business_question}
                      </p>
                    </div>

                    {q.relationship_focus && (
                      <p className="text-[11px] text-slate-600 leading-relaxed">
                        <strong className="text-slate-800">Fokus Relasi:</strong> {q.relationship_focus}
                      </p>
                    )}

                    {q.relationship_pattern && (
                      <div className="bg-slate-900 text-emerald-300 rounded-lg px-2.5 py-1.5 font-mono text-[10px] break-words">
                        {q.relationship_pattern}
                      </div>
                    )}
                  </div>

                  <div className="flex justify-end pt-1 border-t border-slate-100">
                    <button
                      type="button"
                      onClick={() => handleJumpAndRun(q.id)}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-white text-[11px] font-semibold transition-colors ${
                        q.is_write ? 'bg-amber-600 hover:bg-amber-700' : 'bg-blue-600 hover:bg-blue-700'
                      }`}
                    >
                      <Play className="h-3 w-3 fill-current" />
                      <span>
                        {q.is_write
                          ? `Buat Relasi & Sorot Graf (Q${q.id})`
                          : `Jalankan & Sorot Graf (Q${q.id})`}
                      </span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
