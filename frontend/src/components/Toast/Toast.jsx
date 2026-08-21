import React from "react";
import { CheckCircle2, AlertTriangle, AlertCircle, Info, X } from "lucide-react";
import "./Toast.css";

const Toast = ({ toasts = [], onCloseToast }) => {
  if (!toasts || toasts.length === 0) return null;

  const getIcon = (type) => {
    switch (type) {
      case "success":
        return <CheckCircle2 className="toast-icon success" size={18} />;
      case "warning":
        return <AlertTriangle className="toast-icon warning" size={18} />;
      case "error":
        return <AlertCircle className="toast-icon error" size={18} />;
      default:
        return <Info className="toast-icon info" size={18} />;
    }
  };

  return (
    <div className="toast-container">
      {toasts.map((toast) => (
        <div key={toast.id} className={`toast-item toast-${toast.type || "info"}`}>
          {getIcon(toast.type)}
          <span className="toast-message">{toast.message}</span>
          <button className="toast-close" onClick={() => onCloseToast(toast.id)}>
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
};

export default Toast;
