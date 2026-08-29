from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.decision.schemas import SimulationRequest, SimulationResponse
from app.services.twin_service import DigitalTwinService
from app.core.logging import logger


class SimulationEngine:
    """
    Engine for scenario simulation on Digital Twins (e.g. Traffic spikes, failure testing).
    Updates digital-twin state with SIMULATED metadata without modifying physical infrastructure.
    """

    @staticmethod
    def run_traffic_simulation(
        req: SimulationRequest,
        db: Optional[Session] = None
    ) -> SimulationResponse:
        logger.info(f"[SimulationEngine] Running traffic simulation: +{req.traffic_increase_pct}% traffic increase")

        baseline_cpu = req.current_cpu_utilization
        baseline_mem = req.current_memory_utilization
        curr_inst = req.current_instances

        # Predict load under traffic multiplier
        multiplier = 1.0 + (req.traffic_increase_pct / 100.0)
        predicted_raw_cpu = baseline_cpu * multiplier
        predicted_raw_mem = baseline_mem * (1.0 + (req.traffic_increase_pct / 150.0))

        predicted_cpu = round(min(100.0, predicted_raw_cpu), 1)
        predicted_mem = round(min(100.0, predicted_raw_mem), 1)

        # Risk classification
        if predicted_cpu >= 85.0 or predicted_mem >= 85.0:
            pred_risk = "HIGH"
            hazard = "CPU/Memory Saturation Hazard: Potential request timeout or pod failure"
        elif predicted_cpu >= 70.0:
            pred_risk = "MEDIUM"
            hazard = "Elevated utilization: SLA threshold breach warning"
        else:
            pred_risk = "LOW"
            hazard = "Normal capacity operating parameters"

        # Mitigation scaling recommendation
        target_inst = max(curr_inst + 1, int(curr_inst * multiplier))
        rec_action = f"Scale instances from {curr_inst} → {target_inst} pods via Auto Scaling"

        # State after applying scaling action
        after_cpu = round(predicted_raw_cpu / (target_inst / float(curr_inst)), 1)
        after_mem = round(predicted_raw_mem / (target_inst / float(curr_inst)), 1)
        after_risk = "LOW" if after_cpu < 75.0 else "MEDIUM"

        simulated_twin_state = {
            "simulation_timestamp": datetime.now(timezone.utc).isoformat(),
            "scenario": f"Traffic surge +{req.traffic_increase_pct}%",
            "is_mock": True,
            "data_origin": "SIMULATED",
            "active_instances": target_inst,
            "target_cpu_utilization_pct": after_cpu,
            "target_memory_utilization_pct": after_mem,
            "status": "simulated_scaled_healthy"
        }

        # If db session and cloud_account_id provided, sync simulated state into Digital Twin records
        if db and req.cloud_account_id:
            try:
                twins = DigitalTwinService.get_digital_twins(db, cloud_account_id=req.cloud_account_id)
                for t in twins:
                    metadata = dict(t.twin_metadata or {})
                    metadata["latest_simulation"] = simulated_twin_state
                    t.twin_metadata = metadata
                db.commit()
                logger.info(f"[SimulationEngine] Synced simulation metadata to {len(twins)} Digital Twin records for account {req.cloud_account_id}")
            except Exception as e:
                logger.warning(f"[SimulationEngine] Could not persist simulation metadata to DB: {str(e)}")

        return SimulationResponse(
            scenario=f"Traffic surge increase by {req.traffic_increase_pct}%",
            traffic_increase_pct=req.traffic_increase_pct,
            before={
                "instances": curr_inst,
                "cpu_utilization_pct": baseline_cpu,
                "memory_utilization_pct": baseline_mem,
                "risk_level": "NORMAL" if baseline_cpu < 75 else "MEDIUM"
            },
            prediction={
                "predicted_cpu_utilization_pct": predicted_cpu,
                "predicted_memory_utilization_pct": predicted_mem,
                "risk_level": pred_risk,
                "hazard_warning": hazard
            },
            recommended_action=rec_action,
            after_scaling={
                "instances": target_inst,
                "predicted_cpu_utilization_pct": after_cpu,
                "predicted_memory_utilization_pct": after_mem,
                "risk_level": after_risk
            },
            data_origin="SIMULATED",
            updated_digital_twin_state=simulated_twin_state
        )
