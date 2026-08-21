import React, { useState, useEffect } from "react";
import { Server, RefreshCw, Plus, Zap } from "lucide-react";
import ResourceTable from "../../components/ResourceTable/ResourceTable";
import { LoadingSpinner, ErrorState, EmptyState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";

const Resources = ({ accountId }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [resources, setResources] = useState([]);
  const [discovering, setDiscovering] = useState(false);

  useEffect(() => {
    fetchResources();
  }, [accountId]);

  const fetchResources = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = accountId
        ? await apiService.getResources({ cloud_account_id: accountId })
        : await apiService.getResources();
      setResources(data || []);
    } catch (err) {
      console.error("Failed to load resources:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleDiscover = async () => {
    if (!accountId) {
      alert("Please select or create a cloud account first.");
      return;
    }
    setDiscovering(true);
    try {
      await apiService.discoverResources(accountId, true);
      await fetchResources();
    } catch (err) {
      alert("Discovery failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setDiscovering(false);
    }
  };

  if (loading) return <LoadingSpinner message="Fetching discovered cloud resources..." />;
  if (error) return <ErrorState error={error} onRetry={fetchResources} />;

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Discovered Cloud Resources</h1>
          <p className="page-subtitle">Unified schema normalized resources across AWS EC2, S3, VPC & Azure VMs</p>
        </div>

        <div className="dashboard-actions">
          <button className="btn btn-secondary" onClick={fetchResources}>
            <RefreshCw size={16} />
            <span>Refresh Table</span>
          </button>
          <button className="btn btn-primary" onClick={handleDiscover} disabled={discovering || !accountId}>
            <Zap size={16} className={discovering ? "spin" : ""} />
            <span>{discovering ? "Discovering..." : "Run Resource Discovery"}</span>
          </button>
        </div>
      </div>

      {resources.length === 0 ? (
        <EmptyState
          title="No Cloud Resources Discovered"
          message="Click 'Run Resource Discovery' to scan your connected cloud accounts and populate infrastructure resources."
          onRetry={handleDiscover}
        />
      ) : (
        <ResourceTable resources={resources} />
      )}
    </div>
  );
};

export default Resources;
