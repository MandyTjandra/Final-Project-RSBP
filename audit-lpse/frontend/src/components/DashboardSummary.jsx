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
    <header className="bg-white border-b border-slate-200/90 shadow-sm shrink-0">
      {/* Top Slate-Navy Header Bar */}
      <div className="bg-gradient-to-r from-slate-950 via-slate-900 to-slate-800 text-white px-4 lg:px-5 py-2.5 flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 shadow-inner flex items-center justify-center shrink-0">
            <ShieldAlert className="h-4 w-4 text-white" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="text-sm lg:text-base font-bold tracking-tight text-white">
                AuditLPSE
              </h1>
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-200 border border-blue-400/30">
                Forensic Graph Intelligence
              </span>
            </div>
            <p className="text-[11px] text-slate-400 truncate hidden sm:block">
              Deteksi Afiliasi Vendor &amp; Pola Kolusi Tender Pengadaan Publik &bull; Neo4j 3-Tier Knowledge Graph
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Quick Tender Ego-Network Selector */}
          <div className="flex items-center gap-1.5 bg-slate-800/90 border border-slate-700 rounded-lg px-2.5 py-1 hover:border-slate-500 transition-colors">
            <FileSearch className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
            <select
              aria-label="Inspeksi Paket Tender"
              value={selectedTenderCode || ''}
              onChange={(e) => {
                if (e.target.value) onSelectTender(e.target.value);
              }}
              className="bg-transparent text-xs text-slate-100 focus:outline-none max-w-[200px] lg:max-w-[240px] cursor-pointer"
            >
              <option value="" className="bg-slate-900 text-slate-300">
                Inspeksi Paket Tender...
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
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-700 transition-colors"
          >
            <GitBranch className="h-3.5 w-3.5 text-blue-400" />
            <span>Graf Penuh</span>
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center justify-center p-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors disabled:opacity-50"
            title="Refresh data dari Neo4j"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>

          {/* Neo4j Connection Status Badge */}
          <div
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-medium border ${
              connected
                ? 'bg-emerald-950/70 border-emerald-600/60 text-emerald-300'
                : 'bg-rose-950/70 border-rose-600/60 text-rose-300'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                connected ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
              }`}
            />
            <Database className="h-3 w-3" />
            <span>{connected ? 'Neo4j Terhubung' : 'Terputus'}</span>
            {connected && health?.neo4j && (
              <span className="text-[10px] text-emerald-300/90 font-mono hidden sm:inline">
                ({health.neo4j.nodes}N / {health.neo4j.relationships}R)
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Compact Sleek KPI Strip */}
      <div className="px-4 lg:px-5 py-2.5 bg-slate-50/90 grid grid-cols-2 lg:grid-cols-4 gap-2.5">
        <div className="bg-white border border-slate-200/90 border-l-4 border-l-emerald-500 rounded-lg px-3.5 py-2 flex items-center justify-between shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 truncate">
              Total Paket Diaudit
            </p>
            <p className="text-lg font-bold text-slate-900 leading-tight mt-0.5 tabular-nums">
              {stats?.total_tenders ?? '—'}{' '}
              <span className="text-[11px] font-medium text-slate-500">Paket</span>
            </p>
            <p className="text-[11px] text-slate-500 truncate">
              Pagu: <span className="font-semibold text-slate-700">{formatIDRCompact(stats?.total_budget_idr)}</span>
            </p>
          </div>
          <div className="h-8 w-8 rounded-lg bg-emerald-50 border border-emerald-200/80 flex items-center justify-center shrink-0">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 border-l-4 border-l-rose-500 rounded-lg px-3.5 py-2 flex items-center justify-between shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 truncate">
              Nilai Terindikasi (HPS)
            </p>
            <p className="text-lg font-bold text-rose-700 leading-tight mt-0.5 tabular-nums">
              {formatIDRCompact(stats?.flagged_value_idr)}
            </p>
            <p className="text-[11px] text-slate-500 truncate">
              <span className="font-semibold text-rose-700">{stats?.flagged_tenders_count ?? 0}</span> paket bermasalah
            </p>
          </div>
          <div className="h-8 w-8 rounded-lg bg-rose-50 border border-rose-200/80 flex items-center justify-center shrink-0">
            <AlertTriangle className="h-4 w-4 text-rose-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 border-l-4 border-l-amber-500 rounded-lg px-3.5 py-2 flex items-center justify-between shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 truncate">
              Klaster Kolusi (WCC)
            </p>
            <p className="text-lg font-bold text-amber-700 leading-tight mt-0.5 tabular-nums">
              {stats?.collusion_clusters ?? '—'}{' '}
              <span className="text-[11px] font-medium text-slate-500">Klaster</span>
            </p>
            <p className="text-[11px] text-slate-500 truncate" title={stats?.algorithm_engine}>
              {stats?.algorithm_engine || 'Graph Reasoner'}
            </p>
          </div>
          <div className="h-8 w-8 rounded-lg bg-amber-50 border border-amber-200/80 flex items-center justify-center shrink-0">
            <GitBranch className="h-4 w-4 text-amber-600" />
          </div>
        </div>

        <div className="bg-white border border-slate-200/90 border-l-4 border-l-blue-600 rounded-lg px-3.5 py-2 flex items-center justify-between shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500 truncate">
              Vendor Risiko Tinggi
            </p>
            <p className="text-lg font-bold text-slate-900 leading-tight mt-0.5 tabular-nums">
              {stats?.high_risk_vendors_count ?? '—'}{' '}
              <span className="text-[11px] font-medium text-slate-500">
                / {stats?.total_vendors ?? '—'} Vendor
              </span>
            </p>
            <p className="text-[11px] text-slate-500 truncate">
              Skor Komposit &ge; 45
            </p>
          </div>
          <div className="h-8 w-8 rounded-lg bg-blue-50 border border-blue-200/80 flex items-center justify-center shrink-0">
            <Activity className="h-4 w-4 text-blue-600" />
          </div>
        </div>
      </div>
    </header>
  );
}
