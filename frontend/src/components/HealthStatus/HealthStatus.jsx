import React from "react";
import { CheckCircle2, AlertTriangle, XCircle, Cloud, Activity } from "lucide-react";
import "./HealthStatus.css";

const HealthStatus = ({ resources = [] }) => {
  const total = resources.length;
  const running = resources.filter((r) => r.status?.toLowerCase() === "running" || r.status?.toLowerCase() === "available").length;
  const warning = resources.filter((r) => r.status?.toLowerCase() === "stopped" || r.status?.toLowerCase() === "degraded").length;
  const critical = resources.filter((r) => r.status?.toLowerCase() === "terminated" || r.status?.toLowerCase() === "failed").length;

  const awsCount = resources.filter((r) => r.provider?.toLowerCase() === "aws").length;
  const azureCount = resources.filter((r) => r.provider?.toLowerCase() === "azure").length;

  const healthScore = total > 0 ? Math.round((running / total) * 100) : 100;
  const strokeDashoffset = 283 - (283 * healthScore) / 100;

  return (
    <div className="card health-status-card">
      <div className="health-card-header">
        <div>
          <div className="flex-title">
            <Activity size={20} className="text-green" />
            <h3>System Health & Multi-Cloud Coverage</h3>
          </div>
          <p className="card-subtitle">Real-time status breakdown of normalized Digital Twin resources</p>
        </div>

        <div className="health-live-tag live-pulse">
          <span className="live-pulse-dot"></span>
          <span>SYSTEM OPERATIONAL</span>
        </div>
      </div>

      <div className="health-content-grid">
        {/* Circular SLA Gauge */}
        <div className="circular-gauge-container">
          <svg className="gauge-svg" viewBox="0 0 100 100">
            <circle className="gauge-bg" cx="50" cy="50" r="45" />
            <circle
              className="gauge-progress"
              cx="50"
              cy="50"
              r="45"
              style={{ strokeDashoffset }}
            />
          </svg>
          <div className="gauge-inner-text">
            <span className="gauge-score font-mono">{healthScore}%</span>
            <span className="gauge-label">Health SLA</span>
          </div>
        </div>

        {/* Status Breakdowns */}
        <div className="health-status-breakdown">
          <div className="health-metrics-row">
            <div className="health-item green">
              <CheckCircle2 size={18} />
              <div className="health-item-info">
                <span className="health-item-val font-mono">{running}</span>
                <span className="health-item-lbl">Healthy / Running</span>
              </div>
            </div>

            <div className="health-item amber">
              <AlertTriangle size={18} />
              <div className="health-item-info">
                <span className="health-item-val font-mono">{warning}</span>
                <span className="health-item-lbl">Warning / Stopped</span>
              </div>
            </div>

            <div className="health-item red">
              <XCircle size={18} />
              <div className="health-item-info">
                <span className="health-item-val font-mono">{critical}</span>
                <span className="health-item-lbl">Critical / Failed</span>
              </div>
            </div>
          </div>

          {/* Provider Coverage Bar */}
          <div className="provider-distribution">
            <div className="provider-bar-header">
              <span className="dist-title">Multi-Cloud Topology Footprint</span>
              <span className="dist-meta">AWS: {awsCount} | Azure: {azureCount}</span>
            </div>
            <div className="provider-progress-bar">
              <div
                className="bar-segment aws"
                style={{ width: `${total > 0 ? (awsCount / total) * 100 : 50}%` }}
                title={`AWS: ${awsCount} resources`}
              ></div>
              <div
                className="bar-segment azure"
                style={{ width: `${total > 0 ? (azureCount / total) * 100 : 50}%` }}
                title={`Azure: ${azureCount} resources`}
              ></div>
            </div>
            <div className="provider-legend">
              <div className="legend-item"><span className="legend-dot aws"></span> AWS ({total > 0 ? Math.round((awsCount/total)*100) : 0}%)</div>
              <div className="legend-item"><span className="legend-dot azure"></span> Azure ({total > 0 ? Math.round((azureCount/total)*100) : 0}%)</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HealthStatus;
