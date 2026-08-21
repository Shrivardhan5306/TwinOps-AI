import React, { useState } from "react";
import { Search, Filter, Eye, Server, Info, X } from "lucide-react";
import "./ResourceTable.css";

const ResourceTable = ({ resources = [], onSelectResource }) => {
  const [searchTerm, setSearchTerm] = useState("");
  const [providerFilter, setProviderFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");
  const [selectedDetail, setSelectedDetail] = useState(null);

  // Filter resources
  const filtered = resources.filter((res) => {
    const nameMatch =
      (res.name || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      (res.resource_id || "").toLowerCase().includes(searchTerm.toLowerCase());
    const providerMatch =
      providerFilter === "all" || (res.provider || "").toLowerCase() === providerFilter.toLowerCase();
    const typeMatch =
      typeFilter === "all" || (res.resource_type || "").toLowerCase() === typeFilter.toLowerCase();
    return nameMatch && providerMatch && typeMatch;
  });

  const getStatusBadge = (status) => {
    const s = (status || "").toLowerCase();
    if (s === "running" || s === "available" || s === "succeeded") {
      return <span className="badge badge-green"><span className="status-dot green"></span> Running</span>;
    }
    if (s === "stopped" || s === "degraded") {
      return <span className="badge badge-amber"><span className="status-dot amber"></span> Stopped</span>;
    }
    return <span className="badge badge-red"><span className="status-dot red"></span> Critical</span>;
  };

  const resourceTypes = Array.from(new Set(resources.map((r) => r.resource_type).filter(Boolean)));

  return (
    <div className="resource-table-wrapper">
      {/* Controls Bar */}
      <div className="table-controls-bar">
        <div className="search-box">
          <Search size={16} className="search-icon" />
          <input
            type="text"
            placeholder="Search by ID, name, or tag..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div className="filter-group">
          <div className="filter-item">
            <Filter size={14} />
            <span>Provider:</span>
            <select value={providerFilter} onChange={(e) => setProviderFilter(e.target.value)}>
              <option value="all">All Providers</option>
              <option value="aws">AWS</option>
              <option value="azure">Azure</option>
            </select>
          </div>

          <div className="filter-item">
            <span>Type:</span>
            <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
              <option value="all">All Types</option>
              {resourceTypes.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Table Container */}
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Resource ID</th>
              <th>Name</th>
              <th>Type</th>
              <th>Provider</th>
              <th>Region</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={7} className="empty-table-cell">
                  No cloud resources found matching criteria.
                </td>
              </tr>
            ) : (
              filtered.map((res) => (
                <tr key={res.id || res.resource_id}>
                  <td className="font-mono text-blue">{res.resource_id}</td>
                  <td className="font-semibold">{res.name || "N/A"}</td>
                  <td>
                    <span className="badge badge-purple">{res.resource_type}</span>
                  </td>
                  <td>
                    <span className={`provider-chip ${res.provider?.toLowerCase()}`}>
                      {res.provider?.toUpperCase()}
                    </span>
                  </td>
                  <td className="text-secondary">{res.region || "us-east-1"}</td>
                  <td>{getStatusBadge(res.status)}</td>
                  <td>
                    <button
                      className="btn-icon"
                      onClick={() => setSelectedDetail(res)}
                      title="View Details"
                    >
                      <Eye size={16} />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Resource Detail Modal */}
      {selectedDetail && (
        <div className="modal-backdrop" onClick={() => setSelectedDetail(null)}>
          <div className="modal-content card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title-group">
                <Server size={20} className="text-blue" />
                <div>
                  <h3>{selectedDetail.name || selectedDetail.resource_id}</h3>
                  <span className="font-mono text-muted">{selectedDetail.resource_id}</span>
                </div>
              </div>
              <button className="btn-close" onClick={() => setSelectedDetail(null)}>
                <X size={18} />
              </button>
            </div>

            <div className="modal-body">
              <div className="detail-grid">
                <div className="detail-field">
                  <span className="detail-label">Provider</span>
                  <span className="detail-value font-semibold">{selectedDetail.provider?.toUpperCase()}</span>
                </div>
                <div className="detail-field">
                  <span className="detail-label">Resource Type</span>
                  <span className="detail-value">{selectedDetail.resource_type}</span>
                </div>
                <div className="detail-field">
                  <span className="detail-label">Region</span>
                  <span className="detail-value">{selectedDetail.region}</span>
                </div>
                <div className="detail-field">
                  <span className="detail-label">Status</span>
                  <span className="detail-value">{getStatusBadge(selectedDetail.status)}</span>
                </div>
              </div>

              <div className="detail-section">
                <h4>Configuration Payload</h4>
                <pre className="json-code">
                  {JSON.stringify(selectedDetail.configuration || selectedDetail.resource_metadata || {}, null, 2)}
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ResourceTable;
