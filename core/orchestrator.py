
import time
import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

from graphbit import LlmConfig, Executor
from bitpulse import AutoTracer

from .memory import SharedMemory, ContextManager
from .pipeline import BasePipeline, PipelineResult, PipelineStatus

# Global tracer instance
_tracer: Optional[AutoTracer] = None


async def get_tracer() -> AutoTracer:
    """Get or create the global AutoTracer instance."""
    global _tracer
    if _tracer is None:
        _tracer = await AutoTracer.create()
    return _tracer


def get_tracer_sync() -> Optional[AutoTracer]:
    """Get existing tracer synchronously (returns None if not initialized)."""
    return _tracer


async def send_traces() -> Dict[str, int]:
    """Send all collected traces to BitPulse API."""
    global _tracer
    if _tracer:
        results = await _tracer.send()
        print(f"Traces sent: {results['sent']}, Failed: {results['failed']}")
        return results
    return {'sent': 0, 'failed': 0}


@dataclass
class OrchestratorConfig:
    """Configuration for the pipeline orchestrator."""
    max_concurrent_workflows: int = 3
    enable_parallel_execution: bool = True
    fail_fast: bool = False
    timeout_seconds: int = 300
    debug_mode: bool = False


class PipelineOrchestrator:
    """
    Master orchestrator for the Transfer Pricing Documentation Pipeline.
    
    Coordinates:
    - Entity Description Generation
    - Management Reporting Generation
    - Transaction Documentation Generation
    - Document Assembly
    """
    
    def __init__(
        self,
        llm_config: LlmConfig,
        config: Optional[OrchestratorConfig] = None,
        tracer: Optional[AutoTracer] = None
    ):
        self.llm_config = llm_config
        self.config = config or OrchestratorConfig()
        self.memory = SharedMemory()
        self.context = ContextManager(self.memory)
        self._pipelines: Dict[str, BasePipeline] = {}
        self._results: Dict[str, PipelineResult] = {}
        self._tracer = tracer
    
    def set_tracer(self, tracer: AutoTracer):
        """Set the tracer for this orchestrator."""
        self._tracer = tracer
    
    def get_traced_executor(self, timeout_seconds: int = 120) -> Executor:
        """Get an executor, optionally wrapped with tracing."""
        executor = Executor(self.llm_config, timeout_seconds=timeout_seconds)
        if self._tracer:
            return self._tracer.wrap_executor(executor, self.llm_config)
        return executor
    
    def register_pipeline(self, name: str, pipeline: BasePipeline):
        """Register a pipeline for orchestration."""
        self._pipelines[name] = pipeline
    
    def execute_sequential(self, pipeline_order: List[str], **shared_data) -> PipelineResult:
        """
        Execute pipelines sequentially in specified order.
        
        Args:
            pipeline_order: List of pipeline names to execute in order
            **shared_data: Data to share across all pipelines
        """
        print("\n" + "=" * 60)
        print("Sequential Pipeline Execution")
        print("=" * 60)
        
        start_time = time.time()
        overall_result = PipelineResult(status=PipelineStatus.RUNNING)
        
        # Store shared data in context
        self.context.set_workflow_context(**shared_data)
        
        for pipeline_name in pipeline_order:
            if pipeline_name not in self._pipelines:
                overall_result.add_warning(f"Pipeline '{pipeline_name}' not registered, skipping")
                continue
            
            pipeline = self._pipelines[pipeline_name]
            print(f"\n> Executing: {pipeline_name}")
            
            try:
                # Execute pipeline with context
                result = pipeline.execute(
                    context=self.context,
                    llm_config=self.llm_config
                )
                
                self._results[pipeline_name] = result
                
                if result.is_success:
                    overall_result.outputs[pipeline_name] = result.outputs
                    # Record outputs for subsequent pipelines
                    for key, value in result.outputs.items():
                        self.context.memory.set(key, value, source_agent=pipeline_name)
                    print(f"  [OK] {pipeline_name} completed")
                else:
                    overall_result.errors.extend(result.errors)
                    print(f"  [FAILED] {pipeline_name} failed")
                    if self.config.fail_fast:
                        break
                        
            except Exception as e:
                error_msg = f"Pipeline '{pipeline_name}' error: {str(e)}"
                overall_result.add_error(error_msg)
                print(f"  [ERROR] {error_msg}")
                if self.config.fail_fast:
                    break
        
        # Calculate total time
        overall_result.execution_time_ms = (time.time() - start_time) * 1000
        
        # Determine final status
        if not overall_result.errors:
            overall_result.status = PipelineStatus.SUCCESS
        elif overall_result.outputs:
            overall_result.status = PipelineStatus.PARTIAL_SUCCESS
        else:
            overall_result.status = PipelineStatus.FAILED
        
        return overall_result
    
    def execute_parallel(self, pipeline_groups: List[List[str]], **shared_data) -> PipelineResult:
        """
        Execute pipelines with parallel groups.
        
        Args:
            pipeline_groups: List of groups, where pipelines in each group run in parallel,
                           but groups are executed sequentially.
            **shared_data: Data to share across all pipelines
        """
        print("\n" + "=" * 60)
        print("Parallel Pipeline Execution")
        print("=" * 60)
        
        start_time = time.time()
        overall_result = PipelineResult(status=PipelineStatus.RUNNING)
        
        # Store shared data in context
        self.context.set_workflow_context(**shared_data)
        
        for group_idx, group in enumerate(pipeline_groups):
            print(f"\nExecuting Group {group_idx + 1}: {group}")
            
            # Execute group in parallel
            with ThreadPoolExecutor(max_workers=self.config.max_concurrent_workflows) as executor:
                futures = {}
                for pipeline_name in group:
                    if pipeline_name not in self._pipelines:
                        overall_result.add_warning(f"Pipeline '{pipeline_name}' not registered")
                        continue
                    
                    pipeline = self._pipelines[pipeline_name]
                    future = executor.submit(
                        self._execute_pipeline_safe,
                        pipeline_name,
                        pipeline
                    )
                    futures[future] = pipeline_name
                
                # Collect results
                for future in as_completed(futures):
                    pipeline_name = futures[future]
                    try:
                        result = future.result()
                        self._results[pipeline_name] = result
                        
                        if result.is_success:
                            overall_result.outputs[pipeline_name] = result.outputs
                            for key, value in result.outputs.items():
                                self.context.memory.set(key, value, source_agent=pipeline_name)
                            print(f"  [OK] {pipeline_name} completed")
                        else:
                            overall_result.errors.extend(result.errors)
                            print(f"  [FAILED] {pipeline_name} failed")
                            
                    except Exception as e:
                        error_msg = f"Pipeline '{pipeline_name}' error: {str(e)}"
                        overall_result.add_error(error_msg)
                        print(f"  [ERROR] {error_msg}")
            
            # Check fail_fast between groups
            if self.config.fail_fast and overall_result.errors:
                break
        
        # Calculate total time
        overall_result.execution_time_ms = (time.time() - start_time) * 1000
        
        # Determine final status
        if not overall_result.errors:
            overall_result.status = PipelineStatus.SUCCESS
        elif overall_result.outputs:
            overall_result.status = PipelineStatus.PARTIAL_SUCCESS
        else:
            overall_result.status = PipelineStatus.FAILED
        
        return overall_result
    
    def _execute_pipeline_safe(self, name: str, pipeline: BasePipeline) -> PipelineResult:
        """Execute a pipeline with error handling."""
        try:
            return pipeline.execute(
                context=self.context,
                llm_config=self.llm_config
            )
        except Exception as e:
            result = PipelineResult(status=PipelineStatus.FAILED)
            result.add_error(f"{name}: {str(e)}")
            return result
    
    async def _execute_pipeline_async(self, name: str, pipeline: BasePipeline) -> PipelineResult:
        """Execute a pipeline asynchronously with tracing."""
        try:
            return await pipeline.execute(
                context=self.context,
                llm_config=self.llm_config,
                tracer=self._tracer
            )
        except Exception as e:
            result = PipelineResult(status=PipelineStatus.FAILED)
            result.add_error(f"{name}: {str(e)}")
            return result
    
    async def execute_sequential_async(self, pipeline_order: List[str], **shared_data) -> PipelineResult:
        """
        Execute pipelines sequentially in specified order with async support.
        
        Args:
            pipeline_order: List of pipeline names to execute in order
            **shared_data: Data to share across all pipelines
        """
        print("\n" + "=" * 60)
        print("Sequential Pipeline Execution (Async)")
        print("=" * 60)
        
        start_time = time.time()
        overall_result = PipelineResult(status=PipelineStatus.RUNNING)
        
        # Store shared data in context
        self.context.set_workflow_context(**shared_data)
        
        for pipeline_name in pipeline_order:
            if pipeline_name not in self._pipelines:
                overall_result.add_warning(f"Pipeline '{pipeline_name}' not registered, skipping")
                continue
            
            pipeline = self._pipelines[pipeline_name]
            print(f"\n> Executing: {pipeline_name}")
            
            try:
                # Execute pipeline with context and tracer
                result = await self._execute_pipeline_async(pipeline_name, pipeline)
                
                self._results[pipeline_name] = result
                
                if result.is_success:
                    overall_result.outputs[pipeline_name] = result.outputs
                    # Record outputs for subsequent pipelines
                    for key, value in result.outputs.items():
                        self.context.memory.set(key, value, source_agent=pipeline_name)
                    print(f"  [OK] {pipeline_name} completed")
                else:
                    overall_result.errors.extend(result.errors)
                    print(f"  [FAILED] {pipeline_name} failed")
                    if self.config.fail_fast:
                        break
                        
            except Exception as e:
                error_msg = f"Pipeline '{pipeline_name}' error: {str(e)}"
                overall_result.add_error(error_msg)
                print(f"  [ERROR] {error_msg}")
                if self.config.fail_fast:
                    break
        
        # Calculate total time
        overall_result.execution_time_ms = (time.time() - start_time) * 1000
        
        # Determine final status
        if not overall_result.errors:
            overall_result.status = PipelineStatus.SUCCESS
        elif overall_result.outputs:
            overall_result.status = PipelineStatus.PARTIAL_SUCCESS
        else:
            overall_result.status = PipelineStatus.FAILED
        
        return overall_result
    
    def get_result(self, pipeline_name: str) -> Optional[PipelineResult]:
        """Get result for a specific pipeline."""
        return self._results.get(pipeline_name)
    
    def get_all_results(self) -> Dict[str, PipelineResult]:
        """Get all pipeline results."""
        return self._results.copy()
    
    def get_all_outputs(self) -> Dict[str, Any]:
        """Get combined outputs from all pipelines."""
        outputs = {}
        for name, result in self._results.items():
            if result.is_success:
                outputs.update(result.outputs)
        return outputs
    
    def reset(self):
        """Reset orchestrator state for new execution."""
        self._results.clear()
        self.context.reset()
