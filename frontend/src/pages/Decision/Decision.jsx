import React, { useState } from "react";
import { Sliders, Award, CheckCircle2, AlertTriangle, ShieldCheck, DollarSign, Activity, Zap } from "lucide-react";
import { LoadingSpinner, ErrorState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";
import "./Decision.css";

const Decision = ({ accountId }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [decisionResult, setDecisionResult] = useState(null);

  const [form, setForm] = useState({
    application_name: "Payment Gateway Service",
    cpu_required: 4.0,
    memory_required: 16.0,
    storage_required: 100.0,
    expected_requests: 500,
    latency_requirement: 50.0,
    availability_requirement: 99.9,
    budget_limit: 500.0,
    security_level: "high",
    sustainability_priority: "high"
  });

  const handleChange = (e) => {
    const { name, value, type } = e.target;
    setForm({
      ...form,
      [name]: type === "number" ? parseFloat(value) : value
    });
  };

  const handleEvaluate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const payload = {
        requirements: {
          ...form,
          cloud_account_id: accountId || undefined
        },
        candidate_providers: ["AWS", "Azure", "GCP"]
      };

      const result = await apiService.evaluateDecision(payload);
      setDecisionResult(result);
    } catch (err) {
      console.error("Decision evaluation error:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Multi-Cloud Decision Intelligence Engine</h1>
          <p className="page-subtitle">Adaptive multi-criteria candidate evaluation & explainable AI deployment recommendations (Phase 5)</p>
        </div>
      </div>

      <div className="decision-layout-grid">
        {/* Requirements Input Form */}
        <div className="card form-card">
          <div className="card-header-flex">
            <div className="flex-title">
              <Sliders size={20} className="text-blue" />
              <h3>Deployment Requirements</h3>
            </div>
            <span className="badge badge-blue">Input Spec</span>
          </div>

          <form onSubmit={handleEvaluate} className="decision-form">
            <div className="form-group">
              <label>Application Name</label>
              <input
                type="text"
                name="application_name"
                value={form.application_name}
                onChange={handleChange}
                required
              />
            </div>

            <div className="form-row-2">
              <div className="form-group">
                <label>CPU Cores</label>
                <input
                  type="number"
                  step="0.5"
                  name="cpu_required"
                  value={form.cpu_required}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-group">
                <label>RAM (GB)</label>
                <input
                  type="number"
                  step="1"
                  name="memory_required"
                  value={form.memory_required}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            <div className="form-row-2">
              <div className="form-group">
                <label>Storage (GB)</label>
                <input
                  type="number"
                  name="storage_required"
                  value={form.storage_required}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-group">
                <label>Max Budget ($/mo)</label>
                <input
                  type="number"
                  name="budget_limit"
                  value={form.budget_limit}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>

            <div className="form-row-2">
              <div className="form-group">
                <label>Target Latency (ms)</label>
                <input
                  type="number"
                  name="latency_requirement"
                  value={form.latency_requirement}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-group">
                <label>Security Level</label>
                <select name="security_level" value={form.security_level} onChange={handleChange}>
                  <option value="standard">Standard</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>
                </select>
              </div>
            </div>

            <button type="submit" className="btn btn-primary btn-full mt-2" disabled={loading}>
              <Zap size={16} className={loading ? "spin" : ""} />
              <span>{loading ? "Evaluating Candidates..." : "Run Multi-Criteria Evaluation"}</span>
            </button>
          </form>
        </div>

        {/* Evaluation Output Section */}
        <div className="decision-results-container">
          {error && <ErrorState error={error} onRetry={() => setError(null)} />}

          {loading ? (
            <LoadingSpinner message="Evaluating candidates across AWS, Azure, and GCP..." />
          ) : decisionResult ? (
            <div className="results-stack">
              {/* Recommended Winner Card */}
              <div className="card winner-card">
                <div className="winner-header">
                  <div className="winner-title-box">
                    <Award size={28} className="text-amber" />
                    <div>
                      <span className="winner-label">RECOMMENDED PROVIDER</span>
                      <h2>{decisionResult.recommended_provider} ({decisionResult.recommended_region})</h2>
                    </div>
                  </div>

                  <div className="winner-score-badge">
                    <span className="winner-score-num">{decisionResult.final_score}/100</span>
                    <span className="score-label">Decision Score</span>
                  </div>
                </div>

                <p className="winner-summary">{decisionResult.explanation?.summary}</p>

                {/* Category Scores Breakdown */}
                <div className="category-scores-row">
                  <div className="score-chip">
                    <span className="chip-lbl">Cost</span>
                    <span className="chip-val">{decisionResult.category_scores?.cost_score}</span>
                  </div>
                  <div className="score-chip">
                    <span className="chip-lbl">Performance</span>
                    <span className="chip-val">{decisionResult.category_scores?.performance_score}</span>
                  </div>
                  <div className="score-chip">
                    <span className="chip-lbl">Security</span>
                    <span className="chip-val">{decisionResult.category_scores?.security_score}</span>
                  </div>
                  <div className="score-chip">
                    <span className="chip-lbl">Reliability</span>
                    <span className="chip-val">{decisionResult.category_scores?.reliability_score}</span>
                  </div>
                  <div className="score-chip">
                    <span className="chip-lbl">Sustainability</span>
                    <span className="chip-val">{decisionResult.category_scores?.sustainability_score}</span>
                  </div>
                </div>
              </div>

              {/* Explainable AI Report Card */}
              <div className="card report-card">
                <h3>Explainable AI Report</h3>

                <div className="report-section">
                  <h4>Why {decisionResult.recommended_provider} Won:</h4>
                  <ul className="explain-list">
                    {decisionResult.explanation?.why_won?.map((item, idx) => (
                      <li key={idx}><CheckCircle2 size={15} className="text-green" /> <span>{item}</span></li>
                    ))}
                  </ul>
                </div>

                {decisionResult.explanation?.why_alternatives_rejected && (
                  <div className="report-section">
                    <h4>Why Alternatives Were Rejected:</h4>
                    {Object.entries(decisionResult.explanation.why_alternatives_rejected).map(([provider, reasons]) => (
                      <div key={provider} className="rejected-box">
                        <span className="rejected-name">{provider}</span>
                        <ul className="explain-list">
                          {reasons.map((r, rIdx) => (
                            <li key={rIdx}><AlertTriangle size={14} className="text-amber" /> <span>{r}</span></li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="card placeholder-card">
              <Sliders size={40} className="text-muted mb-2" />
              <h3>Ready to Evaluate Deployment Options</h3>
              <p className="text-muted">Fill in application requirements on the left and click 'Run Multi-Criteria Evaluation' to score AWS, Azure, and GCP candidates.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Decision;
