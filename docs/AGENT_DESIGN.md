# Agent Design Documentation

> **Multi-Agent Architecture for Transfer Pricing Documentation**

This document provides a comprehensive overview of the agent-based architecture used in the Transfer Pricing Documentation Generator, including design patterns, implementation details, and best practices.

---

## 📋 Table of Contents

- [Agent Architecture Overview](#agent-architecture-overview)
- [Design Philosophy](#design-philosophy)
- [Agent Types and Responsibilities](#agent-types-and-responsibilities)
- [Workflow Implementation](#workflow-implementation)
- [Tool System](#tool-system)
- [Orchestration Patterns](#orchestration-patterns)
- [Memory and Context Management](#memory-and-context-management)
- [Error Handling](#error-handling)
- [Extensibility](#extensibility)

---

## Agent Architecture Overview

### Multi-Agent System Design

The system employs a **hierarchical multi-agent architecture** where specialized agents collaborate to transform raw data into professional documentation:

```
                    ┌─────────────────────────────┐
                    │     Pipeline Orchestrator   │
                    │  (Coordination & Scheduling) │
                    └─────────────┬───────────────┘
                                  │
          ┌───────────────────────┼───────────────────────┐
          │                       │                       │
          ▼                       ▼                       ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Entity Agent   │     │ Management Agent│     │Transaction Agent│
│                 │     │                 │     │                 │
│ ┌─────────────┐ │     │ ┌─────────────┐ │     │ ┌─────────────┐ │
│ │  Workflow   │ │     │ │  Workflow   │ │     │ │  Workflow   │ │
│ │  (GraphBit) │ │     │ │  (GraphBit) │ │     │ │  (GraphBit) │ │
│ └──────┬──────┘ │     │ └──────┬──────┘ │     │ └──────┬──────┘ │
│        │        │     │        │        │     │        │        │
│ ┌──────▼──────┐ │     │ ┌──────▼──────┐ │     │ ┌──────▼──────┐ │
│ │    Tools    │ │     │ │    Tools    │ │     │ │    Tools    │ │
│ │ load_entity │ │     │ │ load_mgmt   │ │     │ │ load_trans  │ │
│ │ save_content│ │     │ │ save_content│ │     │ │ detect_rgn  │ │
│ └─────────────┘ │     │ └─────────────┘ │     │ │ calc_stats  │ │
└─────────────────┘     └─────────────────┘     │ └─────────────┘ │
                                                └─────────────────┘
```

### Key Architecture Principles

| Principle | Implementation |
|-----------|----------------|
| **Separation of Concerns** | Each agent handles one domain (entity, management, transactions) |
| **Tool-Augmented Reasoning** | Agents use tools for data access and calculations |
| **Declarative Workflows** | GraphBit workflows define agent behavior declaratively |
| **Shared Memory** | Context object enables data sharing between agents |
| **Parallel Execution** | Independent agents run concurrently |

---

## Design Philosophy

### 1. Single Responsibility Agents

Each agent is designed with a **single, well-defined responsibility**:

```python
# Entity Agent - ONLY handles company description
class EntityWorkflow(BasePipeline):
    """Generates company/entity description content."""
    
    def build(self):
        self.workflow = Workflow("entity_description")
        self.workflow.add_node(
            Node.agent(
                name="entity_generator",
                instructions="""Generate a professional company description...""",
                tools=[load_entity_data, save_content]
            )
        )
```

### 2. Composable Workflows

Workflows are **composable building blocks** that can be:
- Executed independently for testing
- Combined into larger pipelines
- Reused across different contexts

```python
# Workflows can be composed
orchestrator.register_pipeline("entity", EntityWorkflow())
orchestrator.register_pipeline("management", ManagementWorkflow())
orchestrator.register_pipeline("transactions", TransactionWorkflow())

# Execute in groups
groups = [
    ["entity", "management"],  # Parallel execution
    ["transactions"]           # Sequential after above
]
orchestrator.execute_parallel(groups)
```

### 3. Tool-First Data Access

Agents **never directly access** files or databases. All data operations go through tools:

```python
@tool("Load entity data from JSON files")
def load_entity_data(data_dir: str) -> dict:
    """Load and validate entity information."""
    path = Path(data_dir) / "description-local-entity.json"
    with open(path) as f:
        return json.load(f)
```

**Why Tool-First?**
- **Testability**: Tools can be mocked in tests
- **Security**: Tools can implement access control
- **Observability**: Tool calls are logged and traced
- **Abstraction**: Data source can change without agent changes

---

## Agent Types and Responsibilities

### Entity Description Agent

**Purpose**: Generate professional company overview and business description.

**Input Data**:
- Company name, address, incorporation date
- Business activities and industry
- Organizational structure
- Strategic positioning

**Output**: Narrative description suitable for official documentation.

```python
class EntityWorkflow(BasePipeline):
    """
    Entity Description Workflow
    
    Responsibilities:
    1. Load company information from JSON
    2. Analyze business context
    3. Generate professional description
    4. Save to output location
    """
    
    def build(self):
        self.workflow = Workflow("entity_description")
        
        # Single node workflow - the agent handles reasoning
        self.workflow.add_node(
            Node.agent(
                name="entity_generator",
                instructions=ENTITY_PROMPT,
                tools=[load_entity_data, format_entity_content]
            )
        )
```

**Agent Prompt Strategy**:
```python
ENTITY_PROMPT = """
You are a transfer pricing documentation specialist generating 
company descriptions for official compliance documents.

TASK: Generate a professional entity description based on the provided data.

REQUIREMENTS:
1. Use formal business language suitable for regulatory documents
2. Include all key company information (name, incorporation, activities)
3. Structure content with clear paragraphs
4. Maintain factual accuracy - do not invent information
5. Length: 2-4 paragraphs

OUTPUT FORMAT:
- Return ONLY the description text
- No headers or formatting markers
- Professional tone throughout
"""
```

### Management Report Agent

**Purpose**: Generate organizational structure and management reporting content.

**Input Data**:
- Personnel information (names, roles)
- Reporting structure
- Functional responsibilities

**Output**: Management structure narrative with reporting relationships.

```python
class ManagementWorkflow(BasePipeline):
    """
    Management Reporting Workflow
    
    Generates content about:
    - Management team structure
    - Reporting relationships
    - Functional responsibilities
    """
    
    SYSTEM_PROMPT = """
    You are documenting the management structure for transfer pricing purposes.
    
    Focus on:
    - Key personnel and their roles
    - Decision-making authority
    - Functional reporting lines
    - Relevant for transfer pricing analysis
    """
```

### Transaction Summary Agent

**Purpose**: Analyze and summarize intercompany transactions.

**Input Data**:
- Transaction types (A1, B1, E1, etc.)
- Counterparty information
- Transaction values (EUR/USD)
- Contract details

**Output**: Transaction-by-transaction analysis with regional context.

```python
class TransactionWorkflow(BasePipeline):
    """
    Transaction Analysis Workflow
    
    Complex workflow that:
    1. Groups transactions by type
    2. Detects regions for each transaction
    3. Calculates statistical measures
    4. Generates summary for each type
    """
    
    def build(self):
        self.workflow = Workflow("transaction_analysis")
        
        # Multi-node workflow for complex processing
        self.workflow.add_node(
            Node.agent(
                name="transaction_analyzer",
                instructions=TRANSACTION_PROMPT,
                tools=[
                    load_transaction_data,
                    detect_region,
                    calculate_quantiles,
                    save_transaction_summary
                ]
            )
        )
```

**Transaction Types Handled**:

| Code | Type | Description |
|------|------|-------------|
| A1 | Contract Manufacturing | Production agreements |
| A2 | Component Supply | Parts and materials |
| B1 | Limited Risk Distribution | Sales activities |
| B2 | Customer Tooling | Equipment provision |
| C1 | Technology License | IP licensing |
| C2 | Trademark License | Brand licensing |
| D1-D10 | Services | Various service types |
| E1 | Cash Pooling | Treasury services |
| E2 | Intercompany Loan | Financing |
| F1-F4 | Cost Allocations | Shared costs |

---

## Workflow Implementation

### Workflow Structure

Each workflow follows the GraphBit pattern:

```python
from graphbit import Workflow, Node, Executor, LlmConfig

class TransactionWorkflow(BasePipeline):
    def __init__(self, timeout_seconds: int = 120):
        self.timeout = timeout_seconds
        self.workflow = None
        self.tools = []
        
    def build(self):
        """Build the workflow graph."""
        self.workflow = Workflow("transactions")
        
        # Define the agent node
        agent_node = Node.agent(
            name="transaction_agent",
            instructions=self.get_prompt(),
            tools=self.get_tools()
        )
        
        self.workflow.add_node(agent_node)
        
    def get_tools(self):
        """Return tools available to this agent."""
        return [
            load_transaction_data,
            group_transactions_by_type,
            detect_region,
            calculate_transaction_quantiles,
            save_json_file
        ]
        
    def execute(self, llm_config: LlmConfig, context: dict) -> dict:
        """Execute the workflow."""
        if not self.workflow:
            self.build()
            
        executor = Executor(
            workflow=self.workflow,
            llm_config=llm_config
        )
        
        result = executor.run(
            input_data=context,
            timeout=self.timeout
        )
        
        return result
```

### Node Types

GraphBit supports different node types:

```python
# Agent Node - LLM with tools
agent_node = Node.agent(
    name="analyzer",
    instructions="Analyze the data...",
    tools=[tool1, tool2]
)

# Function Node - Pure Python execution
def process_data(input_data):
    return {"processed": True, **input_data}

function_node = Node.function(
    name="processor",
    func=process_data
)

# Router Node - Conditional branching
router_node = Node.router(
    name="router",
    routes={
        "path_a": condition_a,
        "path_b": condition_b
    }
)
```

### Workflow Composition

Complex workflows can be built from smaller components:

```python
class ComplexWorkflow(BasePipeline):
    def build(self):
        self.workflow = Workflow("complex_pipeline")
        
        # Stage 1: Data Loading
        load_node = Node.function(
            name="loader",
            func=self.load_all_data
        )
        
        # Stage 2: Analysis (Agent)
        analyze_node = Node.agent(
            name="analyzer",
            instructions="Analyze patterns...",
            tools=[pattern_detector, anomaly_finder]
        )
        
        # Stage 3: Report Generation (Agent)
        report_node = Node.agent(
            name="reporter",
            instructions="Generate report...",
            tools=[format_report, save_output]
        )
        
        # Connect nodes
        self.workflow.add_node(load_node)
        self.workflow.add_node(analyze_node)
        self.workflow.add_node(report_node)
        
        # Define edges
        self.workflow.add_edge(load_node, analyze_node)
        self.workflow.add_edge(analyze_node, report_node)
```

---

## Tool System

### Tool Definition

Tools are defined using the `@tool` decorator:

```python
from graphbit import tool

@tool("Load entity data from JSON file for analysis")
def load_entity_data(data_dir: str) -> dict:
    """
    Load entity description data from the data directory.
    
    Args:
        data_dir: Path to directory containing JSON files
        
    Returns:
        Dictionary containing entity information
    """
    file_path = Path(data_dir) / "description-local-entity.json"
    
    if not file_path.exists():
        raise FileNotFoundError(f"Entity file not found: {file_path}")
        
    with open(file_path, 'r') as f:
        data = json.load(f)
        
    return {
        "company_name": data.get("Company name", ""),
        "address": data.get("Address of company", ""),
        "business_activities": data.get("Main business activities", ""),
        "incorporation_year": data.get("Year of incorporation", ""),
        "raw_data": data
    }
```

### Tool Categories

**Data Loading Tools**:
```python
@tool("Load management reporting data")
def load_management_data(data_dir: str) -> dict: ...

@tool("Load IC transaction volume data")  
def load_transaction_data(data_dir: str) -> list: ...

@tool("Load unique transaction types")
def load_unique_transactions(data_dir: str) -> list: ...
```

**Data Processing Tools**:
```python
@tool("Group transactions by type code")
def group_transactions_by_type(transactions: list) -> dict: ...

@tool("Calculate quantile statistics for transactions")
def calculate_transaction_quantiles(transactions: list) -> dict: ...

@tool("Detect geographic region from entity names")
def detect_region(entity_name: str) -> str: ...
```

**Output Tools**:
```python
@tool("Save JSON data to file")
def save_json_file(data: dict, output_path: str) -> str: ...

@tool("Format content for document insertion")
def format_entity_content(content: str, company_name: str) -> dict: ...
```

### Tool Best Practices

1. **Clear Descriptions**: The description is what the LLM sees
   ```python
   # Good - descriptive
   @tool("Calculate interquartile range statistics for benchmark comparison")
   
   # Bad - vague
   @tool("Calculate stats")
   ```

2. **Type Hints**: Always include type hints for parameters
   ```python
   def calculate_quantiles(
       values: list[float],
       percentiles: list[int] = [25, 50, 75]
   ) -> dict[str, float]:
   ```

3. **Error Handling**: Tools should handle errors gracefully
   ```python
   @tool("Load data file")
   def load_file(path: str) -> dict:
       try:
           with open(path) as f:
               return json.load(f)
       except FileNotFoundError:
           return {"error": f"File not found: {path}"}
       except json.JSONDecodeError:
           return {"error": f"Invalid JSON in: {path}"}
   ```

4. **Idempotency**: Tools should be safe to call multiple times
   ```python
   @tool("Save content to file")
   def save_content(data: dict, path: str) -> str:
       # Overwrites safely
       Path(path).parent.mkdir(parents=True, exist_ok=True)
       with open(path, 'w') as f:
           json.dump(data, f, indent=2)
       return f"Saved to {path}"
   ```

---

## Orchestration Patterns

### Pipeline Orchestrator

The `PipelineOrchestrator` manages workflow execution:

```python
from core.orchestrator import PipelineOrchestrator, OrchestratorConfig

class PipelineOrchestrator:
    """
    Coordinates multiple workflows with:
    - Parallel execution support
    - Shared memory context
    - Error handling and recovery
    - Progress tracking
    """
    
    def __init__(self, llm_config: LlmConfig, config: OrchestratorConfig):
        self.llm_config = llm_config
        self.config = config
        self.pipelines: Dict[str, BasePipeline] = {}
        self.context = SharedMemoryContext()
        
    def register_pipeline(self, name: str, pipeline: BasePipeline):
        """Register a workflow pipeline."""
        self.pipelines[name] = pipeline
        
    def execute_parallel(self, groups: List[List[str]]) -> OrchestratorResult:
        """
        Execute pipeline groups.
        
        Groups are executed sequentially.
        Pipelines within a group execute in parallel.
        
        Example:
            groups = [
                ["entity", "management"],  # Run in parallel
                ["transactions"]            # Run after above complete
            ]
        """
        outputs = {}
        
        for group in groups:
            print(f"📦 Executing Group: {group}")
            
            if self.config.enable_parallel_execution:
                # Parallel execution within group
                with ThreadPoolExecutor(max_workers=self.config.max_concurrent_workflows) as executor:
                    futures = {
                        name: executor.submit(self._execute_single, name)
                        for name in group
                    }
                    for name, future in futures.items():
                        outputs[name] = future.result()
            else:
                # Sequential execution
                for name in group:
                    outputs[name] = self._execute_single(name)
                    
        return OrchestratorResult(is_success=True, outputs=outputs)
```

### Execution Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    Orchestrator.execute_parallel()              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ Group 1: ["entity", "management"]                               │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │              ThreadPoolExecutor                             │ │
│ │  ┌───────────────────┐     ┌───────────────────┐           │ │
│ │  │ entity_workflow   │     │ management_workflow│           │ │
│ │  │   .execute()      │     │   .execute()      │           │ │
│ │  └─────────┬─────────┘     └─────────┬─────────┘           │ │
│ │            │                         │                      │ │
│ │            ▼                         ▼                      │ │
│ │     entity_output            management_output              │ │
│ └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ (wait for completion)
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ Group 2: ["transactions"]                                       │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │              Sequential Execution                           │ │
│ │  ┌───────────────────┐                                     │ │
│ │  │transaction_workflow│                                     │ │
│ │  │   .execute()      │                                     │ │
│ │  └─────────┬─────────┘                                     │ │
│ │            │                                                │ │
│ │            ▼                                                │ │
│ │    transaction_output                                       │ │
│ └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              OrchestratorResult                                 │
│  {                                                              │
│    "is_success": true,                                          │
│    "outputs": {                                                 │
│      "entity": { ... },                                         │
│      "management": { ... },                                     │
│      "transactions": { ... }                                    │
│    }                                                            │
│  }                                                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Memory and Context Management

### Shared Memory Context

Agents share context through a `SharedMemoryContext` object:

```python
from dataclasses import dataclass, field
from typing import Any, Dict

@dataclass
class SharedMemoryContext:
    """
    Shared memory for cross-workflow data sharing.
    
    Allows workflows to:
    - Access common input data
    - Share intermediate results
    - Store outputs for aggregation
    """
    
    # Input data (read-only after initialization)
    entity_data: Dict[str, Any] = field(default_factory=dict)
    management_data: Dict[str, Any] = field(default_factory=dict)
    transaction_data: List[Dict] = field(default_factory=list)
    grouped_transactions: Dict[str, List] = field(default_factory=dict)
    
    # Output data (written by workflows)
    outputs: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    workflow_status: Dict[str, str] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    
    def set_workflow_context(self, **kwargs):
        """Set input context data."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
                
    def get_context_for_workflow(self, workflow_name: str) -> dict:
        """Get context dictionary for a specific workflow."""
        return {
            "entity_data": self.entity_data,
            "management_data": self.management_data,
            "transaction_data": self.transaction_data,
            "grouped_transactions": self.grouped_transactions,
            "workflow_name": workflow_name
        }
        
    def store_output(self, workflow_name: str, output: dict):
        """Store workflow output."""
        self.outputs[workflow_name] = output
        self.workflow_status[workflow_name] = "completed"
```

### Context Flow

```
┌────────────────────────────────────────────────────────────────────────┐
│                        SharedMemoryContext                              │
├────────────────────────────────────────────────────────────────────────┤
│ Input Data (Immutable)                                                 │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐                    │
│ │ entity_data  │ │management_   │ │transaction_  │                    │
│ │              │ │ data         │ │ data         │                    │
│ └──────┬───────┘ └──────┬───────┘ └──────┬───────┘                    │
│        │                │                │                             │
│        ▼                ▼                ▼                             │
│ ┌────────────────────────────────────────────────────────────────┐    │
│ │              Workflow Execution                                 │    │
│ │  entity_workflow ──> entity_output                             │    │
│ │  management_workflow ──> management_output                     │    │
│ │  transaction_workflow ──> transaction_output                   │    │
│ └────────────────────────────────────────────────────────────────┘    │
│        │                │                │                             │
│        ▼                ▼                ▼                             │
│ Output Data (Accumulated)                                              │
│ ┌──────────────────────────────────────────────────────────────┐      │
│ │ outputs = {                                                   │      │
│ │   "entity": {"entity_content": "...", "company_name": "..."},│      │
│ │   "management": {"management_content": "..."},               │      │
│ │   "transactions": {"transaction_summaries": {...}}           │      │
│ │ }                                                             │      │
│ └──────────────────────────────────────────────────────────────┘      │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Error Handling

### Error Handling Strategy

```python
class OrchestratorConfig:
    fail_fast: bool = False  # Continue on workflow failure
    max_retries: int = 2     # Retry failed workflows
    timeout_seconds: int = 300

class PipelineOrchestrator:
    def _execute_single(self, name: str) -> dict:
        """Execute a single workflow with error handling."""
        pipeline = self.pipelines.get(name)
        
        for attempt in range(self.config.max_retries + 1):
            try:
                context = self.context.get_context_for_workflow(name)
                result = pipeline.execute(self.llm_config, context)
                
                self.context.store_output(name, result)
                return result
                
            except TimeoutError as e:
                if attempt < self.config.max_retries:
                    print(f"⏱️ {name} timed out, retrying...")
                    continue
                raise
                
            except Exception as e:
                self.context.errors.append(f"{name}: {str(e)}")
                
                if self.config.fail_fast:
                    raise
                    
                return {"error": str(e), "workflow": name}
```

### Error Recovery

Workflows can implement recovery strategies:

```python
class TransactionWorkflow(BasePipeline):
    def execute(self, llm_config: LlmConfig, context: dict) -> dict:
        try:
            return self._execute_full(llm_config, context)
        except RateLimitError:
            # Fall back to chunked processing
            return self._execute_chunked(llm_config, context)
        except TokenLimitError:
            # Summarize input and retry
            summarized_context = self._summarize_context(context)
            return self._execute_full(llm_config, summarized_context)
```

---

## Extensibility

### Adding New Agents

To add a new agent type:

1. **Create the Workflow**:
```python
# workflows/new_agent_workflow.py
from core.base_pipeline import BasePipeline
from graphbit import Workflow, Node

class NewAgentWorkflow(BasePipeline):
    def __init__(self, timeout_seconds: int = 120):
        self.timeout = timeout_seconds
        self.workflow = None
        
    def build(self):
        self.workflow = Workflow("new_agent")
        self.workflow.add_node(
            Node.agent(
                name="new_agent",
                instructions="""Your agent instructions here...""",
                tools=[your_tool1, your_tool2]
            )
        )
        
    def execute(self, llm_config, context):
        if not self.workflow:
            self.build()
        executor = Executor(workflow=self.workflow, llm_config=llm_config)
        return executor.run(input_data=context, timeout=self.timeout)
```

2. **Create Tools**:
```python
# tools/new_agent_tools.py
from graphbit import tool

@tool("Description of what the tool does")
def your_tool1(param1: str, param2: int) -> dict:
    """Detailed docstring."""
    # Implementation
    return {"result": "..."}
```

3. **Register with Orchestrator**:
```python
from workflows.new_agent_workflow import NewAgentWorkflow

orchestrator.register_pipeline("new_agent", NewAgentWorkflow())
```

### Customizing Agent Behavior

Agents can be customized through:

1. **Prompt Engineering**: Modify the instructions
2. **Tool Selection**: Add/remove available tools
3. **Workflow Structure**: Add nodes, edges, conditions
4. **Configuration**: Timeout, retries, temperature

---

## Best Practices Summary

| Area | Practice |
|------|----------|
| **Agent Design** | Single responsibility, clear boundaries |
| **Tools** | Descriptive names, type hints, error handling |
| **Prompts** | Clear instructions, examples, constraints |
| **Memory** | Immutable inputs, accumulated outputs |
| **Errors** | Graceful degradation, logging, retries |
| **Testing** | Mock tools, test workflows independently |

---

## Related Documentation

- [README - Project Overview](../README.md)
- [GraphBit Framework Guide](./GRAPHBIT_GUIDE.md)
