

from typing import Dict, Any, List, Optional
from graphbit import Workflow, Node, Executor, LlmConfig
from bitpulse import AutoTracer

from core.pipeline import BasePipeline, PipelineResult, PipelineStatus
from core.memory import ContextManager


class ManagementWorkflow(BasePipeline):
    """
    Multi-agent workflow for generating management reporting content.
    """
    
    def __init__(self, timeout_seconds: int = 120):
        super().__init__("Management Reporting Workflow")
        self.timeout_seconds = timeout_seconds
    
    async def execute(
        self,
        context: Optional[ContextManager] = None,
        llm_config: Optional[LlmConfig] = None,
        management_data: Optional[List[Dict[str, Any]]] = None,
        tracer: Optional[AutoTracer] = None
    ) -> PipelineResult:
        """
        Execute the management reporting workflow.
        
        Args:
            context: Shared context manager
            llm_config: LLM configuration
            management_data: Management data list
            tracer: BitPulse AutoTracer for tracing LLM calls
        """
        result = self._start_execution()
        
        # Get management data from context or parameter
        if management_data is None and context:
            management_data = context.get_data("management_data", [])
        
        if not management_data:
            result.add_error("No management data provided")
            return self._end_execution(success=False)
        
        try:
            # Build the multi-agent workflow
            workflow = self._build_workflow(management_data)
            
            # Execute workflow with tracing
            executor = Executor(llm_config, timeout_seconds=self.timeout_seconds)
            
            if tracer:
                # Use traced executor
                traced_executor = tracer.wrap_executor(executor, llm_config)
                exec_result = await traced_executor.execute(workflow)
            else:
                # Fallback to sync execution
                exec_result = executor.execute(workflow)
            
            if exec_result.is_success():
                outputs = exec_result.get_all_node_outputs()
                
                # Get the final output
                final_content = outputs.get(
                    "Management Quality Validator",
                    outputs.get("Management Content Generator", "")
                )
                
                result.add_output("management_content", final_content)
                result.add_output("personnel_count", len(management_data))
                
                # Record in context
                if context:
                    context.record_agent_output("management_generator", final_content)
                
                print(f"  [OK] Management reporting generated ({len(management_data)} personnel)")
            else:
                result.add_error("Management workflow execution failed")
                
        except Exception as e:
            self._handle_error(e, "Management workflow execution")
        
        return self._end_execution()
    
    def _build_workflow(self, management_data: List[Dict[str, Any]]) -> Workflow:
        """Build the multi-agent workflow for management reporting."""
        workflow = Workflow("Management Reporting Multi-Agent Workflow")
        
        # Format management information
        management_info = self._format_management_info(management_data)
        
        # Agent 1: Content Generator
        generator_agent = Node.agent(
            name="Management Content Generator",
            prompt=f"""You are a professional transfer pricing documentation writer.

Based on the management reporting structure below, generate a natural language narrative 
describing the management hierarchy and reporting relationships.

INSTRUCTIONS:
- Write in professional prose (not bullet points)
- Introduce each person with their name and position
- Explain who they report to and where supervisors are based
- Include any remarks about changes (resignations, replacements)
- Flow naturally as one or two cohesive paragraphs
- Use formal, neutral business language

MANAGEMENT STRUCTURE:
{management_info}

Generate the management hierarchy narrative:""",
            agent_id="management_content_generator"
        )
        
        # Agent 2: Quality Validator
        validator_agent = Node.agent(
            name="Management Quality Validator",
            prompt="""You are a quality control specialist for transfer pricing documentation.

Review the management hierarchy description and ensure it:
1. Is written in cohesive professional prose
2. Clearly describes reporting relationships
3. Uses formal business language
4. Contains no bullet points or lists
5. Mentions all key personnel and their supervisors

If the content meets all criteria, return it unchanged.
If improvements are needed, revise and return the improved version.

Return ONLY the final narrative paragraph(s), nothing else.""",
            agent_id="management_quality_validator"
        )
        
        # Build workflow: Generator -> Validator (sequential)
        gen_id = workflow.add_node(generator_agent)
        val_id = workflow.add_node(validator_agent)
        workflow.connect(gen_id, val_id)
        
        workflow.validate()
        return workflow
    
    def _format_management_info(self, management_data: List[Dict[str, Any]]) -> str:
        """Format management data for the prompt."""
        entries = []
        
        for entry in management_data:
            name_position = entry.get('name_title_position', 'N/A')
            reports_to = entry.get('reports_to', 'N/A')
            
            # Handle list in reports_to
            if isinstance(reports_to, list):
                reports_to = ", ".join(reports_to)
            
            country = entry.get('reporting_country', 'N/A')
            remarks = entry.get('remarks', '')
            
            entry_str = f"""Person: {name_position}
Reports To: {reports_to}
Reporting Country: {country}
Remarks: {remarks if remarks else 'None'}"""
            entries.append(entry_str)
        
        return "\n---\n".join(entries)
