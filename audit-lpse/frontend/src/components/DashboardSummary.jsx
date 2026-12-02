import React from 'react';
import {
  Activity,
  AlertTriangle,
  Database,
  FileSearch,
  GitBranch,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import { formatIDRCompact } from '../utils/formatters';

export default function DashboardSummary({
  stats,
  health,
  tenders,
  selectedTenderCode,
  onSelectTender,
  onResetGraph,
  onRefresh,
  loading,
}) {
  const connected = health?.neo4j?.connected;

  return (
    <header className="bg-white border-b border-slate-200 shadow-sm">
      {/* Top Slate-Navy Header Bar */}
      <div className="bg-slate-900 text-white px-5 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-blue-600/20 border border-blue-400/40 flex items-center justify-center">
            <ShieldAlert className="h-5 w-5 text-blue-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-white">AuditLPSE</h1>
              <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                Forensic Graph Intelligence
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Deteksi Afiliasi Vendor &amp; Pola Kolusi Tender Pengadaan Publik — Neo4j 3-Tier Knowledge Graph
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Quick Tender Ego-Network Selector */}
          <div className="flex items-center gap-1.5 bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5">
            <FileSearch className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
            <select
              aria-label="Inspeksi Paket Tender"
              value={selectedTenderCode || ''}
              onChange={(e) => {
                if (e.target.value) onSelectTender(e.target.value);
              }}
              className="bg-transparent text-xs text-slate-100 focus:outline-none max-w-[240px] cursor-pointer"
            >
              <option value="" className="bg-slate-900 text-slate-300">
                Pilih Paket Tender (Ego-Network)...
              </option>
              {tenders.map((t) => (
                <option key={t.kode_rup} value={t.kode_rup} className="bg-slate-900 text-slate-100">
                  {t.kode_rup} — {t.nama_paket}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={onResetGraph}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
          >
            <GitBranch className="h-3.5 w-3.5 text-blue-400" />
            Graf Penuh
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors disabled:opacity-50"
            title="Refresh statistik dari Neo4j"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>

          {/* Neo4j Connection Status Badge */}
          <div
            className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium border ${
              connected
                ? 'bg-emerald-950/60 border-emerald-700/60 text-emerald-300'
                : 'bg-rose-950/60 border-rose-700/60 text-rose-300'
            }`}
          >
            <Database className="h-3.5 w-3.5" />
            <span>{connected ? 'Neo4j Terhubung' : 'Neo4j Terputus'}</span>
            {connected && health?.neo4j && (
              <span className="text-[11px] text-emerald-400/90 font-mono">
                ({health.neo4j.nodes}N / {health.neo4j.relationships}R)
              </span>
            )}
          </div>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="px-5 py-3 bg-slate-50/70 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Total Paket Diaudit
            </p>
            <p className="text-xl font-bold text-slate-900 mt-0.5">
              {stats?.total_tenders ?? '—'}{' '}
              <span className="text-xs font-normal text-slate-500">Paket Tender</span>
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Total Pagu: <span className="font-medium text-slate-700">{formatIDRCompact(stats?.total_budget_idr)}</span>
            </p>
          </div>
          <div className="h-10 w-10 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center justify-center">
            <ShieldCheck className="h-5 w-5 text-emerald-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Nilai Tender Terindikasi (HPS)
            </p>
            <p className="text-xl font-bold text-rose-700 mt-0.5">
              {formatIDRCompact(stats?.flagged_value_idr)}
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              {stats?.flagged_tenders_count ?? 0} paket berisiko kolusi / COI / subkon
            </p>
          </div>
          <div className="h-10 w-10 rounded-lg bg-rose-50 border border-rose-200 flex items-center justify-center">
            <AlertTriangle className="h-5 w-5 text-rose-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Klaster Kolusi (WCC &amp; Rotasi)
            </p>
            <p className="text-xl font-bold text-amber-700 mt-0.5">
              {stats?.collusion_clusters ?? '—'}{' '}
              <span className="text-xs font-normal text-slate-500">Klaster Aktif</span>
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5 truncate max-w-[200px]" title={stats?.algorithm_engine}>
              Engine: <span className="font-medium text-slate-700">{stats?.algorithm_engine || 'Graph Reasoner'}</span>
            </p>
          </div>
          <div className="h-10 w-10 rounded-lg bg-amber-50 border border-amber-200 flex items-center justify-center">
            <GitBranch className="h-5 w-5 text-amber-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Penyedia Risiko Tinggi
            </p>
            <p className="text-xl font-bold text-slate-900 mt-0.5">
              {stats?.high_risk_vendors_count ?? '—'}{' '}
              <span className="text-xs font-normal text-slate-500">
                / {stats?.total_vendors ?? '—'} Vendor
              </span>
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Skor Komposit &ge; 45 (Betweenness &amp; WCC)
            </p>
          </div>
          <div className="h-10 w-10 rounded-lg bg-blue-50 border border-blue-200 flex items-center justify-center">
            <Activity className="h-5 w-5 text-blue-600" />
          </div>
        </div>
      </div>
    </header>
  );
}
