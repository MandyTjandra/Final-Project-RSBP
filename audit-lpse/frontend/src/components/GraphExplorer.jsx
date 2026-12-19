import React, { useEffect, useMemo, useRef, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import {
  AlertTriangle,
  Eye,
  Info,
  Layers,
  Maximize2,
  Search,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { formatIDR } from '../utils/formatters';

const NODE_COLORS = {
  InstansiPemerintah: '#1e3a8a', // Navy
  PaketTender: '#059669',        // Emerald
  Penyedia: '#2563eb',           // Blue
  PejabatPengadaan: '#b45309',   // Dark Amber
  Direktur: '#d97706',           // Amber
  Komisaris: '#f59e0b',          // Light Amber
  Individu: '#d97706',           // Amber
  AlamatKantor: '#7c3aed',       // Purple
  RekomendasiVendor: '#16a34a',  // Green
};

const FILTER_CATEGORIES = [
  { key: 'InstansiPemerintah', label: 'Instansi', color: '#1e3a8a' },
  { key: 'PaketTender', label: 'Paket Tender', color: '#059669' },
  { key: 'Penyedia', label: 'Penyedia', color: '#2563eb' },
  { key: 'Individu', label: 'Individu / PPK', color: '#d97706' },
  { key: 'AlamatKantor', label: 'Alamat Kantor', color: '#7c3aed' },
  { key: 'RekomendasiVendor', label: 'Rekomendasi', color: '#16a34a' },
];

function getNodeCategory(node) {
  const labels = node.labels || [];
  if (labels.includes('RekomendasiVendor')) return 'RekomendasiVendor';
  if (labels.includes('InstansiPemerintah')) return 'InstansiPemerintah';
  if (labels.includes('PaketTender')) return 'PaketTender';
  if (labels.includes('Penyedia')) return 'Penyedia';
  if (labels.includes('Individu')) return 'Individu';
  if (labels.includes('AlamatKantor')) return 'AlamatKantor';
  return 'Other';
}

function getNodeColor(node) {
  const labels = node.labels || [];
  if (labels.includes('RekomendasiVendor')) return NODE_COLORS.RekomendasiVendor;
  if (labels.includes('InstansiPemerintah')) return NODE_COLORS.InstansiPemerintah;
  if (labels.includes('PaketTender')) return NODE_COLORS.PaketTender;
  if (labels.includes('Penyedia')) return NODE_COLORS.Penyedia;
  if (labels.includes('PejabatPengadaan')) return NODE_COLORS.PejabatPengadaan;
  if (labels.includes('Individu')) return NODE_COLORS.Individu;
  if (labels.includes('AlamatKantor')) return NODE_COLORS.AlamatKantor;
  return '#475569';
}

function getShortNodeLabel(node) {
  const props = node.properties || {};
  if (props.id_rekomendasi) return props.nama || props.id_rekomendasi;
  if (props.kode_rup) return props.kode_rup;
  if (props.nama_perusahaan) {
    return props.nama_perusahaan.length > 19
      ? props.nama_perusahaan.slice(0, 17) + '…'
      : props.nama_perusahaan;
  }
  if (props.nama_instansi) {
    return props.nama_instansi.length > 19
      ? props.nama_instansi.slice(0, 17) + '…'
      : props.nama_instansi;
  }
  if (props.nama) {
    return props.nama.length > 20 ? props.nama.slice(0, 18) + '…' : props.nama;
  }
  if (props.id_alamat) return `${props.id_alamat} (${props.kota || ''})`;
  return node.name || node.id;
}

export default function GraphExplorer({
  fullGraph,
  activeSubgraph,
  viewLabel,
  selectedNode,
  focusRequest,
  onSelectNode,
}) {
  const containerRef = useRef(null);
  const fgRef = useRef(null);
  const hasAutoFittedRef = useRef(false);

  const [dimensions, setDimensions] = useState({ width: 680, height: 520 });
  const [displayMode, setDisplayMode] = useState('subgraph'); // 'subgraph' | 'highlight'
  const [hoverNode, setHoverNode] = useState(null);
  const [hoverLink, setHoverLink] = useState(null);
  const [showLegend, setShowLegend] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [suspiciousOnly, setSuspiciousOnly] = useState(false);
  const [hiddenCategories, setHiddenCategories] = useState(new Set());

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        if (width > 100 && height > 100) {
          setDimensions({ width: Math.floor(width), height: Math.floor(height) });
        }
      }
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const hasSubgraph = activeSubgraph && activeSubgraph.nodes && activeSubgraph.nodes.length > 0;

  const highlightNodeIds = useMemo(() => {
    if (!hasSubgraph) return new Set();
    return new Set(activeSubgraph.nodes.map((n) => n.id));
  }, [activeSubgraph, hasSubgraph]);

  const highlightLinkIds = useMemo(() => {
    if (!hasSubgraph) return new Set();
    return new Set(activeSubgraph.links.map((l) => l.id));
  }, [activeSubgraph, hasSubgraph]);

  // Clone + filter graph objects cleanly
  const graphData = useMemo(() => {
    const source = hasSubgraph && displayMode === 'subgraph' ? activeSubgraph : fullGraph;
    if (!source) return { nodes: [], links: [] };

    const rawNodes = (source.nodes || []).filter(
      (n) => !hiddenCategories.has(getNodeCategory(n))
    );
    const visibleNodeIds = new Set(rawNodes.map((n) => n.id));

    let rawLinks = (source.links || []).filter((l) => {
      const s = typeof l.source === 'object' ? l.source.id : l.source;
      const t = typeof l.target === 'object' ? l.target.id : l.target;
      return visibleNodeIds.has(s) && visibleNodeIds.has(t);
    });

    if (suspiciousOnly) {
      rawLinks = rawLinks.filter((l) => l.suspicious);
      const activeIds = new Set();
      rawLinks.forEach((l) => {
        activeIds.add(typeof l.source === 'object' ? l.source.id : l.source);
        activeIds.add(typeof l.target === 'object' ? l.target.id : l.target);
      });
      return {
        nodes: rawNodes.filter((n) => activeIds.has(n.id)).map((n) => ({ ...n })),
        links: rawLinks.map((l) => ({ ...l })),
      };
    }

    return {
      nodes: rawNodes.map((n) => ({ ...n })),
      links: rawLinks.map((l) => ({ ...l })),
    };
  }, [fullGraph, activeSubgraph, hasSubgraph, displayMode, hiddenCategories, suspiciousOnly]);

  // Compute 1-hop neighborhood of hovered or selected node for interactive spotlight
  const spotlightIds = useMemo(() => {
    const anchor = hoverNode || selectedNode;
    if (!anchor) return null;
    const neighbors = new Set([anchor.id]);
    for (const l of graphData.links) {
      const s = typeof l.source === 'object' ? l.source.id : l.source;
      const t = typeof l.target === 'object' ? l.target.id : l.target;
      if (s === anchor.id) neighbors.add(t);
      if (t === anchor.id) neighbors.add(s);
    }
    return neighbors;
  }, [hoverNode, selectedNode, graphData.links]);

  // Search matches inside visible graph
  const searchMatches = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return [];
    return graphData.nodes
      .filter((n) => {
        const name = (n.name || '').toLowerCase();
        const rup = (n.properties?.kode_rup || '').toLowerCase();
        const idv = (n.properties?.id_penyedia || '').toLowerCase();
        return name.includes(q) || rup.includes(q) || idv.includes(q);
      })
      .slice(0, 6);
  }, [searchQuery, graphData.nodes]);

  // Spread nodes generously so labels never clump, and keep disconnected clusters separated
  useEffect(() => {
    hasAutoFittedRef.current = false;
    const fg = fgRef.current;
    if (!fg || graphData.nodes.length === 0) return;

    const count = graphData.nodes.length;
    const chargeStrength = count <= 12 ? -520 : count <= 28 ? -460 : count <= 60 ? -240 : -115;
    const linkDist = count <= 12 ? 120 : count <= 28 ? 105 : count <= 60 ? 72 : 48;
    const pull = count <= 28 ? 0.015 : count <= 60 ? 0.028 : 0.04;

    const chargeForce = fg.d3Force('charge');
    chargeForce?.strength(chargeStrength);
    if (chargeForce?.distanceMax) {
      chargeForce.distanceMax(count <= 28 ? 420 : 320);
    }
    fg.d3Force('link')?.distance(linkDist);
    fg.d3Force('radialGravity', (alpha) => {
      for (const n of graphData.nodes) {
        if (typeof n.x === 'number' && typeof n.y === 'number') {
          n.vx -= n.x * pull * alpha;
          n.vy -= n.y * pull * alpha;
        }
      }
    });
    fg.d3ReheatSimulation();

    const timer = setTimeout(() => {
      if (!hasAutoFittedRef.current) {
        fg.zoomToFit(400, 52);
      }
    }, 950);
    return () => clearTimeout(timer);
  }, [graphData]);

  // Pan & zoom smoothly onto requested node
  useEffect(() => {
    if (!focusRequest?.nodeId || !fgRef.current) return;
    const target = graphData.nodes.find((n) => n.id === focusRequest.nodeId);
    if (target && typeof target.x === 'number' && typeof target.y === 'number') {
      hasAutoFittedRef.current = true;
      fgRef.current.centerAt(target.x, target.y, 550);
      fgRef.current.zoom(2.6, 550);
    }
  }, [focusRequest, graphData.nodes]);

  const toggleCategory = (key) => {
    setHiddenCategories((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const isHighlightedMode = hasSubgraph && displayMode === 'highlight';

  return (
    <section className="bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col overflow-hidden h-full min-w-0">
      {/* Graph Toolbar */}
      <div className="px-3.5 py-2 border-b border-slate-200 bg-slate-50/90 flex flex-wrap items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-2 min-w-[180px] flex-1 overflow-hidden">
          <span className="h-2.5 w-2.5 rounded-full bg-blue-600 shrink-0" />
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-700 truncate" title={viewLabel}>
            {viewLabel || 'Eksplorasi Graf Pengadaan LPSE'}
          </h2>
          <span className="text-[11px] font-mono text-slate-600 bg-white border border-slate-200 px-2 py-0.5 rounded-md shrink-0">
            {graphData.nodes.length}N &bull; {graphData.links.length}R
          </span>
        </div>

        {/* Node Search Input */}
        <div className="relative">
          <div className="flex items-center gap-1.5 bg-white border border-slate-300 rounded-lg px-2 py-1 focus-within:border-blue-500">
            <Search className="h-3 w-3 text-slate-400 shrink-0" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Cari vendor / RUP / aktor..."
              className="text-[11px] text-slate-800 placeholder:text-slate-400 focus:outline-none w-36 sm:w-44"
            />
          </div>
          {searchMatches.length > 0 && (
            <div className="absolute right-0 mt-1 w-64 bg-white border border-slate-200 rounded-lg shadow-xl z-30 py-1 max-h-56 overflow-y-auto">
              {searchMatches.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => {
                    setSearchQuery('');
                    if (onSelectNode) onSelectNode(m);
                    if (fgRef.current && typeof m.x === 'number') {
                      fgRef.current.centerAt(m.x, m.y, 500);
                      fgRef.current.zoom(2.6, 500);
                    }
                  }}
                  className="w-full text-left px-3 py-1.5 hover:bg-blue-50 flex items-center gap-2 text-xs"
                >
                  <span
                    className="h-2.5 w-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: getNodeColor(m) }}
                  />
                  <div className="min-w-0">
                    <p className="font-medium text-slate-900 truncate">{m.name}</p>
                    <p className="text-[10px] font-mono text-slate-500 truncate">
                      {m.primaryLabel}
                    </p>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          {hasSubgraph && (
            <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5">
              <button
                type="button"
                onClick={() => setDisplayMode('subgraph')}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  displayMode === 'subgraph'
                    ? 'bg-slate-900 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Layers className="h-3 w-3" />
                <span>Subgraf</span>
              </button>
              <button
                type="button"
                onClick={() => setDisplayMode('highlight')}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  displayMode === 'highlight'
                    ? 'bg-slate-900 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Eye className="h-3 w-3" />
                <span>Graf Penuh</span>
              </button>
            </div>
          )}

          <div className="inline-flex items-center rounded-lg border border-slate-200 bg-white overflow-hidden">
            <button
              type="button"
              onClick={() => fgRef.current?.zoom(fgRef.current.zoom() * 1.25, 250)}
              className="p-1.5 text-slate-600 hover:text-slate-900 hover:bg-slate-100 border-r border-slate-200"
              title="Perbesar"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => fgRef.current?.zoom(fgRef.current.zoom() * 0.8, 250)}
              className="p-1.5 text-slate-600 hover:text-slate-900 hover:bg-slate-100 border-r border-slate-200"
              title="Perkecil"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => fgRef.current?.zoomToFit(400, 52)}
              className="p-1.5 text-slate-600 hover:text-slate-900 hover:bg-slate-100"
              title="Sesuaikan ke Layar"
            >
              <Maximize2 className="h-3.5 w-3.5" />
            </button>
          </div>

          <button
            type="button"
            onClick={() => setShowLegend((v) => !v)}
            className={`p-1.5 rounded-lg border transition-colors ${
              showLegend
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-100'
            }`}
            title="Tampilkan / Sembunyikan Filter & Legenda"
          >
            <Info className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Canvas with subtle dot-grid background */}
      <div
        ref={containerRef}
        className="relative flex-1 overflow-hidden cursor-grab active:cursor-grabbing"
        style={{
          backgroundColor: '#f8fafc',
          backgroundImage: 'radial-gradient(#cbd5e1 1px, transparent 1px)',
          backgroundSize: '20px 20px',
        }}
      >
        {graphData.nodes.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-xs text-slate-500 p-6 text-center gap-2">
            <span>Tidak ada node yang cocok dengan filter saat ini.</span>
            {(hiddenCategories.size > 0 || suspiciousOnly) && (
              <button
                type="button"
                onClick={() => {
                  setHiddenCategories(new Set());
                  setSuspiciousOnly(false);
                }}
                className="px-3 py-1 rounded-lg bg-slate-900 text-white text-[11px] font-medium"
              >
                Reset Filter Graf
              </button>
            )}
          </div>
        ) : (
          <ForceGraph2D
            ref={fgRef}
            width={dimensions.width}
            height={dimensions.height}
            graphData={graphData}
            cooldownTicks={180}
            d3AlphaDecay={0.025}
            d3VelocityDecay={0.32}
            onEngineStop={() => {
              if (!hasAutoFittedRef.current) {
                hasAutoFittedRef.current = true;
                fgRef.current?.zoomToFit(400, 52);
              }
            }}
            nodeRelSize={6}
            linkHoverPrecision={6}
            onNodeHover={(node) => {
              setHoverNode(node || null);
              if (node) setHoverLink(null);
            }}
            onLinkHover={(link) => {
              if (!hoverNode) setHoverLink(link || null);
            }}
            onNodeClick={(node) => {
              if (node && onSelectNode) onSelectNode(node);
            }}
            onLinkClick={(link) => {
              if (link) {
                setHoverLink(link);
              }
            }}
            linkColor={(link) => {
              const s = typeof link.source === 'object' ? link.source.id : link.source;
              const t = typeof link.target === 'object' ? link.target.id : link.target;
              if (spotlightIds && (!spotlightIds.has(s) || !spotlightIds.has(t))) {
                return 'rgba(203, 213, 225, 0.2)';
              }
              if (isHighlightedMode && !highlightLinkIds.has(link.id)) {
                return 'rgba(203, 213, 225, 0.22)';
              }
              if (hoverLink && hoverLink.id === link.id) return '#1d4ed8';
              if (link.suspicious) return '#dc2626';
              if (link.type === 'DIREKOMENDASIKAN_KE') return '#16a34a';
              if (link.type === 'MEMENANGKAN') return '#059669';
              if (link.type === 'MENGAJUKAN_PENAWARAN') return '#64748b';
              return '#94a3b8';
            }}
            linkWidth={(link) => {
              if (hoverLink && hoverLink.id === link.id) return 3;
              if (link.suspicious) return 2.2;
              if (link.type === 'DIREKOMENDASIKAN_KE') return 1.8;
              if (link.type === 'MEMENANGKAN') return 1.8;
              return 1.1;
            }}
            linkLineDash={(link) => (link.suspicious ? [5, 4] : null)}
            linkDirectionalParticles={(link) => {
              const s = typeof link.source === 'object' ? link.source.id : link.source;
              const t = typeof link.target === 'object' ? link.target.id : link.target;
              if (spotlightIds && (!spotlightIds.has(s) || !spotlightIds.has(t))) return 0;
              if (isHighlightedMode && !highlightLinkIds.has(link.id)) return 0;
              return link.suspicious ? 3 : 0;
            }}
            linkDirectionalParticleWidth={2.6}
            linkDirectionalParticleColor={() => '#dc2626'}
            linkDirectionalArrowLength={(link) =>
              link.suspicious || link.type === 'MEMENANGKAN' || link.type === 'DIREKOMENDASIKAN_KE' ? 4 : 2.5
            }
            linkDirectionalArrowRelPos={1}
            linkCanvasObjectMode={() => 'after'}
            linkCanvasObject={(link, ctx, globalScale) => {
              const s = typeof link.source === 'object' ? link.source : null;
              const t = typeof link.target === 'object' ? link.target : null;
              if (!s || !t || typeof s.x !== 'number' || typeof t.x !== 'number') return;

              const spotlightMatch = spotlightIds && spotlightIds.has(s.id) && spotlightIds.has(t.id);
              const isHovered = hoverLink && hoverLink.id === link.id;
              const isTinySubgraph = graphData.nodes.length <= 10 && link.type !== 'MENGADAKAN';
              const shouldDrawEdgeLabel =
                isHovered ||
                spotlightMatch ||
                isTinySubgraph ||
                (globalScale >= 1.75 &&
                  (link.suspicious || link.type === 'MEMENANGKAN' || link.type === 'DIREKOMENDASIKAN_KE')) ||
                globalScale >= 2.5;

              if (!shouldDrawEdgeLabel) return;
              if (spotlightIds && !spotlightMatch) return;
              if (isHighlightedMode && !highlightLinkIds.has(link.id)) return;

              let label = link.type;
              if (link.type === 'SUBKONTRAK_KE' && link.properties?.persentase_kontrak) {
                label = `SUBKONTRAK ${link.properties.persentase_kontrak}%`;
              } else if (link.type === 'TERAFILIASI_KELUARGA' && link.properties?.hubungan) {
                label = `${link.properties.hubungan}`;
              } else if (link.type === 'MEMILIKI_SAHAM' && link.properties?.persentase_saham) {
                label = `SAHAM ${link.properties.persentase_saham}%`;
              } else if (link.type === 'PUPPET_BIDDER_OF' && link.properties?.jumlah_tender_bersama) {
                label = `PUPPET ${link.properties.jumlah_tender_bersama}/${link.properties.total_penawaran_puppet || '?'}`;
              } else if (link.type === 'TERINDIKASI_KONFLIK_KEPENTINGAN' && link.properties?.jarak_hop_keluarga) {
                label = `KONFLIK (${link.properties.jarak_hop_keluarga} hop)`;
              } else if (link.type === 'DIREKOMENDASIKAN_KE') {
                label = 'REKOMENDASI';
              } else if (link.type === 'MENGAJUKAN_PENAWARAN' && link.properties?.selisih_hps_persen !== undefined) {
                label = `BID (${link.properties.selisih_hps_persen}%)`;
              }

              const mx = (s.x + t.x) / 2;
              const my = (s.y + t.y) / 2;
              const fontSize = Math.min(9.5, Math.max(7, 8.5 / Math.sqrt(globalScale)));
              ctx.save();
              ctx.font = `600 ${fontSize}px JetBrains Mono, monospace`;
              const tw = ctx.measureText(label).width;
              const px = 3;
              const py = 1.5;

              ctx.fillStyle = link.suspicious
                ? 'rgba(254, 242, 242, 0.94)'
                : 'rgba(255, 255, 255, 0.92)';
              ctx.strokeStyle = link.suspicious ? 'rgba(220, 38, 38, 0.55)' : 'rgba(203, 213, 225, 0.85)';
              ctx.lineWidth = 0.7 / Math.sqrt(globalScale);
              ctx.beginPath();
              ctx.roundRect(mx - tw / 2 - px, my - fontSize / 2 - py, tw + px * 2, fontSize + py * 2, 2.5);
              ctx.fill();
              ctx.stroke();

              ctx.textAlign = 'center';
              ctx.textBaseline = 'middle';
              ctx.fillStyle = link.suspicious ? '#b91c1c' : '#334155';
              ctx.fillText(label, mx, my);
              ctx.restore();
            }}
            nodeCanvasObject={(node, ctx, globalScale) => {
              const isSelected = selectedNode && selectedNode.id === node.id;
              const isHovered = hoverNode && hoverNode.id === node.id;
              const dimmedByHighlight = isHighlightedMode && !highlightNodeIds.has(node.id);
              const dimmedBySpotlight = spotlightIds && !spotlightIds.has(node.id);
              const dimmed = dimmedByHighlight || dimmedBySpotlight;

              const radius =
                node.primaryLabel === 'InstansiPemerintah'
                  ? 8
                  : node.primaryLabel === 'PaketTender'
                  ? 7
                  : 5.8;
              const color = getNodeColor(node);

              ctx.save();
              if (dimmed) ctx.globalAlpha = 0.16;

              if (
                isSelected ||
                isHovered ||
                (spotlightIds && spotlightIds.has(node.id)) ||
                (isHighlightedMode && highlightNodeIds.has(node.id))
              ) {
                ctx.beginPath();
                ctx.arc(node.x, node.y, radius + 3.5, 0, 2 * Math.PI, false);
                ctx.fillStyle = isSelected
                  ? 'rgba(220, 38, 38, 0.24)'
                  : 'rgba(37, 99, 235, 0.18)';
                ctx.fill();
              }

              ctx.beginPath();
              ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI, false);
              ctx.fillStyle = color;
              ctx.fill();
              ctx.lineWidth = (isSelected ? 2.2 : 1.2) / Math.sqrt(globalScale);
              ctx.strokeStyle = isSelected ? '#dc2626' : '#ffffff';
              ctx.stroke();

              const showLabel =
                isHovered ||
                isSelected ||
                (spotlightIds && spotlightIds.has(node.id) && spotlightIds.size <= 14) ||
                (!dimmed && (graphData.nodes.length <= 24 || globalScale >= 1.95));

              if (showLabel) {
                const label = getShortNodeLabel(node);
                const baseSize = graphData.nodes.length > 10 ? 9 : 10;
                const fontSize = Math.min(10.5, Math.max(7.2, baseSize / Math.sqrt(globalScale)));
                ctx.font = `600 ${fontSize}px Inter, sans-serif`;
                const textWidth = ctx.measureText(label).width;
                const padX = 3.5;
                const padY = 1.6;
                const rx = node.x - textWidth / 2 - padX;
                const ry = node.y + radius + 3;
                const rw = textWidth + padX * 2;
                const rh = fontSize + padY * 2;

                ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
                ctx.strokeStyle = 'rgba(203, 213, 225, 0.9)';
                ctx.lineWidth = 0.75 / Math.sqrt(globalScale);
                ctx.beginPath();
                ctx.roundRect(rx, ry, rw, rh, 3);
                ctx.fill();
                ctx.stroke();

                ctx.textAlign = 'center';
                ctx.textBaseline = 'top';
                ctx.fillStyle = '#0f172a';
                ctx.fillText(label, node.x, ry + padY);
              }
              ctx.restore();
            }}
          />
        )}

        {/* Floating Hover Node Tooltip */}
        {hoverNode && (
          <div className="pointer-events-none absolute top-3 right-3 max-w-[260px] bg-slate-900/95 text-white rounded-lg px-3 py-2 shadow-lg border border-slate-700 text-xs">
            <div className="flex items-center gap-1.5 mb-0.5">
              <span
                className="h-2.5 w-2.5 rounded-full shrink-0"
                style={{ backgroundColor: getNodeColor(hoverNode) }}
              />
              <span className="font-mono text-[10px] text-slate-300 truncate">
                :{(hoverNode.labels || []).join(':')}
              </span>
            </div>
            <p className="font-semibold text-white leading-snug">{hoverNode.name}</p>
            <p className="text-[10px] text-blue-300 mt-0.5">
              Menyorot tetangga 1-hop &bull; Klik untuk inspeksi detail
            </p>
          </div>
        )}

        {/* Floating Hover Link / Edge Tooltip */}
        {!hoverNode && hoverLink && (
          <div className="pointer-events-none absolute top-3 right-3 max-w-[270px] bg-slate-900/95 text-white rounded-lg px-3 py-2 shadow-lg border border-slate-700 text-xs">
            <div className="flex items-center justify-between gap-2 mb-1">
              <span className="font-mono text-[10px] font-bold text-amber-300">
                [:{hoverLink.type}]
              </span>
              {hoverLink.suspicious && (
                <span className="px-1.5 py-0.5 rounded bg-rose-600/80 text-[9px] font-bold uppercase">
                  Mencurigakan
                </span>
              )}
            </div>
            {hoverLink.properties && Object.keys(hoverLink.properties).length > 0 ? (
              <div className="space-y-0.5 text-[10px] text-slate-200">
                {Object.entries(hoverLink.properties).map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2">
                    <span className="font-mono text-slate-400">{k}:</span>
                    <span className="font-medium text-right">
                      {k.includes('nilai') && typeof v === 'number' ? formatIDR(v) : String(v)}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[10px] text-slate-400">Relasi struktural graf</p>
            )}
          </div>
        )}
      </div>

      {/* Interactive Legend & Filter Bar (docked below canvas so nodes never hide behind it) */}
      {showLegend && (
        <div className="border-t border-slate-200 bg-slate-50/95 px-3 py-2 text-[11px] flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 shrink-0">
          <div className="flex flex-wrap items-center gap-1.5">
            {FILTER_CATEGORIES.map((cat) => {
              const isHidden = hiddenCategories.has(cat.key);
              return (
                <button
                  key={cat.key}
                  type="button"
                  onClick={() => toggleCategory(cat.key)}
                  className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full border text-[10px] font-medium transition-all ${
                    isHidden
                      ? 'bg-slate-100 border-slate-200 text-slate-400 line-through'
                      : 'bg-white border-slate-200 text-slate-700 hover:border-slate-400'
                  }`}
                  title={`Klik untuk ${isHidden ? 'menampilkan' : 'menyembunyikan'} ${cat.label}`}
                >
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: isHidden ? '#cbd5e1' : cat.color }}
                  />
                  <span>{cat.label}</span>
                </button>
              );
            })}
            <button
              type="button"
              onClick={() => setSuspiciousOnly((v) => !v)}
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-[10px] font-semibold transition-colors ${
                suspiciousOnly
                  ? 'bg-rose-600 text-white border-rose-600'
                  : 'bg-rose-50 text-rose-700 border-rose-200 hover:bg-rose-100'
              }`}
              title="Tampilkan hanya relasi mencurigakan"
            >
              <AlertTriangle className="h-2.5 w-2.5" />
              <span>Jalur Merah Saja</span>
            </button>
          </div>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-4 border-t-2 border-dashed border-red-600" />
              Mencurigakan
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-4 border-t-2 border-emerald-600" />
              Pemenang
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-4 border-t-2 border-green-600" />
              Rekomendasi
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
