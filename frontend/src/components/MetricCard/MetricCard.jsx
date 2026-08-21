import React, { useState, useEffect } from "react";
import "./MetricCard.css";

const MetricCard = ({ title, value, subtext, icon: Icon, color = "blue", badgeText, trend }) => {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    // Count-up animation for numeric values
    const target = typeof value === "number" ? value : parseInt(value, 10);
    if (isNaN(target)) {
      setDisplayValue(value);
      return;
    }

    let start = 0;
    const duration = 800; // ms
    const steps = 25;
    const increment = target / steps;
    const stepTime = duration / steps;

    const timer = setInterval(() => {
      start += increment;
      if (start >= target) {
        setDisplayValue(target);
        clearInterval(timer);
      } else {
        setDisplayValue(Math.floor(start));
      }
    }, stepTime);

    return () => clearInterval(timer);
  }, [value]);

  return (
    <div className={`card metric-card metric-card-${color}`}>
      <div className="metric-header">
        <span className="metric-title">{title}</span>
        {Icon && (
          <div className={`metric-icon-wrapper icon-${color}`}>
            <Icon size={20} />
          </div>
        )}
      </div>

      <div className="metric-body">
        <div className="metric-value">{displayValue}</div>
        {badgeText && (
          <span className={`badge badge-${color}`}>{badgeText}</span>
        )}
      </div>

      <div className="metric-footer-row">
        {trend && <span className="metric-trend">{trend}</span>}
        {subtext && <span className="metric-subtext">{subtext}</span>}
      </div>
    </div>
  );
};

export default MetricCard;
