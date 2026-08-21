import React, { useState, useEffect } from "react";
import { Server, RefreshCw, Zap, ShieldCheck, Database, GitMerge, Clock, AlertTriangle, CheckCircle2 } from "lucide-react";
import ResourceTable from "../../components/ResourceTable/ResourceTable";
import { LoadingSpinner, ErrorState, EmptyState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";

const Resources = ({ accountId }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [resources, setResources] = useState([]);
  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState(null);
  const [syncStatus, setSyncStatus] = useState(null);

  useEffect(() => {
    fetchResourcesAndStatus();
  }, [accountId]);

  const fetchResourcesAndStatus = async () => {
    setLoading(true);
    setError(null);
    try {
      const [resData, statusData] = await Promise.all([
        accountId ? apiService.getResources({ cloud_account_id: accountId }) : apiService.getResources(),
        accountId ? apiService.getSyncStatus(accountId).catch(() => null) : null
      ]);
      setResources(resData || []);
      setSyncStatus(statusData);
    } catch (err) {
      console.error("Failed to load resources:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFullSync = async () => {
    if (!accountId) {
      alert("Please select or register a cloud account first.");
      return;
    }
    setSyncing(true);
    setSyncResult(null);
    try {
      const summary = await apiService.triggerSync(accountId, true);
      setSyncResult(summary);
      await fetchResourcesAndStatus();
    } catch (err) {
      alert("Cloud Synchronization failed: " + (err.response?.data?.message || err.message));
    } finally {
      setSyncing(false);
    }
  };

  if (loading) return <LoadingSpinner message="Fetching discovered cloud resources and sync status..." />;
  if (error) return <ErrorState error={error} onRetry={fetchResourcesAndStatus} />;

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Discovered Cloud Resources & Synchronization</h1>
          <p className="page-subtitle">Real-time cloud ingestion, PostgreSQL persistence & Neo4j Digital Twin projection</p>
        </div>

        <div className="dashboard-actions">
          <button className="btn btn-secondary" onClick={fetchResourcesAndStatus}>
            <RefreshCw size={16} />
            <span>Refresh State</span>
          </button>
          <button className="btn btn-primary" onClick={handleFullSync} disabled={syncing || !accountId}>
            <Zap size={16} className={syncing ? "spin" : ""} />
            <span>{syncing ? "Synchronizing Cloud..." : "Run Full Cloud Sync"}</span>
          </button>
        </div>
      </div>

      {/* Phase 9 Cloud Synchronization Status Control Panel */}
      {syncStatus && (
        <div className="card shadow-sm mb-4 border-primary-light">
          <div className="card-body p-4">
            <div className="d-flex justify-content-between align-items-center flex-wrap gap-3">
              <div>
                <div className="d-flex align-items-center gap-2 mb-1">
                  <span className={`badge ${syncStatus.provider === 'aws' ? 'bg-warning text-dark' : 'bg-info'}`}>
                    {syncStatus.provider.toUpperCase()} ACCOUNT
                  </span>
                  <span className="fw-semibold text-light">{syncStatus.account_name}</span>
                  {syncStatus.is_mock && <span className="badge bg-secondary">Demo Mode</span>}
                </div>
                <div className="text-muted small d-flex align-items-center gap-3 mt-1">
                  <span><Clock size={14} className="me-1" /> Last Sync: {syncStatus.last_synced_at ? new Date(syncStatus.last_synced_at).toLocaleString() : 'Never'}</span>
                  <span><Database size={14} className="me-1" /> {syncStatus.total_resources} Resources</span>
                  <span><GitMerge size={14} className="me-1" /> {syncStatus.total_digital_twins} Digital Twins</span>
                </div>
              </div>

              <div className="d-flex align-items-center gap-2">
                <span className={`badge ${syncStatus.status === 'synced' ? 'bg-success' : 'bg-secondary'}`}>
                  {syncStatus.status === 'synced' ? '✓ Synced & Idempotent' : 'Not Synced'}
                </span>
              </div>
            </div>

            {/* Sync Summary Result Banner */}
            {syncResult && (
              <div className="alert alert-success mt-3 mb-0 p-3 rounded-3 d-flex align-items-center justify-content-between">
                <div className="d-flex align-items-center gap-2">
                  <CheckCircle2 size={18} className="text-success" />
                  <div>
                    <strong>Sync Completed Successfully ({syncResult.duration_ms}ms)</strong>
                    <div className="small text-muted mt-1">
                      Discovered: {syncResult.resources_discovered} | Created: {syncResult.resources_created} | Updated: {syncResult.resources_updated} | Twins: {syncResult.twins_created} | Graph: {syncResult.neo4j_synced ? 'Neo4j Synced' : 'PostgreSQL Synced'}
                    </div>
                  </div>
                </div>
                {syncResult.warnings && syncResult.warnings.length > 0 && (
                  <span className="badge bg-warning text-dark">
                    <AlertTriangle size={12} className="me-1" /> {syncResult.warnings.length} Warning(s)
                  </span>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {resources.length === 0 ? (
        <EmptyState
          title="No Cloud Resources Discovered"
          message="Click 'Run Full Cloud Sync' to scan your connected cloud accounts and populate infrastructure resources."
          onRetry={handleFullSync}
        />
      ) : (
        <ResourceTable resources={resources} />
      )}
    </div>
  );
};

export default Resources;
