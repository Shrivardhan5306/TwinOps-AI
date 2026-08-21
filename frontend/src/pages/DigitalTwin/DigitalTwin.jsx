import React, { useState, useEffect } from "react";
import { Layers, RefreshCw, GitCommit, Network, Cpu, Database, CheckCircle2 } from "lucide-react";
import { LoadingSpinner, ErrorState, EmptyState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";
import "./DigitalTwin.css";

const DigitalTwin = ({ accountId }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [twins, setTwins] = useState([]);
  const [topology, setTopology] = useState(null);
  const [syncing, setSyncing] = useState(false);
  const [selectedTwin, setSelectedTwin] = useState(null);

  useEffect(() => {
    fetchTwinData();
  }, [accountId]);

  const fetchTwinData = async () => {
    setLoading(true);
    setError(null);
    try {
      const twinData = accountId
        ? await apiService.getDigitalTwins({ cloud_account_id: accountId })
        : await apiService.getDigitalTwins();
      setTwins(twinData || []);

      if (twinData && twinData.length > 0) {
        setSelectedTwin(twinData[0]);
      }

      if (accountId) {
        try {
          const topoData = await apiService.getTopology(accountId);
          setTopology(topoData);
        } catch (tErr) {
          console.warn("Topology loading warning:", tErr);
        }
      }
    } catch (err) {
      console.error("Digital Twin load error:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncTwins = async () => {
    if (!accountId) return;
    setSyncing(true);
    try {
      await apiService.syncDigitalTwins(accountId);
      await fetchTwinData();
    } catch (err) {
      alert("Twin Sync Failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setSyncing(false);
    }
  };

  if (loading) return <LoadingSpinner message="Loading Digital Twin state models..." />;
  if (error) return <ErrorState error={error} onRetry={fetchTwinData} />;

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Digital Twin Layer</h1>
          <p className="page-subtitle">Structured state representation & topological relationship modeling (Phase 2)</p>
        </div>

        <div className="dashboard-actions">
          <button className="btn btn-primary" onClick={handleSyncTwins} disabled={syncing || !accountId}>
            <RefreshCw size={16} className={syncing ? "spin" : ""} />
            <span>{syncing ? "Syncing Twins..." : "Sync Digital Twins"}</span>
          </button>
        </div>
      </div>

      {twins.length === 0 ? (
        <EmptyState
          title="No Digital Twins Found"
          message="Sync resources to generate Digital Twin representations for your cloud accounts."
          onRetry={handleSyncTwins}
        />
      ) : (
        <div className="twin-layout-grid">
          {/* Twin Selector List */}
          <div className="twin-sidebar-card card">
            <div className="card-header-sm">
              <Layers size={18} className="text-blue" />
              <h4>Digital Twins ({twins.length})</h4>
            </div>

            <div className="twin-item-list">
              {twins.map((t) => (
                <div
                  key={t.twin_id}
                  className={`twin-list-item ${selectedTwin?.twin_id === t.twin_id ? "active" : ""}`}
                  onClick={() => setSelectedTwin(t)}
                >
                  <div className="twin-item-top">
                    <span className="twin-name">{t.resource_name || t.twin_id}</span>
                    <span className="badge badge-blue">{t.resource_type}</span>
                  </div>
                  <div className="twin-item-meta">
                    <span>{t.provider?.toUpperCase()} • {t.region}</span>
                    <span className="status-dot green" title="Synced"></span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Twin Details View */}
          {selectedTwin && (
            <div className="twin-details-card card">
              <div className="twin-details-header">
                <div className="header-meta font-mono text-muted">{selectedTwin.twin_id}</div>
                <h2>{selectedTwin.resource_name || selectedTwin.twin_id}</h2>
                <div className="header-badges">
                  <span className="badge badge-purple">{selectedTwin.resource_type}</span>
                  <span className="badge badge-green"><CheckCircle2 size={12} /> Sync State: {selectedTwin.sync_status || "Active"}</span>
                  <span className="badge badge-blue">Hash: {selectedTwin.state_hash ? selectedTwin.state_hash.substring(0, 10) : "N/A"}</span>
                </div>
              </div>

              <div className="twin-specs-grid">
                <div className="spec-box">
                  <Cpu size={18} className="text-blue" />
                  <div className="spec-info">
                    <span className="spec-lbl">Provider & Region</span>
                    <span className="spec-val">{selectedTwin.provider?.toUpperCase()} ({selectedTwin.region})</span>
                  </div>
                </div>

                <div className="spec-box">
                  <Database size={18} className="text-purple" />
                  <div className="spec-info">
                    <span className="spec-lbl">Resource ID</span>
                    <span className="spec-val font-mono">{selectedTwin.resource_id}</span>
                  </div>
                </div>

                <div className="spec-box">
                  <GitCommit size={18} className="text-green" />
                  <div className="spec-info">
                    <span className="spec-lbl">Last Synced</span>
                    <span className="spec-val">{selectedTwin.last_synced || "Just now"}</span>
                  </div>
                </div>
              </div>

              {/* Relationship Graph Preview */}
              <div className="twin-relationships-section">
                <h3>Topology Relationships</h3>
                <div className="relationships-list">
                  {(!selectedTwin.relationships || selectedTwin.relationships.length === 0) ? (
                    <p className="no-rels">No explicit outgoing topology links defined for this twin.</p>
                  ) : (
                    selectedTwin.relationships.map((rel, idx) => (
                      <div key={idx} className="relationship-chip">
                        <span className="rel-source">{selectedTwin.resource_name || selectedTwin.twin_id}</span>
                        <span className="rel-arrow">── {rel.relationship_type || rel.type || "USES"} ──►</span>
                        <span className="rel-target">{rel.target_twin_id || rel.target_resource_id}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Raw State Attributes */}
              <div className="twin-raw-state">
                <h3>State Configuration Attributes</h3>
                <pre className="json-code">
                  {JSON.stringify(selectedTwin.state_data || selectedTwin.configuration || {}, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default DigitalTwin;
