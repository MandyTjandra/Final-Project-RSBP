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
  const [selectedTenderCode, setSelectedTenderCode] = useState('');
  const [tenderDetail, setTenderDetail] = useState(null);
  const [loadingTender, setLoadingTender] = useState(false);
  const [loadingDashboard, setLoadingDashboard] = useState(false);
  const [backendError, setBackendError] = useState('');

  const loadInitialData = useCallback(async () => {
    setLoadingDashboard(true);
    setBackendError('');
    try {
      const [h, s, t, g] = await Promise.all([
        api.getHealth(),
        api.getStats(),
        api.getTenders(),
        api.getGraphOverview(450),
      ]);
      setHealth(h);
      setStats(s);
      setTenders(t.tenders || []);
      setFullGraph(g.graph || { nodes: [], links: [] });
    } catch (err) {
      setBackendError(err.message || 'Gagal terhubung ke Backend FastAPI.');
    } finally {
      setLoadingDashboard(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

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
      if (!existingNode) {
        const tenderNode = detail.graph?.nodes?.find(
          (n) => n.properties?.kode_rup === kodeRup
        );
        if (tenderNode) setSelectedNode(tenderNode);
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
      setSelectedNode(node);
      const isTender = node?.labels?.includes('PaketTender') && node?.properties?.kode_rup;
      if (isTender) {
        handleInspectTender(node.properties.kode_rup, node);
      } else {
        setTenderDetail(null);
      }
    },
    [handleInspectTender]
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
        <div className="mx-5 mt-3 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg px-4 py-2.5 text-xs flex items-center justify-between">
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

      {/* Main Split Workspace: 60% Graph Explorer / 40% Audit Modules */}
      <main className="flex-1 p-4 lg:p-5 grid grid-cols-1 lg:grid-cols-[3fr_2fr] gap-4 min-h-0">
        <div className="min-h-[540px] lg:h-[calc(100vh-205px)]">
          <GraphExplorer
            fullGraph={fullGraph}
            activeSubgraph={activeSubgraph}
            viewLabel={viewLabel}
            selectedNode={selectedNode}
            onSelectNode={handleSelectNode}
          />
        </div>

        <div className="min-h-[540px] lg:h-[calc(100vh-205px)]">
          <AuditModules
            onGraphResult={handleGraphResult}
            onSelectTender={(code) => handleInspectTender(code)}
          />
        </div>
      </main>

      <TenderInspector
        selectedNode={selectedNode}
        tenderDetail={tenderDetail}
        loadingTender={loadingTender}
        onClose={() => {
          setSelectedNode(null);
          setTenderDetail(null);
        }}
        onInspectTender={(code) => handleInspectTender(code)}
      />
    </div>
  );
}
