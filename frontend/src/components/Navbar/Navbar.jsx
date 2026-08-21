import React, { useState, useEffect } from "react";
import { RefreshCw, Server, ShieldCheck, Search, Bell, User, Sparkles, Zap } from "lucide-react";
import { apiService } from "../../services/api";
import "./Navbar.css";

const Navbar = ({ selectedAccountId, onSelectAccount, onRefreshAll, onOpenSearch }) => {
  const [accounts, setAccounts] = useState([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [demoMode, setDemoMode] = useState(true);

  useEffect(() => {
    fetchAccounts();
    checkHealthMode();
  }, []);

  const checkHealthMode = async () => {
    try {
      const health = await apiService.getHealth();
      if (health && typeof health.demo_mode === "boolean") {
        setDemoMode(health.demo_mode);
      }
    } catch (err) {
      console.warn("Could not fetch health mode:", err);
    }
  };

  const fetchAccounts = async () => {
    try {
      const data = await apiService.getCloudAccounts();
      setAccounts(data || []);
      if (data && data.length > 0 && !selectedAccountId) {
        onSelectAccount(data[0].id);
      }
    } catch (err) {
      console.warn("Could not fetch cloud accounts:", err);
    }
  };

  const handleRefreshClick = async () => {
    setIsRefreshing(true);
    await onRefreshAll();
    setTimeout(() => setIsRefreshing(false), 600);
  };

  return (
    <header className="navbar">
      <div className="navbar-left">
        {/* Account Selector */}
        <div className="account-selector-wrapper">
          <Server size={16} className="selector-icon" />
          <label htmlFor="account-select" className="selector-label">Account:</label>
          <select
            id="account-select"
            className="account-select"
            value={selectedAccountId || ""}
            onChange={(e) => onSelectAccount(Number(e.target.value))}
          >
            {accounts.length === 0 ? (
              <option value="">No Cloud Accounts</option>
            ) : (
              accounts.map((acc) => (
                <option key={acc.id} value={acc.id}>
                  {acc.account_name} ({acc.provider.toUpperCase()})
                </option>
              ))
            )}
          </select>
        </div>

        {/* Global Search Command Trigger */}
        <button className="navbar-search-btn" onClick={onOpenSearch}>
          <Search size={15} />
          <span>Search infrastructure...</span>
          <kbd className="search-kbd">⌘K</kbd>
        </button>
      </div>

      <div className="navbar-right">
        {/* Phase 10 Demo Mode vs Live Real Mode Badge */}
        {demoMode ? (
          <div className="system-pill orange hidden-mobile" title="Operating in Demo Mode with simulated resources">
            <Sparkles size={14} />
            <span>Demo Environment — Simulated</span>
          </div>
        ) : (
          <div className="system-pill green live-pulse hidden-mobile" title="Connected to real AWS/Azure cloud infrastructure">
            <Zap size={14} />
            <span>Live Real Mode — Connected</span>
          </div>
        )}

        <div className="system-pill purple hidden-mobile">
          <ShieldCheck size={14} />
          <span>Neo4j Graph</span>
        </div>

        <button
          className={`btn btn-secondary refresh-btn ${isRefreshing ? "spin" : ""}`}
          onClick={handleRefreshClick}
          title="Refresh infrastructure state"
        >
          <RefreshCw size={16} />
          <span className="hidden-mobile">Sync</span>
        </button>

        {/* Notification Bell */}
        <button className="nav-action-icon-btn" title="System Alerts">
          <Bell size={18} />
          <span className="notification-badge-dot"></span>
        </button>

        {/* User Profile */}
        <div className="user-profile-pill">
          <div className="avatar-circle">
            <User size={16} />
          </div>
          <span className="user-name hidden-mobile">TwinOps Admin</span>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
