"""Example: Schedule a production run with multiple machines and jobs."""

from src.scheduling.cp_sat_solver import CPSATScheduler
from src.scheduling.constraint_model import Job, Machine


def example_production_scheduling():
    """Demonstrate production scheduling."""
    
    # Define machines
    machines = [
        Machine("mach_1", "CNC_A", available_from=0, available_until=5000),
        Machine("mach_2", "CNC_B", available_from=0, available_until=5000),
        Machine("mach_3", "Assembly", available_from=0, available_until=5000),
    ]
    
    # Define jobs
    jobs = [
        Job("job_001", "Product_A", duration_minutes=120, machine_ids=["mach_1", "mach_2"],
            due_date_minutes=480, priority=1),
        Job("job_002", "Product_B", duration_minutes=90, machine_ids=["mach_2", "mach_3"],
            due_date_minutes=600, priority=0),
        Job("job_003", "Product_C", duration_minutes=150, machine_ids=["mach_1", "mach_3"],
            due_date_minutes=720, priority=2),
    ]
    
    # Solve
    scheduler = CPSATScheduler(horizon=1000)
    schedule = scheduler.schedule(jobs, machines, time_limit_seconds=30)
    
    # Evaluate
    metrics = scheduler.evaluate_schedule(schedule, jobs)
    
    print("=== PRODUCTION SCHEDULE ===")
    for job_id, (start, end) in schedule.items():
        print(f"{job_id}: {start:4d} - {end:4d} min")
    
    print("\n=== METRICS ===")
    for metric, value in metrics.items():
        print(f"{metric}: {value}")


if __name__ == "__main__":
    example_production_scheduling()
