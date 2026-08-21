import React, { useState, useEffect } from "react";
import { Bot, DollarSign, Activity, ShieldCheck, HeartPulse, Play, CheckCircle2, AlertTriangle } from "lucide-react";
import { LoadingSpinner, ErrorState, EmptyState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";
import "./Agents.css";

const Agents = ({ accountId }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [agentHealth, setAgentHealth] = useState(null);
  const [analysisResults, setAnalysisResults] = useState([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [activeTab, setActiveTab] = useState("all");

  useEffect(() => {
    fetchAgentHealthAndRun();
  }, [accountId]);

  const fetchAgentHealthAndRun = async () => {
    setLoading(true);
    setError(null);
    try {
      const health = await apiService.getAgentHealth();
      setAgentHealth(health);

      if (accountId) {
        const data = await apiService.analyzeInfrastructure({
          cloud_account_id: accountId,
          candidate_providers: ["aws"],
          candidate_regions: ["us-east-1"]
        });
        setAnalysisResults(data.results || []);
      }
    } catch (err) {
      console.error("Agents page error:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (!accountId) {
      alert("Select a cloud account first.");
      return;
    }
    setAnalyzing(true);
    try {
      const data = await apiService.analyzeInfrastructure({
        cloud_account_id: accountId,
        candidate_providers: ["aws"],
        candidate_regions: ["us-east-1"]
      });
      setAnalysisResults(data.results || []);
    } catch (err) {
      alert("Analysis failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setAnalyzing(false);
    }
  };

  const getAgentIcon = (agentName) => {
    switch ((agentName || "").toLowerCase()) {
      case "cost":
        return <DollarSign className="agent-type-icon cost" size={22} />;
      case "performance":
        return <Activity className="agent-type-icon performance" size={22} />;
      case "security":
        return <ShieldCheck className="agent-type-icon security" size={22} />;
      case "reliability":
        return <HeartPulse className="agent-type-icon reliability" size={22} />;
      default:
        return <Bot className="agent-type-icon default" size={22} />;
    }
  };

  if (loading) return <LoadingSpinner message="Querying Multi-Agent AI Decision Layer..." />;
  if (error) return <ErrorState error={error} onRetry={fetchAgentHealthAndRun} />;

  const filteredResults = activeTab === "all"
    ? analysisResults
    : analysisResults.filter((r) => r.agent?.toLowerCase() === activeTab);

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Multi-Agent AI Decision Layer</h1>
          <p className="page-subtitle">Autonomous evaluations across Cost, Performance, Security & Reliability (Phase 4)</p>
        </div>

        <div className="dashboard-actions">
          <button className="btn btn-primary" onClick={handleRunAnalysis} disabled={analyzing || !accountId}>
            <Play size={16} className={analyzing ? "spin" : ""} />
            <span>{analyzing ? "Analyzing Infrastructure..." : "Run Multi-Agent Evaluation"}</span>
          </button>
        </div>
      </div>

      {/* Agent Health Header Banner */}
      <div className="card agent-health-banner">
        <div className="banner-status-item">
          <Bot size={20} className="text-purple" />
          <div>
            <span className="banner-lbl">Agent Orchestrator</span>
            <span className="banner-val text-green">Online & Ready</span>
          </div>
        </div>

        <div className="banner-status-item">
          <span className="banner-lbl">LLM Provider Mode</span>
          <span className="banner-val font-mono text-cyan">{agentHealth?.llm_provider?.toUpperCase() || "MOCK"}</span>
        </div>

        <div className="banner-status-item">
          <span className="banner-lbl">Agents Active</span>
          <span className="banner-val font-mono">4 Specialized Agents</span>
        </div>
      </div>

      {/* Agent Tabs */}
      <div className="agent-tabs-row">
        {["all", "cost", "performance", "security", "reliability"].map((tab) => (
          <button
            key={tab}
            className={`tab-btn ${activeTab === tab ? "active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab.toUpperCase()} AGENTS
          </button>
        ))}
      </div>

      {/* Agent Results List */}
      {filteredResults.length === 0 ? (
        <EmptyState
          title="No Agent Evaluation Results"
          message="Run a multi-agent evaluation to generate independent analytical insights across cost, performance, security, and reliability."
          onRetry={handleRunAnalysis}
        />
      ) : (
        <div className="agent-cards-grid">
          {filteredResults.map((result) => (
            <div key={result.agent} className="card agent-result-card">
              <div className="agent-result-header">
                <div className="agent-title-box">
                  {getAgentIcon(result.agent)}
                  <div>
                    <h3>{result.agent?.toUpperCase()} AGENT</h3>
                    <span className="font-mono text-muted">Status: {result.status}</span>
                  </div>
                </div>

                <div className="score-badge-box">
                  <span className="agent-score-val">{result.score}/100</span>
                  <span className="score-label">Category Score</span>
                </div>
              </div>

              <div className="agent-recommendation-box">
                <h4>Recommendation:</h4>
                <p>{result.recommendation}</p>
              </div>

              <div className="agent-reasoning-box">
                <h4>Analysis Reasoning:</h4>
                <p>{result.reasoning}</p>
              </div>

              {/* Evidence Section */}
              {result.evidence && result.evidence.length > 0 && (
                <div className="agent-section">
                  <h4>Evidence Checklist:</h4>
                  <ul className="evidence-list">
                    {result.evidence.map((ev, idx) => (
                      <li key={idx} className="evidence-item">
                        <CheckCircle2 size={14} className="text-green" />
                        <span>Source: <strong>{ev.source}</strong> ({ev.field_or_relationship}: {String(ev.value)})</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Risks Section */}
              {result.risks && result.risks.length > 0 && (
                <div className="agent-section">
                  <h4>Identified Risks:</h4>
                  <ul className="risks-list">
                    {result.risks.map((risk, idx) => (
                      <li key={idx} className="risk-item">
                        <AlertTriangle size={14} className="text-amber" />
                        <span>{risk}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="agent-card-footer">
                <span>Confidence: <strong>{Math.round((result.confidence || 0.85) * 100)}%</strong></span>
                <span>Execution Provider: <strong>{result.provider}</strong></span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default Agents;
