

from typing import Dict, Any, Optional
from graphbit import Workflow, Node, Executor, LlmConfig
from bitpulse import AutoTracer

from core.pipeline import BasePipeline, PipelineResult, PipelineStatus
from core.memory import ContextManager


class EntityWorkflow(BasePipeline):
    """
    Multi-agent workflow for generating entity description content.
    
    Uses parallel specialist agents followed by an aggregator for high-quality output.
    """
    
    def __init__(self, timeout_seconds: int = 120):
        super().__init__("Entity Description Workflow")
        self.timeout_seconds = timeout_seconds
    
    async def execute(
        self,
        context: Optional[ContextManager] = None,
        llm_config: Optional[LlmConfig] = None,
        entity_data: Optional[Dict[str, Any]] = None,
        tracer: Optional[AutoTracer] = None
    ) -> PipelineResult:
        """
        Execute the entity description workflow.
        
        Args:
            context: Shared context manager
            llm_config: LLM configuration
            entity_data: Entity data dictionary (or loaded from context)
            tracer: BitPulse AutoTracer for tracing LLM calls
        """
        result = self._start_execution()
        
        # Get entity data from context or parameter
        if entity_data is None and context:
            entity_data = context.get_data("entity_data", {})
        
        if not entity_data:
            result.add_error("No entity data provided")
            return self._end_execution(success=False)
        
        try:
            # Build the multi-agent workflow
            workflow = self._build_workflow(entity_data)
            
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
                
                # Get the final output from the quality validator or generator
                final_content = outputs.get(
                    "Entity Quality Validator",
                    outputs.get("Entity Content Generator", "")
                )
                
                result.add_output("entity_content", final_content)
                result.add_output("company_name", entity_data.get("Company name", "Unknown"))
                
                # Record in context
                if context:
                    context.record_agent_output("entity_generator", final_content)
                
                print(f"  [OK] Entity description generated for {entity_data.get('Company name', 'Unknown')}")
            else:
                result.add_error("Entity workflow execution failed")
                
        except Exception as e:
            self._handle_error(e, "Entity workflow execution")
        
        return self._end_execution()
    
    def _build_workflow(self, entity_data: Dict[str, Any]) -> Workflow:
        """Build the multi-agent workflow for entity description."""
        workflow = Workflow("Entity Description Multi-Agent Workflow")
        
        # Format entity information
        entity_info = self._format_entity_info(entity_data)
        
        # Agent 1: Content Generator - Main content generation
        generator_agent = Node.agent(
            name="Entity Content Generator",
            prompt=f"""You are a professional transfer pricing documentation writer.

Using the company information below, generate a **short, concise company overview** suitable for a one-paragraph description in transfer pricing documentation.

STRICT INSTRUCTIONS:
- Write **only one paragraph**
- Do NOT use headings, numbering, bullet points, or lists
- Do NOT repeat the company name excessively (use it naturally)
- Use formal, neutral business language
- Focus ONLY on:
  • Year of incorporation
  • Core business activities
  • Key products/services
  • Overall scope of operations
- If information is missing, omit it smoothly

{entity_info}

Generate the comprehensive entity description:""",
            agent_id="entity_content_generator"
        )
        
        # Agent 2: Quality Validator - Validates and improves content
        validator_agent = Node.agent(
            name="Entity Quality Validator",
            prompt="""You are a quality control specialist for transfer pricing documentation.

Review the entity description and ensure it:
1. Is professionally written in one cohesive paragraph
2. Uses formal business language
3. Contains no bullet points, lists, or headings
4. Flows naturally without repetition
5. Is suitable for official transfer pricing documentation

If the content meets all criteria, return it unchanged.
If improvements are needed, revise and return the improved version.

Return ONLY the final paragraph, nothing else.""",
            agent_id="entity_quality_validator"
        )
        
        # Build workflow: Generator -> Validator (sequential)
        gen_id = workflow.add_node(generator_agent)
        val_id = workflow.add_node(validator_agent)
        workflow.connect(gen_id, val_id)
        
        workflow.validate()
        return workflow
    
    def _format_entity_info(self, entity_data: Dict[str, Any]) -> str:
        """Format entity data for the prompt."""
        return f"""
Company Information:
- Company Name: {entity_data.get('Company name', 'N/A')}
- Address: {entity_data.get('Address of company', 'N/A')}
- Tax ID: {entity_data.get('Tax identification number', 'N/A')}
- Management: {entity_data.get('Management', 'N/A')}
- Year of Incorporation: {entity_data.get('Year of incorporation', 'N/A')}
- Principal Activity: {entity_data.get('Principal activity', 'N/A')}

Business Strategy:
{entity_data.get('Local business strategy', 'N/A')}

Local Key Products/Services:
{entity_data.get('Local key products/services', 'N/A')}

Employee Distribution:
- Total Employees: {entity_data.get('Number of employees', 'N/A')}
- Distribution (sales) function: {entity_data.get('number of employees carrying out a distribution (sales) related function', 'N/A')}
- Manufacturing function: {entity_data.get('number of employees carrying out a manufacturing function', 'N/A')}
- R&D: {entity_data.get('number of employees carrying out R&D', 'N/A')}
- Administrative tasks: {entity_data.get('number of employees carrying out administrative tasks', 'N/A')}

Business Relationships:
- Local Customers: {entity_data.get('Local customers (examples)', 'N/A')}
- Local Suppliers: {entity_data.get('Local suppliers (examples)', 'N/A')}
- Local Competitors: {entity_data.get('Local competitors (examples)', 'N/A')}

Significant Changes:
{entity_data.get('Significant changes in the activities and functions performed by the local entity (such as shifts of production functions to other entities, closures, divestures, intangible transfers, restructurings, etc.)', 'N/A')}
"""
