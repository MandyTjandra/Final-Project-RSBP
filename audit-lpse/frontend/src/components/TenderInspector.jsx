import React, { useMemo } from 'react';
import {
  AlertOctagon,
  ArrowRight,
  Building2,
  CheckCircle2,
  ExternalLink,
  FileText,
  Layers,
  MapPin,
  Network,
  Trophy,
  UserCheck,
  X,
} from 'lucide-react';
import { formatIDR } from '../utils/formatters';

const LABEL_BADGE_STYLES = {
  InstansiPemerintah: 'bg-indigo-50 text-indigo-900 border-indigo-200',
  PaketTender: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  Penyedia: 'bg-blue-50 text-blue-800 border-blue-200',
  KontraktorKonstruksi: 'bg-sky-50 text-sky-800 border-sky-200',
  PenyediaIT: 'bg-cyan-50 text-cyan-800 border-cyan-200',
  Direktur: 'bg-amber-50 text-amber-800 border-amber-200',
  Komisaris: 'bg-orange-50 text-orange-800 border-orange-200',
  PejabatPengadaan: 'bg-rose-50 text-rose-800 border-rose-200',
  AlamatKantor: 'bg-purple-50 text-purple-800 border-purple-200',
  RekomendasiVendor: 'bg-green-50 text-green-800 border-green-200',
};

function getNodeIcon(labels = []) {
  if (labels.includes('RekomendasiVendor')) return CheckCircle2;
  if (labels.includes('PaketTender')) return FileText;
  if (labels.includes('InstansiPemerintah')) return Building2;
  if (labels.includes('Penyedia')) return Building2;
  if (labels.includes('AlamatKantor')) return MapPin;
  if (labels.includes('Individu')) return UserCheck;
  return Layers;
}

export default function TenderInspector({
  selectedNode,
  fullGraph,
  tenderDetail,
  loadingTender,
  onClose,
  onSelectNode,
  onInspectTender,
}) {
  const connectedNeighbors = useMemo(() => {
    if (!selectedNode || !fullGraph?.links || !fullGraph?.nodes) return [];
    const nodeMap = new Map(fullGraph.nodes.map((n) => [n.id, n]));
    const items = [];
    for (const l of fullGraph.links) {
      const s = typeof l.source === 'object' ? l.source.id : l.source;
      const t = typeof l.target === 'object' ? l.target.id : l.target;
      if (s === selectedNode.id && nodeMap.has(t)) {
        items.push({
          link: l,
          direction: 'out',
          node: nodeMap.get(t),
        });
      } else if (t === selectedNode.id && nodeMap.has(s)) {
        items.push({
          link: l,
          direction: 'in',
          node: nodeMap.get(s),
        });
      }
    }
    return items;
  }, [selectedNode, fullGraph]);

  if (!selectedNode && !tenderDetail) return null;

  const nodeLabels = selectedNode?.labels || [];
  const nodeProps = selectedNode?.properties || {};
  const Icon = getNodeIcon(nodeLabels);
  const kodeRup = nodeProps.kode_rup || tenderDetail?.tender?.kode_rup;

  return (
    <aside className="fixed inset-y-0 right-0 z-40 w-full max-w-md bg-white border-l border-slate-200 shadow-2xl flex flex-col">
      {/* Drawer Header */}
      <div className="px-5 py-4 bg-slate-900 text-white flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="h-9 w-9 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center shrink-0 mt-0.5">
            <Icon className="h-4 w-4 text-blue-400" />
          </div>
          <div className="min-w-0">
            <p className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
              Inspektor Node &amp; Penelusuran Graf
            </p>
            <h2 className="text-sm font-bold text-white truncate">
              {selectedNode?.name || tenderDetail?.tender?.nama_paket || 'Detail Entitas'}
            </h2>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          aria-label="Tutup inspektor"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Scrollable Body */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {/* 3-Tier Multi-Label Hierarchy */}
        {nodeLabels.length > 0 && (
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
              Hierarki Multi-Label Neo4j (3-Tier)
            </h3>
            <div className="flex flex-wrap items-center gap-1.5">
              {nodeLabels.map((lbl, idx) => (
                <React.Fragment key={lbl}>
                  <span
                    className={`text-xs font-mono font-medium px-2 py-0.5 rounded border ${
                      LABEL_BADGE_STYLES[lbl] || 'bg-slate-100 text-slate-700 border-slate-200'
                    }`}
                  >
                    :{lbl}
                  </span>
                  {idx < nodeLabels.length - 1 && (
                    <span className="text-slate-400 text-xs">&rarr;</span>
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>
        )}

        {/* Red Flag Diagnostics (when inspecting a Tender) */}
        {tenderDetail && (
          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Diagnostik Red-Flag Forensik
            </h3>
            {tenderDetail.red_flags && tenderDetail.red_flags.length > 0 ? (
              <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 space-y-2">
                {tenderDetail.red_flags.map((flag, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs text-rose-900">
                    <AlertOctagon className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                    <span>{flag}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 flex items-center gap-2 text-xs text-emerald-900">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                <span>Tidak ditemukan indikator afiliasi kolusif langsung pada paket tender ini.</span>
              </div>
            )}
          </div>
        )}

        {/* Node Properties Table */}
        {Object.keys(nodeProps).length > 0 && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Properti Node
              </h3>
              {kodeRup && !tenderDetail && (
                <button
                  type="button"
                  onClick={() => onInspectTender(kodeRup)}
                  className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-800"
                >
                  <ExternalLink className="h-3 w-3" />
                  Muat Ego-Network Tender
                </button>
              )}
            </div>
            <div className="border border-slate-200 rounded-lg overflow-hidden">
              <table className="w-full text-xs">
                <tbody className="divide-y divide-slate-200">
                  {Object.entries(nodeProps).map(([key, val]) => {
                    const isMoney =
                      key.includes('nilai') || key.includes('pagu') || key.includes('hps');
                    return (
                      <tr key={key} className="hover:bg-slate-50">
                        <td className="px-3 py-2 font-mono text-slate-600 bg-slate-50/60 w-2/5">
                          {key}
                        </td>
                        <td className="px-3 py-2 text-slate-900 font-medium break-words">
                          {isMoney && typeof val === 'number' ? formatIDR(val) : String(val)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Interactive 1-Hop Graph Traversal (walk neighbors directly!) */}
        {connectedNeighbors.length > 0 && (
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2 flex items-center gap-1.5">
              <Network className="h-3.5 w-3.5 text-blue-600" />
              Koneksi Graf Langsung ({connectedNeighbors.length})
            </h3>
            <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
              {connectedNeighbors.map(({ link, direction, node }) => (
                <button
                  key={`${link.id}-${node.id}`}
                  type="button"
                  onClick={() => onSelectNode && onSelectNode(node)}
                  className={`w-full text-left rounded-lg border px-3 py-2 text-xs transition-colors flex items-center justify-between gap-2 ${
                    link.suspicious
                      ? 'bg-rose-50/60 border-rose-200 hover:bg-rose-100/70'
                      : 'bg-slate-50/60 border-slate-200 hover:bg-blue-50/70'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`font-mono text-[10px] font-semibold ${
                          link.suspicious ? 'text-rose-700' : 'text-slate-600'
                        }`}
                      >
                        {direction === 'out' ? '→' : '←'} [:{link.type}]
                      </span>
                      {link.properties?.hubungan && (
                        <span className="text-[10px] text-rose-700 font-medium">
                          ({link.properties.hubungan})
                        </span>
                      )}
                      {link.properties?.persentase_kontrak && (
                        <span className="text-[10px] text-rose-700 font-medium">
                          ({link.properties.persentase_kontrak}%)
                        </span>
                      )}
                    </div>
                    <p className="font-semibold text-slate-900 truncate mt-0.5">{node.name}</p>
                    <p className="text-[10px] text-slate-500 font-mono truncate">
                      {node.primaryLabel}
                    </p>
                  </div>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Tender Bid Comparison */}
        {loadingTender && (
          <div className="text-xs text-slate-500 py-4 text-center">
            Memuat perbandingan penawaran &amp; ego-network tender...
          </div>
        )}

        {tenderDetail && tenderDetail.bids && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Perbandingan Penawaran ({tenderDetail.bids.length} Peserta)
              </h3>
              {tenderDetail.tender?.nilai_hps && (
                <span className="text-[11px] font-mono text-slate-600">
                  HPS: {formatIDR(tenderDetail.tender.nilai_hps)}
                </span>
              )}
            </div>
            <div className="space-y-2">
              {tenderDetail.bids.map((bid) => (
                <div
                  key={bid.id_penyedia}
                  className={`rounded-lg border p-3 text-xs ${
                    bid.is_winner
                      ? 'bg-emerald-50/70 border-emerald-300'
                      : 'bg-white border-slate-200'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-slate-900">{bid.nama_perusahaan}</span>
                        {bid.is_winner && (
                          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-emerald-600 text-white text-[10px] font-semibold">
                            <Trophy className="h-2.5 w-2.5" /> PEMENANG
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-slate-500 mt-0.5">
                        Berdiri {bid.tahun_berdiri} &bull; {bid.kualifikasi_usaha} &bull;{' '}
                        <span
                          className={
                            bid.tipe_gedung?.includes('Virtual') ||
                            bid.tipe_gedung?.includes('Ruko')
                              ? 'text-rose-600 font-medium'
                              : ''
                          }
                        >
                          {bid.tipe_gedung}
                        </span>
                      </p>
                    </div>
                    <div className="text-right shrink-0">
                      <p className="font-mono font-semibold text-slate-900">
                        {formatIDR(bid.nilai_penawaran)}
                      </p>
                      <p
                        className={`font-mono text-[11px] font-semibold ${
                          Math.abs(bid.selisih_hps_persen) < 2.0
                            ? 'text-rose-600'
                            : 'text-emerald-700'
                        }`}
                      >
                        {bid.selisih_hps_persen}% vs HPS
                      </p>
                    </div>
                  </div>
                  {bid.pengurus && bid.pengurus.length > 0 && (
                    <p className="text-[11px] text-slate-600 mt-1.5 pt-1.5 border-t border-slate-200/70">
                      Pengurus: <span className="font-medium">{bid.pengurus.join(', ')}</span>
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
