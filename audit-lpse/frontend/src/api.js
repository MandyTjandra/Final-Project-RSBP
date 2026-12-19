const API_BASE = import.meta.env.VITE_API_URL || '';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status} error`);
  }
  return data;
}

export const api = {
  getHealth: () => request('/api/health'),
  getStats: () => request('/api/stats'),
  getTenders: () => request('/api/tenders'),
  getGraphOverview: (limit = 500) => request(`/api/graph/overview?limit=${limit}`),
  getTenderEgo: (kodeRup) => request(`/api/graph/tender/${encodeURIComponent(kodeRup)}`),
  getQueriesMeta: () => request('/api/queries'),
  runVitalQuery: (queryId, params = {}) =>
    request(`/api/queries/${queryId}`, {
      method: 'POST',
      body: JSON.stringify(params),
    }),
  resetVitalQuery: (queryId) =>
    request(`/api/queries/${queryId}/reset`, {
      method: 'POST',
    }),
  runLiveCypher: (cypher, params = {}) =>
    request('/api/queries/live-cypher', {
      method: 'POST',
      body: JSON.stringify({ cypher, params }),
    }),
  getAlgorithmsSummary: () => request('/api/graph/algorithms/summary'),
};
