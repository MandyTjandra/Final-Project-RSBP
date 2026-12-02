import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Code2,
  Play,
  RotateCcw,
  Terminal,
  Users,
} from 'lucide-react';
import { api } from '../api';
import { formatCellValue } from '../utils/formatters';

const TEAM_TABS = [
  {
    id: 1,
    short: 'Anggota 1',
    subtitle: 'Cover Bidding',
    queryIds: [1, 2],
  },
  {
    id: 2,
    short: 'Anggota 2',
    subtitle: 'Bid Rotation',
    queryIds: [3, 4],
  },
  {
    id: 3,
    short: 'Anggota 3',
    subtitle: 'Conflict & Subkon',
    queryIds: [5, 6],
  },
  {
    id: 4,
    short: 'Anggota 4',
    subtitle: 'Risk & Clean Vendors',
    queryIds: [7, 8],
  },
];

const RISK_BADGE = {
  KRITIS: 'bg-rose-100 text-rose-800 border-rose-300',
  TINGGI: 'bg-amber-100 text-amber-800 border-amber-300',
  SEDANG: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  RENDAH: 'bg-emerald-100 text-emerald-800 border-emerald-300',
};

export default function AuditModules({ onGraphResult, onSelectTender }) {
  const [activeTab, setActiveTab] = useState(1);
  const [queriesMeta, setQueriesMeta] = useState({});
  const [paramValues, setParamValues] = useState({});
  const [cypherDrafts, setCypherDrafts] = useState({});
  const [expandedCypher, setExpandedCypher] = useState({});
  const [activeQueryResult, setActiveQueryResult] = useState(null);
  const [runningId, setRunningId] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  // Standalone Live Cypher Drawer
  const [sandboxOpen, setSandboxOpen] = useState(false);
  const [sandboxCypher, setSandboxCypher] = useState(
    `MATCH (p:PejabatPengadaan)-[:BERTANGGUNG_JAWAB_ATAS]->(t:PaketTender)<-[:MEMENANGKAN]-(v:Penyedia)\nRETURN t.kode_rup AS kode_rup, t.nama_paket AS nama_paket, p.nama AS ppk, v.nama_perusahaan AS pemenang, t.nilai_hps AS nilai_hps\nLIMIT 15`
  );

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
    try {
      const params = paramValues[queryId] || {};
      const result = await api.runVitalQuery(queryId, params);
      setActiveQueryResult(result);
      if (result.graph && onGraphResult) {
        onGraphResult(result.graph, result.title);
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunningId(null);
    }
  };

  const handleRunLiveCypher = async (cypherText, params = {}, label = 'Live Cypher Sandbox') => {
    setRunningId('live');
    setErrorMsg('');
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

  return (
    <section className="bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col overflow-hidden h-full min-h-[540px]">
      {/* 4-Member Investigation Tabs */}
      <div className="border-b border-slate-200 bg-slate-50/80 px-3 pt-2.5">
        <div className="flex items-center justify-between gap-2 mb-2 px-1">
          <div className="flex items-center gap-1.5">
            <Users className="h-4 w-4 text-slate-700" />
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Modul Investigasi Tim (8 Kueri Vital)
            </h2>
          </div>
          <button
            type="button"
            onClick={() => setSandboxOpen((prev) => !prev)}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-semibold border transition-colors ${
              sandboxOpen
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
            }`}
          >
            <Terminal className="h-3.5 w-3.5" />
            Live Cypher Sandbox
          </button>
        </div>

        <div className="grid grid-cols-4 gap-1">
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
                className={`px-2 py-2 rounded-t-lg text-left border-t border-x transition-colors ${
                  isActive
                    ? 'bg-white border-slate-200 text-slate-900 shadow-[0_1px_0_0_#fff]'
                    : 'bg-slate-100/60 border-transparent text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                <div className="text-[11px] font-bold leading-tight">{tab.short}</div>
                <div className="text-[10px] text-slate-500 truncate">{tab.subtitle}</div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Scrollable Queries + Results Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {errorMsg && (
          <div className="bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 flex items-start gap-2 text-xs">
            <AlertCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Standalone Live Cypher Sandbox Drawer */}
        {sandboxOpen ? (
          <div className="border border-slate-300 rounded-lg bg-slate-900 text-slate-100 p-3.5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-white flex items-center gap-1.5">
                  <Terminal className="h-3.5 w-3.5 text-emerald-400" />
                  Live Read-Only Cypher Editor (Evaluasi Demo)
                </h3>
                <p className="text-[11px] text-slate-400">
                  Operasi tulis (CREATE/DELETE/SET/MERGE) diblokir otomatis oleh guard backend.
                </p>
              </div>
            </div>
            <textarea
              value={sandboxCypher}
              onChange={(e) => setSandboxCypher(e.target.value)}
              rows={6}
              spellCheck={false}
              className="cypher-editor w-full rounded-md bg-slate-950 border border-slate-700 p-2.5 text-xs text-emerald-300 focus:outline-none focus:border-blue-500"
            />
            <div className="flex items-center justify-end gap-2">
              <button
                type="button"
                disabled={runningId === 'live'}
                onClick={() => handleRunLiveCypher(sandboxCypher, {}, 'Hasil Live Cypher Sandbox')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" />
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
              const qParams = paramValues[qid] || {};

              return (
                <div
                  key={qid}
                  className={`border rounded-lg p-3.5 transition-colors ${
                    activeQueryResult?.id === qid
                      ? 'border-blue-400 bg-blue-50/20'
                      : 'border-slate-200 bg-white'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-xs font-bold text-slate-900">{q.title}</h3>
                      <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">
                        {q.business_question}
                      </p>
                    </div>
                  </div>

                  {/* Interactive Parameters */}
                  {Object.keys(qParams).length > 0 && (
                    <div className="mt-2.5 flex flex-wrap items-center gap-2 bg-slate-50 border border-slate-200 rounded-md px-2.5 py-2">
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
                              className="border border-slate-300 rounded px-1.5 py-0.5 text-[11px] bg-white"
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
                              className="w-20 border border-slate-300 rounded px-1.5 py-0.5 text-[11px] font-mono bg-white"
                            />
                          )}
                        </label>
                      ))}
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedCypher((prev) => ({ ...prev, [qid]: !prev[qid] }))
                      }
                      className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-600 hover:text-slate-900"
                    >
                      <Code2 className="h-3.5 w-3.5" />
                      {isExpanded ? 'Sembunyikan Cypher' : 'Inspect / Edit Cypher Live'}
                    </button>

                    <button
                      type="button"
                      disabled={runningId === qid}
                      onClick={() => handleRunQuery(qid)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors disabled:opacity-50"
                    >
                      <Play className="h-3 w-3 fill-current" />
                      {runningId === qid ? 'Memproses...' : 'Run Query & Highlight Graph'}
                    </button>
                  </div>

                  {/* Expandable Live Cypher Box */}
                  {isExpanded && (
                    <div className="mt-3 bg-slate-900 rounded-lg p-3 space-y-2">
                      <textarea
                        value={cypherDrafts[qid] ?? q.cypher}
                        onChange={(e) =>
                          setCypherDrafts((prev) => ({ ...prev, [qid]: e.target.value }))
                        }
                        rows={7}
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
                          Reset Asli
                        </button>
                        <button
                          type="button"
                          disabled={runningId === 'live'}
                          onClick={() =>
                            handleRunLiveCypher(
                              cypherDrafts[qid] ?? q.cypher,
                              qParams,
                              `${q.title} (Edited Live)`
                            )
                          }
                          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold"
                        >
                          <Play className="h-3 w-3" />
                          Jalankan Cypher Editan
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Query Results Data Table */}
        {activeQueryResult && (
          <div className="border border-slate-200 rounded-lg overflow-hidden">
            <div className="px-3.5 py-2.5 bg-slate-100 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs font-bold text-slate-800 truncate">
                  {activeQueryResult.title}
                </p>
                <p className="text-[11px] text-slate-500">
                  {activeQueryResult.row_count} baris hasil &bull; Engine:{' '}
                  <span className="font-mono text-slate-700">{activeQueryResult.engine}</span>
                </p>
              </div>
            </div>

            {activeQueryResult.records.length === 0 ? (
              <div className="p-5 text-center text-xs text-slate-500">
                Tidak ada data yang cocok dengan parameter saat ini.
              </div>
            ) : (
              <div className="overflow-x-auto max-h-[340px]">
                <table className="w-full text-[11px] text-left border-collapse">
                  <thead className="bg-slate-50 sticky top-0 border-b border-slate-200 z-10">
                    <tr>
                      {columns.map((col) => (
                        <th
                          key={col}
                          className="px-3 py-2 font-semibold text-slate-600 uppercase tracking-wider whitespace-nowrap"
                        >
                          {col.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 bg-white">
                    {activeQueryResult.records.map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/90">
                        {columns.map((col) => {
                          const rawVal = row[col];
                          const formatted = formatCellValue(col, rawVal);

                          if (col === 'kode_rup' && typeof rawVal === 'string') {
                            return (
                              <td key={col} className="px-3 py-2 whitespace-nowrap">
                                <button
                                  type="button"
                                  onClick={() => onSelectTender && onSelectTender(rawVal)}
                                  className="font-mono font-semibold text-blue-600 hover:underline"
                                  title="Klik untuk inspeksi ego-network tender ini"
                                >
                                  {rawVal}
                                </button>
                              </td>
                            );
                          }

                          if (col === 'kategori_risiko') {
                            return (
                              <td key={col} className="px-3 py-2 whitespace-nowrap">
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
                              <td key={col} className="px-3 py-2 whitespace-nowrap">
                                <div className="flex items-center gap-2">
                                  <span className="font-mono font-bold text-slate-900 w-6">
                                    {score}
                                  </span>
                                  <div className="w-16 h-1.5 bg-slate-200 rounded-full overflow-hidden">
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
                              <td key={col} className="px-3 py-2 min-w-[180px]">
                                <div className="flex flex-wrap gap-1">
                                  {formatted.map((item, i) => (
                                    <span
                                      key={i}
                                      className="inline-block px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-700 text-[10px]"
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
                              className="px-3 py-2 text-slate-800 whitespace-nowrap max-w-[260px] truncate"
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
        )}
      </div>
    </section>
  );
}
