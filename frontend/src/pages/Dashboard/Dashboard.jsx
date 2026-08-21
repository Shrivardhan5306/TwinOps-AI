import React, { useState, useEffect } from "react";
import {
  Server,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Bot,
  Zap,
  RefreshCw
} from "lucide-react";
import MetricCard from "../../components/MetricCard/MetricCard";
import HealthStatus from "../../components/HealthStatus/HealthStatus";
import AlertCard from "../../components/AlertCard/AlertCard";
import { SkeletonGrid, ErrorState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";
import "./Dashboard.css";

const Dashboard = ({ accountId, onAddToast }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [resources, setResources] = useState([]);
  const [agentResults, setAgentResults] = useState([]);
  const [discovering, setDiscovering] = useState(false);
  const [lastSyncTime, setLastSyncTime] = useState("Just now");

  useEffect(() => {
    loadDashboardData();
  }, [accountId]);

  const loadDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Load Discovered Resources
      const resData = accountId
        ? await apiService.getResources({ cloud_account_id: accountId })
        : await apiService.getResources();
      setResources(resData || []);

      // 2. Load Agent Analysis if account selected
      if (accountId) {
        try {
          const agentData = await apiService.analyzeInfrastructure({
            cloud_account_id: accountId,
            candidate_providers: ["aws"],
            candidate_regions: ["us-east-1"]
          });
          setAgentResults(agentData.results || []);
        } catch (aErr) {
          console.warn("Agent analysis background warning:", aErr);
        }
      }
      setLastSyncTime("Just now");
    } catch (err) {
      console.error("Dashboard error:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerDiscovery = async () => {
    if (!accountId) return;
    setDiscovering(true);
    if (onAddToast) onAddToast("info", "Initiating Cloud Discovery & Digital Twin Sync...");
    try {
      await apiService.discoverResources(accountId, true);
      await apiService.syncDigitalTwins(accountId);
      await apiService.syncKnowledgeGraph(accountId);
      await loadDashboardData();
      if (onAddToast) onAddToast("success", "Infrastructure state successfully synchronized!");
    } catch (err) {
      const msg = err.response?.data?.detail || err.message;
      if (onAddToast) onAddToast("error", "Discovery failed: " + msg);
    } finally {
      setDiscovering(false);
    }
  };

  const totalRes = resources.length;
  const healthyRes = resources.filter((r) => r.status?.toLowerCase() === "running" || r.status?.toLowerCase() === "available").length;
  const warningRes = resources.filter((r) => r.status?.toLowerCase() === "stopped" || r.status?.toLowerCase() === "degraded").length;
  const criticalRes = resources.filter((r) => r.status?.toLowerCase() === "terminated" || r.status?.toLowerCase() === "failed").length;

  const mockAlerts = [
    {
      id: "alt-101",
      severity: "warning",
      title: "Public Subnet Exposure Detected",
      resource: "subnet-01a4f (public-subnet-1)",
      description: "Inbound security group rule permits 0.0.0.0/0 on SSH port 22.",
      timestamp: "10 mins ago"
    },
    {
      id: "alt-102",
      severity: "info",
      title: "Digital Twin State Synchronized",
      resource: "PostgreSQL & Neo4j",
      description: "Successfully projected 8 cloud twin nodes and 7 topology edges.",
      timestamp: "25 mins ago"
    }
  ];

  return (
    <div className="page-wrapper">
      {/* Hero Header Section */}
      <div className="dashboard-hero card">
        <div className="hero-left">
          <span className="hero-greeting">GOOD EVENING, TWINOPS</span>
          <h1>Infrastructure Decision Command Center</h1>
          <p className="hero-subtitle">
            Autonomous multi-cloud digital twin monitoring, AI agent evaluation, and graph blast-radius intelligence.
          </p>
        </div>

        <div className="hero-right">
          <div className="hero-sync-info">
            <span className="sync-lbl">Last synchronized:</span>
            <span className="sync-val font-mono">{lastSyncTime}</span>
          </div>

          <button
            className="btn btn-primary hero-btn"
            onClick={handleTriggerDiscovery}
            disabled={discovering || !accountId}
          >
            <Zap size={16} className={discovering ? "spin" : ""} />
            <span>{discovering ? "Discovering & Syncing..." : "Trigger Discovery Sync"}</span>
          </button>
        </div>
      </div>

      {error && <ErrorState error={error} onRetry={loadDashboardData} />}

      {loading ? (
        <SkeletonGrid count={4} />
      ) : (
        <>
          {/* Metrics Row */}
          <div className="metrics-grid">
            <MetricCard
              title="Total Resources"
              value={totalRes}
              subtext="Discovered AWS & Azure"
              icon={Server}
              color="blue"
              badgeText={`${totalRes} Twins`}
              trend="↑ 8.4% this period"
            />
            <MetricCard
              title="Healthy State"
              value={healthyRes}
              subtext="Running & operational"
              icon={CheckCircle2}
              color="green"
              badgeText={`${totalRes > 0 ? Math.round((healthyRes/totalRes)*100) : 100}% SLA`}
              trend="● Normal SLA"
            />
            <MetricCard
              title="Warning Resources"
              value={warningRes}
              subtext="Stopped / Degraded state"
              icon={AlertTriangle}
              color="amber"
              badgeText="Attention Required"
            />
            <MetricCard
              title="Critical Hazards"
              value={criticalRes}
              subtext="Failed or terminated"
              icon={XCircle}
              color="red"
              badgeText="0 Outages"
            />
          </div>

          {/* Health Status & Multi-Cloud Coverage */}
          <HealthStatus resources={resources} />

          {/* Two-Column Grid: AI Recommendations & Recent Alerts */}
          <div className="dashboard-grid-2col">
            {/* AI Agent Recommendations */}
            <div className="card ai-card shadow-card">
              <div className="card-header-flex">
                <div className="flex-title">
                  <Bot size={20} className="text-purple" />
                  <h3>Multi-Agent AI Evaluations</h3>
                </div>
                <span className="badge badge-purple">Phase 4 Autonomous</span>
              </div>

              <div className="agent-eval-list">
                {agentResults.length === 0 ? (
                  <div className="empty-inline">
                    <p>No multi-agent evaluation run yet for this account.</p>
                    <button className="btn btn-secondary mt-2" onClick={loadDashboardData}>
                      <RefreshCw size={14} /> Run Multi-Agent Analysis
                    </button>
                  </div>
                ) : (
                  agentResults.map((agent) => (
                    <div key={agent.agent} className="agent-eval-item">
                      <div className="agent-item-header">
                        <span className="agent-name-tag">✦ {agent.agent?.toUpperCase()} AGENT</span>
                        <span className="agent-score">Score: <strong>{agent.score}/100</strong></span>
                      </div>
                      <p className="agent-recommendation">{agent.recommendation}</p>

                      <div className="confidence-progress-bar">
                        <div
                          className="confidence-fill"
                          style={{ width: `${Math.round((agent.confidence || 0.85)*100)}%` }}
                        ></div>
                      </div>

                      <div className="agent-item-footer">
                        <span>Confidence: {Math.round((agent.confidence || 0.85)*100)}%</span>
                        <span>LLM Provider: {agent.provider}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Active Alerts */}
            <div className="card shadow-card">
              <div className="card-header-flex">
                <div className="flex-title">
                  <AlertTriangle size={20} className="text-amber" />
                  <h3>Active Alerts & Incidents</h3>
                </div>
                <span className="badge badge-amber">{mockAlerts.length} Active</span>
              </div>

              <div className="alert-list-stack">
                {mockAlerts.map((alert) => (
                  <AlertCard key={alert.id} alert={alert} />
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default Dashboard;
