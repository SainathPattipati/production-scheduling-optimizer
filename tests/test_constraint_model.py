"""Unit tests for constraint model."""

import pytest
from src.scheduling.constraint_model import ConstraintModel, Job, Machine


class TestConstraintModel:
    """Test suite for constraint model."""
    
    @pytest.fixture
    def simple_model(self):
        """Create simple model for testing."""
        return ConstraintModel(horizon=1000)
    
    @pytest.fixture
    def sample_jobs(self):
        """Sample jobs for testing."""
        return [
            Job("job_1", "Product_A", 100, ["mach_1"], 500, priority=1),
            Job("job_2", "Product_B", 150, ["mach_2"], 600, priority=0),
        ]
    
    @pytest.fixture
    def sample_machines(self):
        """Sample machines for testing."""
        return [
            Machine("mach_1", "Machine_1"),
            Machine("mach_2", "Machine_2"),
        ]
    
    def test_model_build(self, simple_model, sample_jobs, sample_machines):
        """Test model building."""
        simple_model.build(sample_jobs, sample_machines)
        
        assert len(simple_model.job_starts) == len(sample_jobs)
        assert len(simple_model.job_ends) == len(sample_jobs)
    
    def test_solve_feasible(self, simple_model, sample_jobs, sample_machines):
        """Test that solver produces feasible schedule."""
        simple_model.build(sample_jobs, sample_machines)
        schedule = simple_model.solve(time_limit_seconds=10)
        
        # Check all jobs are scheduled
        assert len(schedule) == len(sample_jobs)
        
        # Check validity: end > start
        for job_id, (start, end) in schedule.items():
            assert end > start, f"Invalid schedule for {job_id}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
