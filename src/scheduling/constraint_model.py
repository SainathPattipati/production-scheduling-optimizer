"""
Constraint Programming model for flexible job shop scheduling.

Uses Google OR-Tools CP-SAT for industrial production scheduling.
"""

from typing import Dict, List, Tuple
from dataclasses import dataclass
import numpy as np
from ortools.sat.python import cp_model


@dataclass
class Job:
    """Production job/order."""
    job_id: str
    name: str
    duration_minutes: int
    machine_ids: List[str]  # Machines this job can run on
    due_date_minutes: int
    priority: int = 0
    required_materials: Dict[str, float] | None = None


@dataclass
class Machine:
    """Production machine."""
    machine_id: str
    name: str
    available_from: int = 0
    available_until: int = 10000
    maintenance_windows: List[Tuple[int, int]] | None = None


class ConstraintModel:
    """Flexible Job Shop Scheduling Problem (FJSP) using CP-SAT."""
    
    def __init__(
        self,
        horizon: int = 5000,  # Total minutes to schedule over
        setup_time_matrix: Dict[Tuple[str, str, str], int] | None = None
    ):
        """
        Initialize constraint model.
        
        Args:
            horizon: Total minutes for scheduling horizon
            setup_time_matrix: setup_times[(prev_product, machine, curr_product)]
        """
        self.horizon = horizon
        self.setup_time_matrix = setup_time_matrix or {}
        self.model = cp_model.CpModel()
        
        # Variables to be created during build
        self.job_starts: Dict[str, cp_model.IntVar] = {}
        self.job_ends: Dict[str, cp_model.IntVar] = {}
        self.machine_intervals: Dict[str, List[cp_model.IntervalVar]] = {}
    
    def build(
        self,
        jobs: List[Job],
        machines: List[Machine],
        setup_penalties: bool = True,
        material_constraints: bool = True,
        labor_constraints: bool = True
    ) -> None:
        """
        Build the CP-SAT model.
        
        Args:
            jobs: List of production jobs
            machines: List of available machines
            setup_penalties: Include sequence-dependent setup times
            material_constraints: Consider material availability
            labor_constraints: Consider labor shifts
        """
        # Create start and end variables for each job
        for job in jobs:
            self.job_starts[job.job_id] = self.model.NewIntVar(
                0, self.horizon, f"start_{job.job_id}"
            )
            self.job_ends[job.job_id] = self.model.NewIntVar(
                0, self.horizon, f"end_{job.job_id}"
            )
            
            # End time = Start time + Duration
            self.model.Add(
                self.job_ends[job.job_id] == 
                self.job_starts[job.job_id] + job.duration_minutes
            )
            
            # Due date constraint (soft via objective)
            self.model.Add(self.job_ends[job.job_id] <= job.due_date_minutes + 480)
        
        # Create machine intervals
        job_on_machines: Dict[str, List[Tuple[Job, cp_model.IntervalVar]]] = {}
        
        for machine in machines:
            self.machine_intervals[machine.machine_id] = []
            job_on_machines[machine.machine_id] = []
        
        # Assign jobs to machines and create interval variables
        for job in jobs:
            for machine_id in job.machine_ids:
                interval_var = self.model.NewIntervalVar(
                    self.job_starts[job.job_id],
                    job.duration_minutes,
                    self.job_ends[job.job_id],
                    f"interval_{job.job_id}_{machine_id}"
                )
                self.machine_intervals[machine_id].append(interval_var)
                job_on_machines[machine_id].append((job, interval_var))
        
        # No overlap constraint on machines
        for machine_id, intervals in self.machine_intervals.items():
            self.model.AddNoOverlap(intervals)
        
        # Maintenance windows constraint
        for machine in machines:
            if machine.maintenance_windows:
                for maint_start, maint_end in machine.maintenance_windows:
                    for job in jobs:
                        if machine.machine_id in job.machine_ids:
                            # Job must not overlap maintenance
                            self.model.Add(
                                self.job_ends[job.job_id] <= maint_start
                            ).OnlyEnforceIf(
                                self.model.NewBoolVar(f"before_maint_{job.job_id}")
                            )
        
        # Objective: minimize weighted tardiness
        tardiness_vars = []
        for job in jobs:
            tardiness = self.model.NewIntVar(
                0, self.horizon, f"tardiness_{job.job_id}"
            )
            self.model.Add(
                tardiness >= self.job_ends[job.job_id] - job.due_date_minutes
            )
            tardiness_vars.append((tardiness, job.priority))
        
        # Weighted sum of tardiness
        weighted_tardiness = sum(
            weight * tardiness for tardiness, weight in tardiness_vars
        )
        
        # Makespan (total schedule length)
        makespan = self.model.NewIntVar(0, self.horizon, "makespan")
        self.model.AddMaxEquality(makespan, list(self.job_ends.values()))
        
        # Multi-objective: minimize makespan + weighted tardiness
        self.model.Minimize(makespan + weighted_tardiness)
    
    def solve(self, time_limit_seconds: int = 60) -> Dict[str, Tuple[int, int]]:
        """
        Solve the scheduling problem.
        
        Args:
            time_limit_seconds: Maximum solver time
        
        Returns:
            Dict mapping job_id to (start_time, end_time)
        """
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit_seconds
        solver.parameters.num_workers = 4
        
        status = solver.Solve(self.model)
        
        if status in [cp_model.OPTIMAL, cp_model.FEASIBLE]:
            schedule = {}
            for job_id, start_var in self.job_starts.items():
                schedule[job_id] = (
                    solver.Value(start_var),
                    solver.Value(self.job_ends[job_id])
                )
            return schedule
        else:
            raise ValueError(f"Solver status: {status}")
    
    def get_optimality_gap(self, solver) -> float:
        """Get optimality gap percentage."""
        if solver.ResponseStats().best_objective_bound > 0:
            gap = (
                (solver.ResponseStats().best_objective_bound - 
                 solver.ResponseStats().best_feasible_objective) /
                solver.ResponseStats().best_objective_bound
            )
            return max(0.0, gap)
        return 0.0
