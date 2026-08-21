import React from "react";
import { AlertTriangle, AlertCircle, Info, CheckCircle2 } from "lucide-react";
import "./AlertCard.css";

const AlertCard = ({ alert }) => {
  const getIcon = (severity) => {
    switch ((severity || "").toLowerCase()) {
      case "critical":
        return <AlertCircle className="alert-icon critical" size={20} />;
      case "warning":
        return <AlertTriangle className="alert-icon warning" size={20} />;
      case "resolved":
        return <CheckCircle2 className="alert-icon resolved" size={20} />;
      default:
        return <Info className="alert-icon info" size={20} />;
    }
  };

  const getBadge = (severity) => {
    const s = (severity || "").toLowerCase();
    if (s === "critical") return <span className="badge badge-red">Critical</span>;
    if (s === "warning") return <span className="badge badge-amber">Warning</span>;
    if (s === "resolved") return <span className="badge badge-green">Resolved</span>;
    return <span className="badge badge-blue">Info</span>;
  };

  return (
    <div className={`alert-card severity-${(alert.severity || "info").toLowerCase()}`}>
      <div className="alert-header">
        <div className="alert-title-wrapper">
          {getIcon(alert.severity)}
          <div>
            <h4 className="alert-title">{alert.title || alert.description}</h4>
            <span className="alert-resource">{alert.resource || alert.resource_id || "System Topology"}</span>
          </div>
        </div>
        {getBadge(alert.severity)}
      </div>

      <p className="alert-body">{alert.message || alert.description}</p>

      <div className="alert-footer">
        <span className="alert-time">{alert.timestamp || alert.created_at || "Just now"}</span>
        <span className="alert-id">ID: {alert.id || alert.alert_id}</span>
      </div>
    </div>
  );
};

export default AlertCard;
