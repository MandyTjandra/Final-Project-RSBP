import React, { useEffect, useMemo, useRef, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { Eye, Layers, Maximize2, ZoomIn, ZoomOut } from 'lucide-react';

const NODE_COLORS = {
  InstansiPemerintah: '#1e3a8a', // Navy
  PaketTender: '#059669',        // Emerald
  Penyedia: '#2563eb',           // Blue
  PejabatPengadaan: '#b45309',   // Dark Amber
  Direktur: '#d97706',           // Amber
  Komisaris: '#f59e0b',          // Light Amber
  Individu: '#d97706',           // Amber
  AlamatKantor: '#7c3aed',       // Purple
};

function getNodeColor(node) {
  const labels = node.labels || [];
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
  if (props.kode_rup) return props.kode_rup;
  if (props.nama_perusahaan) {
    return props.nama_perusahaan.length > 22
      ? props.nama_perusahaan.slice(0, 20) + '…'
      : props.nama_perusahaan;
  }
  if (props.nama_instansi) {
    return props.nama_instansi.length > 22
      ? props.nama_instansi.slice(0, 20) + '…'
      : props.nama_instansi;
  }
  if (props.nama) return props.nama;
  if (props.id_alamat) return `${props.id_alamat} (${props.kota || ''})`;
  return node.name || node.id;
}

export default function GraphExplorer({
  fullGraph,
  activeSubgraph,
  viewLabel,
  selectedNode,
  onSelectNode,
}) {
  const containerRef = useRef(null);
  const fgRef = useRef(null);
  const [dimensions, setDimensions] = useState({ width: 720, height: 540 });
  const [displayMode, setDisplayMode] = useState('subgraph'); // 'subgraph' | 'highlight'
  const [hoverNode, setHoverNode] = useState(null);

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

  // Clone graph objects cleanly so react-force-graph-2d mutations never corrupt React state
  const graphData = useMemo(() => {
    const source = hasSubgraph && displayMode === 'subgraph' ? activeSubgraph : fullGraph;
    if (!source) return { nodes: [], links: [] };
    return {
      nodes: (source.nodes || []).map((n) => ({ ...n })),
      links: (source.links || []).map((l) => ({ ...l })),
    };
  }, [fullGraph, activeSubgraph, hasSubgraph, displayMode]);

  useEffect(() => {
    if (fgRef.current && graphData.nodes.length > 0) {
      const timer = setTimeout(() => {
        fgRef.current?.zoomToFit(450, 48);
      }, 350);
      return () => clearTimeout(timer);
    }
  }, [graphData.nodes.length, displayMode, viewLabel]);

  const isHighlightedMode = hasSubgraph && displayMode === 'highlight';

  return (
    <section className="bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col overflow-hidden h-full min-h-[540px]">
      {/* Graph Toolbar */}
      <div className="px-4 py-2.5 border-b border-slate-200 bg-slate-50/80 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="h-2.5 w-2.5 rounded-full bg-blue-600 shrink-0" />
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-700 truncate">
            {viewLabel || 'Eksplorasi Graf Pengadaan LPSE'}
          </h2>
          <span className="text-[11px] font-mono text-slate-500 bg-white border border-slate-200 px-2 py-0.5 rounded">
            {graphData.nodes.length} node &bull; {graphData.links.length} relasi
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          {hasSubgraph && (
            <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 mr-1">
              <button
                type="button"
                onClick={() => setDisplayMode('subgraph')}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium transition-colors ${
                  displayMode === 'subgraph'
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Layers className="h-3 w-3" />
                Fokus Subgraf
              </button>
              <button
                type="button"
                onClick={() => setDisplayMode('highlight')}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium transition-colors ${
                  displayMode === 'highlight'
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Eye className="h-3 w-3" />
                Sorot di Graf Penuh
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={() => fgRef.current?.zoom(fgRef.current.zoom() * 1.25, 250)}
            className="p-1.5 rounded border border-slate-200 bg-white text-slate-600 hover:text-slate-900 hover:bg-slate-100"
            title="Perbesar"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => fgRef.current?.zoom(fgRef.current.zoom() * 0.8, 250)}
            className="p-1.5 rounded border border-slate-200 bg-white text-slate-600 hover:text-slate-900 hover:bg-slate-100"
            title="Perkecil"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => fgRef.current?.zoomToFit(400, 48)}
            className="p-1.5 rounded border border-slate-200 bg-white text-slate-600 hover:text-slate-900 hover:bg-slate-100"
            title="Sesuaikan Layar"
          >
            <Maximize2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Canvas */}
      <div ref={containerRef} className="relative flex-1 bg-slate-50/40 overflow-hidden">
        {graphData.nodes.length === 0 ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-500 p-6 text-center">
            Belum ada node graf untuk ditampilkan. Pastikan Neo4j berjalan dan sudah di-seed.
          </div>
        ) : (
          <ForceGraph2D
            ref={fgRef}
            width={dimensions.width}
            height={dimensions.height}
            graphData={graphData}
            cooldownTicks={120}
            d3VelocityDecay={0.3}
            nodeRelSize={5}
            onNodeHover={(node) => setHoverNode(node || null)}
            onNodeClick={(node) => {
              if (node && onSelectNode) onSelectNode(node);
            }}
            linkColor={(link) => {
              if (isHighlightedMode && !highlightLinkIds.has(link.id)) {
                return 'rgba(203, 213, 225, 0.35)';
              }
              if (link.suspicious) return '#dc2626';
              if (link.type === 'MEMENANGKAN') return '#059669';
              if (link.type === 'MENGAJUKAN_PENAWARAN') return '#64748b';
              return '#94a3b8';
            }}
            linkWidth={(link) => {
              if (link.suspicious) return 2.2;
              if (link.type === 'MEMENANGKAN') return 1.8;
              return 1.1;
            }}
            linkLineDash={(link) => (link.suspicious ? [5, 4] : null)}
            linkDirectionalParticles={(link) => {
              if (isHighlightedMode && !highlightLinkIds.has(link.id)) return 0;
              return link.suspicious ? 3 : 0;
            }}
            linkDirectionalParticleWidth={2.8}
            linkDirectionalParticleColor={() => '#dc2626'}
            linkDirectionalArrowLength={(link) => (link.suspicious || link.type === 'MEMENANGKAN' ? 4 : 2.5)}
            linkDirectionalArrowRelPos={1}
            nodeCanvasObject={(node, ctx, globalScale) => {
              const isSelected = selectedNode && selectedNode.id === node.id;
              const isHovered = hoverNode && hoverNode.id === node.id;
              const dimmed = isHighlightedMode && !highlightNodeIds.has(node.id);
              const radius = node.primaryLabel === 'PaketTender' ? 7 : node.primaryLabel === 'InstansiPemerintah' ? 8 : 5.5;
              const color = getNodeColor(node);

              ctx.save();
              if (dimmed) ctx.globalAlpha = 0.2;

              // Outer highlight ring
              if (isSelected || isHovered || (isHighlightedMode && highlightNodeIds.has(node.id))) {
                ctx.beginPath();
                ctx.arc(node.x, node.y, radius + 3.2, 0, 2 * Math.PI, false);
                ctx.fillStyle = isSelected ? 'rgba(220, 38, 38, 0.25)' : 'rgba(37, 99, 235, 0.2)';
                ctx.fill();
              }

              // Main node circle
              ctx.beginPath();
              ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI, false);
              ctx.fillStyle = color;
              ctx.fill();
              ctx.lineWidth = isSelected ? 2 / globalScale : 1 / globalScale;
              ctx.strokeStyle = isSelected ? '#dc2626' : '#ffffff';
              ctx.stroke();

              // Draw label when zoomed in, hovered, selected, or in focused subgraph
              const showLabel =
                isHovered ||
                isSelected ||
                (!dimmed && (graphData.nodes.length <= 45 || globalScale >= 1.55));
              if (showLabel) {
                const label = getShortNodeLabel(node);
                const fontSize = Math.max(9.5, 11 / Math.sqrt(globalScale));
                ctx.font = `600 ${fontSize}px Inter, sans-serif`;
                const textWidth = ctx.measureText(label).width;
                const padX = 3;
                const padY = 1.5;

                ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
                ctx.fillRect(
                  node.x - textWidth / 2 - padX,
                  node.y + radius + 2,
                  textWidth + padX * 2,
                  fontSize + padY * 2
                );

                ctx.textAlign = 'center';
                ctx.textBaseline = 'top';
                ctx.fillStyle = '#0f172a';
                ctx.fillText(label, node.x, node.y + radius + 3.5);
              }
              ctx.restore();
            }}
          />
        )}

        {/* Bottom-Left Legend Overlay */}
        <div className="pointer-events-none absolute bottom-3 left-3 bg-white/95 backdrop-blur border border-slate-200 rounded-lg px-3 py-2 shadow-sm text-[11px] space-y-1.5">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-[#1e3a8a]" /> Instansi
            </span>
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-[#059669]" /> Paket Tender
            </span>
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-[#2563eb]" /> Penyedia
            </span>
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-[#d97706]" /> Individu / PPK
            </span>
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <span className="h-2.5 w-2.5 rounded-full bg-[#7c3aed]" /> Alamat Kantor
            </span>
          </div>
          <div className="flex items-center gap-3 pt-1 border-t border-slate-200/80 text-[10px] text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-5 border-t-2 border-dashed border-red-600" />
              Jalur Mencurigakan (Keluarga / Subkon / Virtual Office)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-4 border-t-2 border-emerald-600" />
              Memenangkan Tender
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
