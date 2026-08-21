import React, { useState } from "react";
import { AlertTriangle, Filter, CheckCircle2, ShieldAlert } from "lucide-react";
import AlertCard from "../../components/AlertCard/AlertCard";
import "./Alerts.css";

const Alerts = () => {
  const [severityFilter, setSeverityFilter] = useState("all");

  const alertsData = [
    {
      id: "alt-201",
      severity: "critical",
      title: "Single Point of Failure (SPOF) Detected",
      resource: "aws_db_instance.db-prod-1 (MySQL)",
      description: "Database instance is deployed without multi-AZ replication in region 'us-east-1'. High outage risk.",
      timestamp: "5 mins ago"
    },
    {
      id: "alt-202",
      severity: "warning",
      title: "Public Subnet SSH Exposure",
      resource: "aws_security_group.sg-web-public",
      description: "Inbound SSH port 22 allows 0.0.0.0/0 traffic access.",
      timestamp: "18 mins ago"
    },
    {
      id: "alt-203",
      severity: "warning",
      title: "High Latency SLA Threshold Exceeded",
      resource: "azure_vm.app-vm-eastus",
      description: "Estimated network latency of 78ms exceeds standard 50ms requirement.",
      timestamp: "45 mins ago"
    },
    {
      id: "alt-204",
      severity: "info",
      title: "Digital Twin Topology Projection Completed",
      resource: "PostgreSQL & Neo4j",
      description: "Successfully synchronized 8 cloud twin nodes and 7 topology edges.",
      timestamp: "1 hour ago"
    },
    {
      id: "alt-205",
      severity: "resolved",
      title: "Storage Volume S3 Encryption Enforced",
      resource: "aws_s3_bucket.sec-audit-logs",
      description: "Server-side encryption AES-256 enabled automatically.",
      timestamp: "2 hours ago"
    }
  ];

  const filteredAlerts = severityFilter === "all"
    ? alertsData
    : alertsData.filter((a) => a.severity.toLowerCase() === severityFilter.toLowerCase());

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Alerts & Infrastructure Incidents</h1>
          <p className="page-subtitle">Real-time hazard notifications, security posture issues & digital twin state alerts</p>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="alerts-filter-bar">
        {["all", "critical", "warning", "info", "resolved"].map((sev) => (
          <button
            key={sev}
            className={`sev-btn ${sev} ${severityFilter === sev ? "active" : ""}`}
            onClick={() => setSeverityFilter(sev)}
          >
            {sev.toUpperCase()} ({sev === "all" ? alertsData.length : alertsData.filter((a) => a.severity === sev).length})
          </button>
        ))}
      </div>

      {/* Alerts Grid */}
      <div className="alerts-grid">
        {filteredAlerts.map((alert) => (
          <AlertCard key={alert.id} alert={alert} />
        ))}
      </div>
    </div>
  );
};

export default Alerts;
