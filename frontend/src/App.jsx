import React, { useState, useEffect } from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Sidebar from "./components/Sidebar/Sidebar";
import Navbar from "./components/Navbar/Navbar";
import SearchModal from "./components/SearchModal/SearchModal";
import Toast from "./components/Toast/Toast";

import Dashboard from "./pages/Dashboard/Dashboard";
import Resources from "./pages/Resources/Resources";
import DigitalTwin from "./pages/DigitalTwin/DigitalTwin";
import KnowledgeGraph from "./pages/KnowledgeGraph/KnowledgeGraph";
import Agents from "./pages/Agents/Agents";
import Decision from "./pages/Decision/Decision";
import Alerts from "./pages/Alerts/Alerts";

import { apiService } from "./services/api";

function App() {
  const [selectedAccountId, setSelectedAccountId] = useState(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [allResources, setAllResources] = useState([]);
  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    initDefaultAccount();
  }, []);

  const addToast = (type, message) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, type, message }]);
    setTimeout(() => {
      removeToast(id);
    }, 4000);
  };

  const removeToast = (id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  const initDefaultAccount = async () => {
    try {
      const accounts = await apiService.getCloudAccounts();
      if (accounts && accounts.length > 0) {
        setSelectedAccountId(accounts[0].id);
        fetchResourcesForSearch(accounts[0].id);
      } else {
        // Create demo account if none exists
        const newAcc = await apiService.createCloudAccount({
          account_name: "Demo AWS Infrastructure",
          provider: "aws",
          credentials_ref: "env_mock"
        });
        if (newAcc && newAcc.id) {
          setSelectedAccountId(newAcc.id);
          addToast("info", "Initialized default cloud account demo environment");
          // Initial discovery sync
          await apiService.discoverResources(newAcc.id, true);
          await apiService.syncDigitalTwins(newAcc.id);
          await apiService.syncKnowledgeGraph(newAcc.id);
          fetchResourcesForSearch(newAcc.id);
        }
      }
    } catch (err) {
      console.warn("Account init warning:", err);
    }
  };

  const fetchResourcesForSearch = async (accId) => {
    try {
      const res = await apiService.getResources({ cloud_account_id: accId });
      setAllResources(res || []);
    } catch (err) {
      console.warn("Could not prefetch resources for search:", err);
    }
  };

  const handleRefreshAll = async () => {
    if (selectedAccountId) {
      addToast("info", "Refreshing infrastructure state across PostgreSQL & Neo4j...");
      try {
        await apiService.discoverResources(selectedAccountId, true);
        await apiService.syncDigitalTwins(selectedAccountId);
        await apiService.syncKnowledgeGraph(selectedAccountId);
        addToast("success", "Infrastructure state successfully refreshed!");
      } catch (err) {
        addToast("error", "Refresh failed: " + (err.response?.data?.detail || err.message));
      }
    }
  };

  return (
    <Router>
      <div className="app-container">
        <Sidebar
          isCollapsed={isSidebarCollapsed}
          onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        />
        <div className="main-content">
          <Navbar
            selectedAccountId={selectedAccountId}
            onSelectAccount={(id) => {
              setSelectedAccountId(id);
              fetchResourcesForSearch(id);
            }}
            onRefreshAll={handleRefreshAll}
            onOpenSearch={() => setIsSearchOpen(true)}
          />
          <Routes>
            <Route
              path="/"
              element={
                <Dashboard
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route
              path="/resources"
              element={
                <Resources
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route
              path="/digital-twin"
              element={
                <DigitalTwin
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route
              path="/knowledge-graph"
              element={
                <KnowledgeGraph
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route
              path="/agents"
              element={
                <Agents
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route
              path="/decision"
              element={
                <Decision
                  accountId={selectedAccountId}
                  onAddToast={addToast}
                />
              }
            />
            <Route path="/alerts" element={<Alerts />} />
          </Routes>
        </div>

        {/* Global Command Search Modal */}
        <SearchModal
          isOpen={isSearchOpen}
          onClose={() => setIsSearchOpen(false)}
          resources={allResources}
        />

        {/* Global Toast System */}
        <Toast toasts={toasts} onCloseToast={removeToast} />
      </div>
    </Router>
  );
}

export default App;
