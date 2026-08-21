import React, { useState, useEffect } from "react";
import { GitFork, RefreshCw, ShieldAlert, Layers, Server, ArrowRight } from "lucide-react";
import { LoadingSpinner, ErrorState, EmptyState } from "../../components/Loading/Loading";
import { apiService } from "../../services/api";
import "./KnowledgeGraph.css";

const KnowledgeGraph = ({ accountId }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], relationships: [] });
  const [syncing, setSyncing] = useState(false);
  const [selectedNode, setSelectedNode] = useState(null);
  const [impactData, setImpactData] = useState(null);
  const [loadingImpact, setLoadingImpact] = useState(false);

  useEffect(() => {
    fetchGraph();
  }, [accountId]);

  const fetchGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      if (accountId) {
        const data = await apiService.getKnowledgeGraph(accountId);
        setGraphData(data || { nodes: [], relationships: [] });
        if (data?.nodes?.length > 0) {
          handleSelectNode(data.nodes[0]);
        }
      } else {
        setGraphData({ nodes: [], relationships: [] });
      }
    } catch (err) {
      console.error("Knowledge Graph error:", err);
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncGraph = async () => {
    if (!accountId) return;
    setSyncing(true);
    try {
      await apiService.syncKnowledgeGraph(accountId);
      await fetchGraph();
    } catch (err) {
      alert("Neo4j Graph Sync Failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setSyncing(false);
    }
  };

  const handleSelectNode = async (node) => {
    setSelectedNode(node);
    const twinId = node.id || node.twin_id || node.properties?.twin_id;
    if (twinId) {
      setLoadingImpact(true);
      try {
        const impact = await apiService.getImpactAnalysis(twinId);
        setImpactData(impact);
      } catch (iErr) {
        console.warn("Impact analysis fetch error:", iErr);
        setImpactData(null);
      } finally {
        setLoadingImpact(false);
      }
    }
  };

  if (loading) return <LoadingSpinner message="Querying Neo4j Analytical Knowledge Graph..." />;
  if (error) return <ErrorState error={error} onRetry={fetchGraph} />;

  const nodes = graphData.nodes || [];
  const relationships = graphData.relationships || [];

  return (
    <div className="page-wrapper">
      <div className="page-header">
        <div className="page-title-group">
          <h1>Knowledge Graph Infrastructure Topology</h1>
          <p className="page-subtitle">Graph database projection, dependency chains, and impact radius analysis (Phase 3)</p>
        </div>

        <div className="dashboard-actions">
          <button className="btn btn-primary" onClick={handleSyncGraph} disabled={syncing || !accountId}>
            <RefreshCw size={16} className={syncing ? "spin" : ""} />
            <span>{syncing ? "Syncing Neo4j..." : "Sync Neo4j Graph"}</span>
          </button>
        </div>
      </div>

      {nodes.length === 0 ? (
        <EmptyState
          title="No Knowledge Graph Nodes"
          message="Sync your cloud account resources to project digital twins into Neo4j graph nodes and dependency relationships."
          onRetry={handleSyncGraph}
        />
      ) : (
        <div className="graph-layout-grid">
          {/* Node List Sidebar */}
          <div className="card graph-sidebar">
            <div className="card-header-sm">
              <GitFork size={18} className="text-purple" />
              <h4>Graph Nodes ({nodes.length})</h4>
            </div>

            <div className="graph-node-list">
              {nodes.map((n, idx) => {
                const twinId = n.id || n.twin_id || n.properties?.twin_id;
                const isSelected = selectedNode && (selectedNode.id === n.id || selectedNode.twin_id === n.twin_id);
                return (
                  <div
                    key={twinId || idx}
                    className={`node-card-item ${isSelected ? "active" : ""}`}
                    onClick={() => handleSelectNode(n)}
                  >
                    <div className="node-item-top">
                      <span className="node-label font-semibold">{n.label || n.properties?.resource_name || twinId}</span>
                      <span className="badge badge-purple">{n.type || n.properties?.resource_type || "Resource"}</span>
                    </div>
                    <span className="node-sub font-mono">{twinId}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Graph Visualization Canvas & Impact Analysis */}
          <div className="graph-main-content">
            {/* Topological Canvas Visualization */}
            <div className="card graph-canvas-card">
              <div className="canvas-header">
                <h3>Topological Relationships Projection</h3>
                <span className="badge badge-blue">{relationships.length} Graph Edges</span>
              </div>

              <div className="canvas-nodes-flow">
                {relationships.length === 0 ? (
                  <p className="no-rels">No directional dependency edges projected in current account graph.</p>
                ) : (
                  relationships.map((rel, idx) => (
                    <div key={idx} className="flow-edge-card">
                      <div className="flow-node source">
                        <Server size={16} className="text-blue" />
                        <span>{rel.source_twin_id || rel.source}</span>
                      </div>
                      <div className="flow-line">
                        <span className="flow-rel-label">{rel.type || rel.relationship_type || "DEPENDS_ON"}</span>
                        <ArrowRight size={16} className="arrow-icon" />
                      </div>
                      <div className="flow-node target">
                        <Layers size={16} className="text-purple" />
                        <span>{rel.target_twin_id || rel.target}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Impact Analysis / Blast Radius Section */}
            {selectedNode && (
              <div className="card impact-card">
                <div className="impact-header">
                  <div className="flex-title">
                    <ShieldAlert size={20} className="text-amber" />
                    <h3>Impact Analysis & Blast Radius Assessment</h3>
                  </div>
                  <span className="badge badge-amber">Blast Radius</span>
                </div>

                {loadingImpact ? (
                  <p className="text-muted p-4">Calculating blast radius traversal in Neo4j...</p>
                ) : impactData ? (
                  <div className="impact-results">
                    <div className="impact-stat-grid">
                      <div className="impact-stat">
                        <span className="stat-num text-red">{impactData.affected_twins_count || impactData.blast_radius_count || 0}</span>
                        <span className="stat-lbl">Potentially Affected Twins</span>
                      </div>
                      <div className="impact-stat">
                        <span className="stat-num text-amber">{impactData.impact_score || impactData.risk_rating || "LOW"}</span>
                        <span className="stat-lbl">Failure Impact Severity</span>
                      </div>
                    </div>

                    <div className="impact-details-box">
                      <h4>Impact Radius Summary:</h4>
                      <p>{impactData.summary || `Simulated failure of node '${selectedNode.label || selectedNode.id}' will propagate to downstream dependent application services.`}</p>
                    </div>
                  </div>
                ) : (
                  <p className="text-muted p-4">Select a graph node above to trigger instant blast radius calculation.</p>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default KnowledgeGraph;
