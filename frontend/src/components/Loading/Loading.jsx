import React from "react";
import { AlertCircle, Inbox, RefreshCcw } from "lucide-react";
import "./Loading.css";

export const SkeletonCard = () => {
  return (
    <div className="card skeleton-card-wrapper">
      <div className="skeleton skeleton-title"></div>
      <div className="skeleton skeleton-text"></div>
      <div className="skeleton skeleton-text" style={{ width: "60%" }}></div>
    </div>
  );
};

export const SkeletonGrid = ({ count = 4 }) => {
  return (
    <div className="skeleton-grid">
      {Array.from({ length: count }).map((_, idx) => (
        <SkeletonCard key={idx} />
      ))}
    </div>
  );
};

export const SkeletonTable = ({ rows = 5 }) => {
  return (
    <div className="table-container p-4">
      <div className="skeleton skeleton-title mb-4" style={{ width: "25%" }}></div>
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="skeleton-row mb-3">
          <div className="skeleton skeleton-text" style={{ width: "20%" }}></div>
          <div className="skeleton skeleton-text" style={{ width: "30%" }}></div>
          <div className="skeleton skeleton-text" style={{ width: "15%" }}></div>
          <div className="skeleton skeleton-text" style={{ width: "15%" }}></div>
        </div>
      ))}
    </div>
  );
};

export const LoadingSpinner = ({ message = "Fetching infrastructure data..." }) => {
  return (
    <div className="state-container">
      <div className="spinner"></div>
      <p className="loading-message">{message}</p>
    </div>
  );
};

export const EmptyState = ({ title = "No Data Found", message = "No records are available for the selected account or filter.", onRetry }) => {
  return (
    <div className="state-container card">
      <Inbox size={48} className="empty-icon" />
      <h3 className="empty-title">{title}</h3>
      <p className="empty-message">{message}</p>
      {onRetry && (
        <button className="btn btn-secondary mt-4" onClick={onRetry}>
          <RefreshCcw size={16} />
          <span>Retry Request</span>
        </button>
      )}
    </div>
  );
};

export const ErrorState = ({ title = "Unable to connect to TwinOps backend", error, onRetry }) => {
  return (
    <div className="state-container card error-card">
      <AlertCircle size={48} className="error-icon" />
      <h3 className="error-title">{title}</h3>
      <p className="error-message">
        {typeof error === "string" ? error : error?.message || "Failed to communicate with FastAPI backend server at http://127.0.0.1:8000"}
      </p>
      {onRetry && (
        <button className="btn btn-primary mt-4" onClick={onRetry}>
          <RefreshCcw size={16} />
          <span>Reconnect Backend</span>
        </button>
      )}
    </div>
  );
};
