"""
Base Pipeline Classes and Result Handling.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum


class PipelineStatus(Enum):
    """Pipeline execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"


@dataclass
class PipelineResult:
    """Result of a pipeline execution."""
    status: PipelineStatus
    outputs: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_success(self) -> bool:
        return self.status in (PipelineStatus.SUCCESS, PipelineStatus.PARTIAL_SUCCESS)
    
    def add_output(self, key: str, value: Any):
        """Add an output to the result."""
        self.outputs[key] = value
    
    def add_error(self, error: str):
        """Add an error message."""
        self.errors.append(error)
        if self.status != PipelineStatus.FAILED:
            self.status = PipelineStatus.PARTIAL_SUCCESS
    
    def add_warning(self, warning: str):
        """Add a warning message."""
        self.warnings.append(warning)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "status": self.status.value,
            "outputs": self.outputs,
            "errors": self.errors,
            "warnings": self.warnings,
            "execution_time_ms": self.execution_time_ms,
            "metadata": self.metadata
        }


class BasePipeline(ABC):
    """
    Abstract base class for all pipelines.
    
    Provides common functionality for pipeline execution, error handling,
    and result management.
    """
    
    def __init__(self, name: str):
        self.name = name
        self._start_time: Optional[datetime] = None
        self._result: Optional[PipelineResult] = None
    
    @abstractmethod
    def execute(self, **kwargs) -> PipelineResult:
        """Execute the pipeline. Must be implemented by subclasses."""
        pass
    
    def _start_execution(self) -> PipelineResult:
        """Initialize execution tracking."""
        self._start_time = datetime.now()
        self._result = PipelineResult(status=PipelineStatus.RUNNING)
        return self._result
    
    def _end_execution(self, success: bool = True) -> PipelineResult:
        """Finalize execution and calculate timing."""
        if self._start_time:
            elapsed = (datetime.now() - self._start_time).total_seconds() * 1000
            self._result.execution_time_ms = elapsed
        
        if success and not self._result.errors:
            self._result.status = PipelineStatus.SUCCESS
        elif self._result.errors and self._result.outputs:
            self._result.status = PipelineStatus.PARTIAL_SUCCESS
        elif self._result.errors:
            self._result.status = PipelineStatus.FAILED
        
        return self._result
    
    def _handle_error(self, error: Exception, context: str = ""):
        """Handle and log an error."""
        error_msg = f"[{self.name}] {context}: {str(error)}" if context else f"[{self.name}] {str(error)}"
        print(f"❌ {error_msg}")
        if self._result:
            self._result.add_error(error_msg)


@dataclass
class WorkflowStep:
    """Represents a step in a workflow."""
    name: str
    agent_name: str
    dependencies: List[str] = field(default_factory=list)
    optional: bool = False
    timeout_seconds: int = 120


class WorkflowDefinition:
    """
    Defines a multi-step workflow with dependencies.
    """
    
    def __init__(self, name: str):
        self.name = name
        self.steps: List[WorkflowStep] = []
        self._step_map: Dict[str, WorkflowStep] = {}
    
    def add_step(self, step: WorkflowStep) -> 'WorkflowDefinition':
        """Add a step to the workflow."""
        self.steps.append(step)
        self._step_map[step.name] = step
        return self
    
    def get_step(self, name: str) -> Optional[WorkflowStep]:
        """Get a step by name."""
        return self._step_map.get(name)
    
    def get_execution_order(self) -> List[List[str]]:
        """
        Get steps grouped by execution level (for parallel execution).
        
        Returns:
            List of lists, where each inner list contains steps that can run in parallel.
        """
        executed = set()
        levels = []
        
        while len(executed) < len(self.steps):
            current_level = []
            for step in self.steps:
                if step.name in executed:
                    continue
                # Check if all dependencies are satisfied
                if all(dep in executed for dep in step.dependencies):
                    current_level.append(step.name)
            
            if not current_level:
                # Circular dependency or error
                remaining = [s.name for s in self.steps if s.name not in executed]
                raise ValueError(f"Cannot resolve dependencies for: {remaining}")
            
            levels.append(current_level)
            executed.update(current_level)
        
        return levels
