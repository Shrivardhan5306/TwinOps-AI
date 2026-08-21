import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";

const api = axios.create({
  baseURL: BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

// Centralized API Endpoints mapping to existing FastAPI backend
export const apiService = {
  // System Health & Readiness (Phase 7)
  getHealth: async () => {
    const res = await api.get("/health");
    return res.data;
  },
  getReadiness: async () => {
    const res = await api.get("/health/ready");
    return res.data;
  },
  getLiveness: async () => {
    const res = await api.get("/health/live");
    return res.data;
  },

  // Cloud Accounts
  getCloudAccounts: async () => {
    const res = await api.get("/cloud-accounts/");
    return res.data;
  },
  createCloudAccount: async (data) => {
    const res = await api.post("/cloud-accounts/", data);
    return res.data;
  },

  // Resources (Phase 1)
  getResources: async (params = {}) => {
    const res = await api.get("/api/v1/resources", { params });
    return res.data;
  },
  getResourceById: async (id) => {
    const res = await api.get(`/api/v1/resources/${id}`);
    return res.data;
  },
  discoverResources: async (accountId, mockOverride = true) => {
    const res = await api.post(`/api/v1/resources/discover/${accountId}?mock_override=${mockOverride}`);
    return res.data;
  },
  deleteResource: async (id) => {
    const res = await api.delete(`/api/v1/resources/${id}`);
    return res.data;
  },

  // Cloud Synchronization (Phase 9)
  triggerSync: async (accountId, mockOverride = true) => {
    const res = await api.post(`/api/v1/sync/account/${accountId}?mock_override=${mockOverride}`);
    return res.data;
  },
  getSyncStatus: async (accountId) => {
    const res = await api.get(`/api/v1/sync/status/${accountId}`);
    return res.data;
  },

  // Digital Twin (Phase 2)
  getDigitalTwins: async (params = {}) => {
    const res = await api.get("/api/v1/digital-twins", { params });
    return res.data;
  },
  getDigitalTwinById: async (twinId) => {
    const res = await api.get(`/api/v1/digital-twins/${twinId}`);
    return res.data;
  },
  syncDigitalTwins: async (accountId) => {
    const res = await api.post(`/api/v1/digital-twins/sync/${accountId}`);
    return res.data;
  },
  getTopology: async (accountId) => {
    const res = await api.get(`/api/v1/digital-twins/topology/${accountId}`);
    return res.data;
  },

  // Knowledge Graph (Phase 3)
  syncKnowledgeGraph: async (accountId) => {
    const res = await api.post(`/api/v1/knowledge-graph/sync/${accountId}`);
    return res.data;
  },
  getKnowledgeGraph: async (accountId) => {
    const res = await api.get(`/api/v1/knowledge-graph/account/${accountId}`);
    return res.data;
  },
  getTwinGraph: async (twinId) => {
    const res = await api.get(`/api/v1/knowledge-graph/twin/${twinId}`);
    return res.data;
  },
  getImpactAnalysis: async (twinId) => {
    const res = await api.get(`/api/v1/knowledge-graph/twin/${twinId}/impact`);
    return res.data;
  },

  // Multi-Agent AI (Phase 4)
  getAgentHealth: async () => {
    const res = await api.get("/api/v1/agents/health");
    return res.data;
  },
  analyzeInfrastructure: async (payload) => {
    const res = await api.post("/api/v1/agents/analyze", payload);
    return res.data;
  },
  runSingleAgent: async (agentType, payload) => {
    const res = await api.post(`/api/v1/agents/${agentType}`, payload);
    return res.data;
  },

  // Decision Intelligence (Phase 5)
  evaluateDecision: async (payload) => {
    const res = await api.post("/api/v1/decision/evaluate", payload);
    return res.data;
  },
  recommendDeployment: async (requirements) => {
    const res = await api.post("/api/v1/decision/recommend", requirements);
    return res.data;
  },
  getDecisionById: async (decisionId) => {
    const res = await api.get(`/api/v1/decision/${decisionId}`);
    return res.data;
  },
  getDecisionHistory: async (accountId) => {
    const res = await api.get(`/api/v1/decision/history/account/${accountId}`);
    return res.data;
  },
};

export default api;
