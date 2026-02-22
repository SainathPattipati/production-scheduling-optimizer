"""CP-SAT solver wrapper for production scheduling."""

from typing import Dict, List, Tuple
from src.scheduling.constraint_model import ConstraintModel, Job, Machine


class CPSATScheduler:
    """Wrapper around CP-SAT for manufacturing scheduling."""
    
    def __init__(self, horizon: int = 5000):
        """Initialize scheduler."""
        self.horizon = horizon
    
    def schedule(
        self,
        jobs: List[Job],
        machines: List[Machine],
        time_limit_seconds: int = 60,
        warm_start_schedule: Dict[str, Tuple[int, int]] | None = None
    ) -> Dict[str, Tuple[int, int]]:
        """
        Create an optimized production schedule.
        
        Args:
            jobs: Production jobs to schedule
            machines: Available machines
            time_limit_seconds: Solver time limit
            warm_start_schedule: Previous schedule for incremental optimization
        
        Returns:
            Schedule: dict mapping job_id to (start_time_minutes, end_time_minutes)
        """
        model = ConstraintModel(horizon=self.horizon)
        model.build(jobs, machines)
        
        return model.solve(time_limit_seconds)
    
    def schedule_with_constraints(
        self,
        jobs: List[Job],
        machines: List[Machine],
        precedence_constraints: List[Tuple[str, str]] | None = None,
        resource_constraints: Dict[str, float] | None = None,
        labor_constraints: Dict[str, int] | None = None
    ) -> Dict[str, Tuple[int, int]]:
        """
        Schedule with custom constraints.
        
        Args:
            jobs: Jobs to schedule
            machines: Machines
            precedence_constraints: List of (job_id1, job_id2) pairs
            resource_constraints: Resource availability
            labor_constraints: Labor availability by shift
        
        Returns:
            Optimized schedule
        """
        model = ConstraintModel(horizon=self.horizon)
        model.build(jobs, machines)
        
        # Add precedence constraints
        if precedence_constraints:
            for job1_id, job2_id in precedence_constraints:
                model.model.Add(
                    model.job_starts[job2_id] >= model.job_ends[job1_id]
                )
        
        return model.solve(time_limit_seconds=60)
    
    def evaluate_schedule(
        self,
        schedule: Dict[str, Tuple[int, int]],
        jobs: List[Job],
        setup_times: Dict[Tuple[str, str, str], int] | None = None
    ) -> Dict[str, float]:
        """
        Evaluate schedule quality metrics.
        
        Args:
            schedule: Proposed schedule
            jobs: Jobs in schedule
            setup_times: Optional setup time matrix
        
        Returns:
            Dict of KPIs
        """
        job_dict = {job.job_id: job for job in jobs}
        
        # Makespan
        makespan = max(end for _, end in schedule.values())
        
        # Tardiness
        total_tardiness = sum(
            max(0, end - job_dict[job_id].due_date_minutes)
            for job_id, (_, end) in schedule.items()
        )
        
        # On-time count
        on_time = sum(
            1 for job_id, (_, end) in schedule.items()
            if end <= job_dict[job_id].due_date_minutes
        )
        
        return {
            "makespan_minutes": float(makespan),
            "total_tardiness_minutes": float(total_tardiness),
            "on_time_orders": int(on_time),
            "on_time_percentage": 100.0 * on_time / len(schedule),
            "average_tardiness": float(total_tardiness / len(schedule)) if schedule else 0.0
        }
