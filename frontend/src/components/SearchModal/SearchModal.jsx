import React, { useState, useEffect } from "react";
import { Search, Server, Layers, Bot, AlertTriangle, ArrowRight, X } from "lucide-react";
import { useNavigate } from "react-router-dom";
import "./SearchModal.css";

const SearchModal = ({ isOpen, onClose, resources = [] }) => {
  const [query, setQuery] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (isOpen) onClose();
        else setQuery("");
      }
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const filteredResources = resources.filter(
    (r) =>
      (r.name || "").toLowerCase().includes(query.toLowerCase()) ||
      (r.resource_id || "").toLowerCase().includes(query.toLowerCase()) ||
      (r.resource_type || "").toLowerCase().includes(query.toLowerCase())
  );

  const quickNavs = [
    { label: "Dashboard Overview", path: "/", icon: Server, cat: "Navigation" },
    { label: "Cloud Resources", path: "/resources", icon: Server, cat: "Navigation" },
    { label: "Digital Twin Topology", path: "/digital-twin", icon: Layers, cat: "Navigation" },
    { label: "AI Agent Intelligence", path: "/agents", icon: Bot, cat: "Navigation" },
    { label: "Decision Engine Evaluator", path: "/decision", icon: Bot, cat: "Navigation" },
    { label: "Active Incidents & Alerts", path: "/alerts", icon: AlertTriangle, cat: "Navigation" }
  ];

  const handleSelectNav = (path) => {
    navigate(path);
    onClose();
  };

  return (
    <div className="search-modal-backdrop" onClick={onClose}>
      <div className="search-modal-card card" onClick={(e) => e.stopPropagation()}>
        <div className="search-input-box">
          <Search size={18} className="search-modal-icon" />
          <input
            type="text"
            placeholder="Type a command or search infrastructure resources... (ESC to close)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            autoFocus
          />
          <button className="search-close-btn" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div className="search-results-section">
          {query.trim() === "" ? (
            <div className="search-category">
              <span className="category-title">Quick Navigation</span>
              <div className="search-results-list">
                {quickNavs.map((nav) => {
                  const Icon = nav.icon;
                  return (
                    <div
                      key={nav.path}
                      className="search-result-item"
                      onClick={() => handleSelectNav(nav.path)}
                    >
                      <div className="item-icon-title">
                        <Icon size={16} className="text-blue" />
                        <span>{nav.label}</span>
                      </div>
                      <ArrowRight size={14} className="text-muted" />
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="search-category">
              <span className="category-title">Discovered Infrastructure ({filteredResources.length})</span>
              <div className="search-results-list">
                {filteredResources.length === 0 ? (
                  <p className="no-search-results">No resources found matching "{query}"</p>
                ) : (
                  filteredResources.slice(0, 6).map((res) => (
                    <div
                      key={res.resource_id}
                      className="search-result-item"
                      onClick={() => handleSelectNav("/resources")}
                    >
                      <div className="item-icon-title">
                        <Server size={16} className="text-purple" />
                        <div>
                          <div className="search-item-main">{res.name || res.resource_id}</div>
                          <div className="search-item-sub">{res.resource_type} • {res.provider?.toUpperCase()}</div>
                        </div>
                      </div>
                      <span className="badge badge-blue">{res.status}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        <div className="search-modal-footer">
          <span>Tip: Press <strong>ESC</strong> to dismiss or <strong>⌘K</strong> to toggle command palette</span>
        </div>
      </div>
    </div>
  );
};

export default SearchModal;
