import React, { useCallback, useEffect, useState } from 'react';
import { api } from './api';
import AuditModules from './components/AuditModules';
import DashboardSummary from './components/DashboardSummary';
import GraphExplorer from './components/GraphExplorer';
import TenderInspector from './components/TenderInspector';

export default function App() {
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);
  const [tenders, setTenders] = useState([]);
  const [fullGraph, setFullGraph] = useState({ nodes: [], links: [] });
  const [activeSubgraph, setActiveSubgraph] = useState(null);
  const [viewLabel, setViewLabel] = useState('Graf Ekosistem Pengadaan LPSE (Full Graph)');

  const [selectedNode, setSelectedNode] = useState(null);
  const [focusRequest, setFocusRequest] = useState(null);
  const [selectedTenderCode, setSelectedTenderCode] = useState('');
  const [tenderDetail, setTenderDetail] = useState(null);
  const [loadingTender, setLoadingTender] = useState(false);
  const [loadingDashboard, setLoadingDashboard] = useState(false);
  const [backendError, setBackendError] = useState('');

  const loadInitialData = useCallback(async () => {
    setLoadingDashboard(true);
    setBackendError('');
    try {
      const [hRes, sRes, tRes, gRes] = await Promise.allSettled([
        api.getHealth(),
        api.getStats(),
        api.getTenders(),
        api.getGraphOverview(500),
      ]);

      const errors = [];
      if (hRes.status === 'fulfilled') setHealth(hRes.value);
      else errors.push(hRes.reason?.message);

      if (sRes.status === 'fulfilled') setStats(sRes.value);
      else errors.push(sRes.reason?.message);

      if (tRes.status === 'fulfilled') setTenders(tRes.value.tenders || []);
      else errors.push(tRes.reason?.message);

      if (gRes.status === 'fulfilled') setFullGraph(gRes.value.graph || { nodes: [], links: [] });
      else errors.push(gRes.reason?.message);

      if (errors.length > 0) {
        setBackendError(errors.filter(Boolean)[0] || 'Sebagian data Neo4j belum termuat.');
      }
    } catch (err) {
      setBackendError(err.message || 'Gagal terhubung ke Backend FastAPI.');
    } finally {
      setLoadingDashboard(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // Auto-retry once after 3s if Neo4j was still booting on initial page open
  useEffect(() => {
    if (health === null || health?.neo4j?.connected) return;
    const timer = setTimeout(() => {
      loadInitialData();
    }, 3000);
    return () => clearTimeout(timer);
  }, [health, loadInitialData]);

  const handleInspectTender = useCallback(async (kodeRup, existingNode = null) => {
    if (!kodeRup) return;
    setSelectedTenderCode(kodeRup);
    setLoadingTender(true);
    if (existingNode) {
      setSelectedNode(existingNode);
    }
    try {
      const detail = await api.getTenderEgo(kodeRup);
      setTenderDetail(detail);
      const tenderNode =
        existingNode ||
        detail.graph?.nodes?.find((n) => n.properties?.kode_rup === kodeRup);
      if (tenderNode) {
        setSelectedNode(tenderNode);
        setFocusRequest({ nodeId: tenderNode.id, nonce: Date.now() });
      }
      if (detail.graph) {
        setActiveSubgraph(detail.graph);
        setViewLabel(`Ego-Network Tender: ${kodeRup}`);
      }
    } catch (err) {
      setBackendError(err.message);
    } finally {
      setLoadingTender(false);
    }
  }, []);

  const handleSelectNode = useCallback(
    (node) => {
      if (!node) return;
      setSelectedNode(node);
      setFocusRequest({ nodeId: node.id, nonce: Date.now() });
      const isTender = node?.labels?.includes('PaketTender') && node?.properties?.kode_rup;
      if (isTender) {
        handleInspectTender(node.properties.kode_rup, node);
      } else {
        setTenderDetail(null);
      }
    },
    [handleInspectTender]
  );

  // Focus any node by matching text (from clickable table rows)
  const handleFocusByName = useCallback(
    (searchText) => {
      if (!searchText) return;
      const needle = String(searchText).toLowerCase();
      const pool =
        activeSubgraph?.nodes && activeSubgraph.nodes.length > 0
          ? activeSubgraph.nodes
          : fullGraph.nodes;
      const match =
        pool.find((n) => (n.properties?.kode_rup || '').toLowerCase() === needle) ||
        pool.find((n) => (n.name || '').toLowerCase() === needle) ||
        pool.find((n) => (n.name || '').toLowerCase().includes(needle));
      if (match) {
        handleSelectNode(match);
      }
    },
    [activeSubgraph, fullGraph.nodes, handleSelectNode]
  );

  const handleGraphResult = useCallback((subgraph, title) => {
    setActiveSubgraph(subgraph);
    setViewLabel(title || 'Subgraf Hasil Kueri');
    setSelectedTenderCode('');
  }, []);

  const handleResetGraph = useCallback(() => {
    setActiveSubgraph(null);
    setSelectedTenderCode('');
    setSelectedNode(null);
    setTenderDetail(null);
    setFocusRequest(null);
    setViewLabel('Graf Ekosistem Pengadaan LPSE (Full Graph)');
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-slate-100 text-slate-900">
      <DashboardSummary
        stats={stats}
        health={health}
        tenders={tenders}
        selectedTenderCode={selectedTenderCode}
        onSelectTender={(code) => handleInspectTender(code)}
        onResetGraph={handleResetGraph}
        onRefresh={loadInitialData}
        loading={loadingDashboard}
      />

      {backendError && (
        <div className="mx-4 mt-2.5 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg px-4 py-2 text-xs flex items-center justify-between shrink-0">
          <span>
            <strong>Koneksi Backend / Neo4j:</strong> {backendError}
          </span>
          <button
            type="button"
            onClick={() => setBackendError('')}
            className="text-rose-600 hover:underline font-medium"
          >
            Tutup
          </button>
        </div>
      )}

      {/* Main Split Workspace: sticky Graph Explorer on left + naturally scrollable Audit Modules on right */}
      <main className="flex-1 p-3 lg:p-4 grid grid-cols-1 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] gap-3.5 items-start">
        <div className="min-w-0 h-[520px] lg:h-[calc(100vh-185px)] lg:min-h-[500px] lg:sticky lg:top-3 flex flex-col">
          <GraphExplorer
            fullGraph={fullGraph}
            activeSubgraph={activeSubgraph}
            viewLabel={viewLabel}
            selectedNode={selectedNode}
            focusRequest={focusRequest}
            onSelectNode={handleSelectNode}
          />
        </div>

        <div className="min-w-0 flex flex-col">
          <AuditModules
            onGraphResult={handleGraphResult}
            onSelectTender={(code) => handleInspectTender(code)}
            onFocusEntity={handleFocusByName}
            onDataMutated={loadInitialData}
          />
        </div>
      </main>

      <TenderInspector
        selectedNode={selectedNode}
        fullGraph={fullGraph}
        tenderDetail={tenderDetail}
        loadingTender={loadingTender}
        onClose={() => {
          setSelectedNode(null);
          setTenderDetail(null);
        }}
        onSelectNode={handleSelectNode}
        onInspectTender={(code) => handleInspectTender(code)}
      />
    </div>
  );
}
