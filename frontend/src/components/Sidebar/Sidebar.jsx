import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Server,
  Layers,
  GitFork,
  Bot,
  Sliders,
  AlertTriangle,
  Activity,
  ChevronLeft,
  ChevronRight
} from "lucide-react";
import "./Sidebar.css";

const Sidebar = ({ isCollapsed, onToggleCollapse }) => {
  const navItems = [
    { path: "/", label: "Dashboard", icon: LayoutDashboard },
    { path: "/resources", label: "Cloud Resources", icon: Server },
    { path: "/digital-twin", label: "Digital Twin", icon: Layers },
    { path: "/knowledge-graph", label: "Knowledge Graph", icon: GitFork },
    { path: "/agents", label: "AI Agents", icon: Bot },
    { path: "/decision", label: "Decision Engine", icon: Sliders },
    { path: "/alerts", label: "Alerts & Incidents", icon: AlertTriangle },
  ];

  return (
    <aside className={`sidebar ${isCollapsed ? "collapsed" : ""}`}>
      <div className="sidebar-brand">
        <div className="brand-logo">
          <Activity size={22} className="brand-icon" />
        </div>
        {!isCollapsed && (
          <div className="brand-text">
            <span className="brand-name">TwinOps-AI</span>
            <span className="brand-tag">v0.1.0 • Agentic Twin</span>
          </div>
        )}

        <button
          className="collapse-toggle-btn"
          onClick={onToggleCollapse}
          title={isCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}
        >
          {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      <nav className="sidebar-nav">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}`
              }
              title={isCollapsed ? item.label : undefined}
            >
              <Icon size={18} className="nav-icon" />
              {!isCollapsed && <span className="nav-label">{item.label}</span>}
              {isCollapsed && <span className="tooltip-popup">{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div className="system-status-indicator">
          <span className="status-dot green"></span>
          {!isCollapsed && <span className="status-label">Backend Connected</span>}
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
