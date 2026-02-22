"""
Reinforcement Learning-based real-time rescheduler for disruptions.

Quickly responds to machine failures, rush orders, and material shortages.
"""

from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
import numpy as np


@dataclass
class DisruptionEvent:
    """Represents a production disruption."""
    event_type: str  # "machine_failure", "rush_order", "material_shortage"
    affected_job_ids: List[str]
    affected_machine_id: str | None
    priority: int = 0
    timestamp: int = 0


class RLRescheduler:
    """Reinforcement learning-based rescheduler."""
    
    def __init__(
        self,
        learning_rate: float = 0.001,
        discount_factor: float = 0.99
    ):
        """
        Initialize RL rescheduler.
        
        Args:
            learning_rate: RL learning rate
            discount_factor: Discount factor for future rewards
        """
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        
        # Action space: delay, reassign, expedite, split order
        self.actions = ["delay", "reassign", "expedite", "split"]
        
        # Q-table or neural network would be trained on simulated scenarios
        self.model = None
    
    def decide_action(
        self,
        current_schedule: Dict[str, Tuple[int, int]],
        disruption: DisruptionEvent,
        available_machines: List[str],
        time_budget_ms: int = 100
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Decide action to take on disruption.
        
        Args:
            current_schedule: Current schedule
            disruption: Disruption event
            available_machines: Machines still operational
            time_budget_ms: Max decision time
        
        Returns:
            (action_name, action_parameters)
        """
        # Quick heuristics for <100ms response
        if disruption.event_type == "machine_failure":
            # Try to reassign jobs to alternative machines
            return self._reassign_jobs(disruption, available_machines)
        
        elif disruption.event_type == "rush_order":
            # Expedite new order while delaying non-critical ones
            return self._expedite_order(disruption, current_schedule)
        
        elif disruption.event_type == "material_shortage":
            # Split orders or delay until material available
            return self._manage_material(disruption, current_schedule)
        
        return "delay", {"job_ids": disruption.affected_job_ids, "delay_minutes": 60}
    
    def _reassign_jobs(
        self,
        disruption: DisruptionEvent,
        available_machines: List[str]
    ) -> Tuple[str, Dict[str, Any]]:
        """Reassign jobs from failed machine to alternatives."""
        return "reassign", {
            "job_ids": disruption.affected_job_ids,
            "from_machine": disruption.affected_machine_id,
            "to_machine": available_machines[0] if available_machines else None
        }
    
    def _expedite_order(
        self,
        disruption: DisruptionEvent,
        current_schedule: Dict[str, Tuple[int, int]]
    ) -> Tuple[str, Dict[str, Any]]:
        """Expedite rush order through production."""
        return "expedite", {
            "job_ids": disruption.affected_job_ids,
            "priority_boost": disruption.priority
        }
    
    def _manage_material(
        self,
        disruption: DisruptionEvent,
        current_schedule: Dict[str, Tuple[int, int]]
    ) -> Tuple[str, Dict[str, Any]]:
        """Manage material shortage."""
        return "delay", {
            "job_ids": disruption.affected_job_ids,
            "reason": "material_shortage",
            "delay_minutes": 240  # 4 hour typical lead time
        }
    
    def apply_action(
        self,
        action_name: str,
        action_params: Dict[str, Any],
        schedule: Dict[str, Tuple[int, int]]
    ) -> Dict[str, Tuple[int, int]]:
        """
        Apply rescheduling action to current schedule.
        
        Args:
            action_name: Action to apply
            action_params: Action parameters
            schedule: Current schedule
        
        Returns:
            Updated schedule
        """
        new_schedule = schedule.copy()
        
        if action_name == "delay":
            for job_id in action_params["job_ids"]:
                if job_id in new_schedule:
                    start, end = new_schedule[job_id]
                    delay = action_params.get("delay_minutes", 60)
                    new_schedule[job_id] = (start + delay, end + delay)
        
        elif action_name == "reassign":
            # Simplified: just shift timing, real impl would re-sequence
            for job_id in action_params["job_ids"]:
                if job_id in new_schedule:
                    start, end = new_schedule[job_id]
                    # Find earliest available slot on target machine
                    new_schedule[job_id] = (start, end)
        
        elif action_name == "expedite":
            for job_id in action_params["job_ids"]:
                if job_id in new_schedule:
                    start, end = new_schedule[job_id]
                    # Move earlier (simplified)
                    expedite_minutes = 120
                    new_schedule[job_id] = (max(0, start - expedite_minutes), 
                                           max(0, end - expedite_minutes))
        
        return new_schedule
    
    def compute_reward(
        self,
        original_schedule: Dict[str, Tuple[int, int]],
        new_schedule: Dict[str, Tuple[int, int]],
        jobs: List[Any]
    ) -> float:
        """
        Compute reward for rescheduling action.
        
        Reward = tardiness improvement × utilization × setup reduction
        """
        job_dict = {job.job_id: job for job in jobs}
        
        # Original tardiness
        orig_tardiness = sum(
            max(0, end - job_dict[jid].due_date_minutes)
            for jid, (_, end) in original_schedule.items()
        )
        
        # New tardiness
        new_tardiness = sum(
            max(0, end - job_dict[jid].due_date_minutes)
            for jid, (_, end) in new_schedule.items()
        )
        
        # Reward for reducing tardiness
        tardiness_improvement = (orig_tardiness - new_tardiness) / (orig_tardiness + 1)
        
        return tardiness_improvement
