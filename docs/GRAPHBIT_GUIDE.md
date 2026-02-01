# GraphBit Framework Guide

> **A Comprehensive Guide to GraphBit for Multi-Agent Orchestration**

This document explains how GraphBit is used in the Transfer Pricing Documentation Generator, compares it with alternatives like LangGraph, and provides best practices for implementation.

---

## 📋 Table of Contents

- [What is GraphBit](#what-is-graphbit)
- [Why GraphBit Over LangGraph](#why-graphbit-over-langgraph)
- [Core Concepts](#core-concepts)
- [Implementation Guide](#implementation-guide)
- [Usage in This Project](#usage-in-this-project)
- [Comparison with Other Frameworks](#comparison-with-other-frameworks)
- [Limitations and Considerations](#limitations-and-considerations)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

---

## What is GraphBit

GraphBit is a **lightweight, graph-based workflow orchestration framework** for building multi-agent AI systems. It provides:

- **Declarative Workflow Definition**: Define agent workflows as directed graphs
- **Tool-Augmented Agents**: Agents can call Python functions as tools
- **Simple API**: Minimal boilerplate for common patterns
- **Flexible Execution**: Support for sequential and parallel execution

### Key Components

```python
from graphbit import Workflow, Node, Executor, LlmConfig, tool

# 1. Define a tool
@tool("Load data from JSON file")
def load_data(path: str) -> dict:
    with open(path) as f:
        return json.load(f)

# 2. Create a workflow
workflow = Workflow("my_workflow")

# 3. Add an agent node
workflow.add_node(
    Node.agent(
        name="analyzer",
        instructions="Analyze the data...",
        tools=[load_data]
    )
)

# 4. Configure LLM
llm_config = LlmConfig(
    provider="azure",
    model="gpt-4o-mini",
    api_key="..."
)

# 5. Execute
executor = Executor(workflow=workflow, llm_config=llm_config)
result = executor.run(input_data={"path": "data.json"})
```

---

## Why GraphBit Over LangGraph

### Feature Comparison

| Feature | GraphBit | LangGraph |
|---------|----------|-----------|
| **Learning Curve** | ⭐ Simple | ⭐⭐⭐ Steep |
| **Dependencies** | Minimal | Heavy (LangChain ecosystem) |
| **Setup Time** | Minutes | Hours |
| **Tool Definition** | `@tool("desc")` decorator | Complex schemas |
| **Workflow Definition** | Graph API | State machine |
| **Debugging** | Straightforward | Complex traces |
| **Production Ready** | Good for specific use cases | Enterprise-grade |
| **Flexibility** | Moderate | Very High |
| **Community** | Growing | Large |

### Detailed Comparison

#### 1. Simplicity

**GraphBit**:
```python
@tool("Load customer data")
def load_customers(path: str) -> list:
    return json.load(open(path))

workflow = Workflow("process")
workflow.add_node(Node.agent(
    name="processor",
    instructions="Process customer data",
    tools=[load_customers]
))
```

**LangGraph**:
```python
from langchain_core.tools import tool
from langgraph.graph import StateGraph
from typing import TypedDict

class State(TypedDict):
    customers: list
    result: str

@tool
def load_customers(path: str) -> list:
    """Load customer data from file"""
    return json.load(open(path))

def process_node(state: State) -> State:
    # Complex state manipulation
    ...

graph = StateGraph(State)
graph.add_node("process", process_node)
graph.set_entry_point("process")
graph.set_finish_point("process")
app = graph.compile()
```

#### 2. Tool Definition

**GraphBit** - Simple decorator with positional description:
```python
@tool("Description goes here as first positional argument")
def my_tool(param: str) -> dict:
    return {"result": param}
```

**LangGraph/LangChain** - Requires structured approach:
```python
from langchain_core.tools import tool

@tool
def my_tool(param: str) -> dict:
    """Description in docstring. 
    
    Args:
        param: The parameter description
    """
    return {"result": param}

# OR using StructuredTool
from langchain_core.tools import StructuredTool
from pydantic import BaseModel

class MyToolInput(BaseModel):
    param: str

tool = StructuredTool.from_function(
    func=my_tool,
    name="my_tool",
    description="Description here",
    args_schema=MyToolInput
)
```

#### 3. State Management

**GraphBit** - Context dictionary:
```python
result = executor.run(input_data={"key": "value"})
# Access: result["output"]
```

**LangGraph** - TypedDict state:
```python
class GraphState(TypedDict):
    input_key: str
    intermediate_result: str
    final_output: str
    
# State is passed between all nodes
def node_function(state: GraphState) -> GraphState:
    state["intermediate_result"] = process(state["input_key"])
    return state
```

### When to Choose GraphBit

✅ **Use GraphBit when:**
- Building domain-specific agents (like this transfer pricing system)
- Need quick prototyping and iteration
- Team is not familiar with LangChain ecosystem
- Project has clear, linear workflows
- Minimal external dependencies preferred
- Hackathon or MVP development

❌ **Consider LangGraph when:**
- Building complex, highly dynamic workflows
- Need advanced features (checkpointing, streaming)
- Integration with LangChain tools ecosystem
- Enterprise-grade monitoring required
- Complex branching and looping logic

---

## Core Concepts

### 1. Workflow

A `Workflow` is a directed graph of nodes:

```python
from graphbit import Workflow

# Create workflow with unique name
workflow = Workflow("entity_description")

# Workflows can have metadata
workflow = Workflow(
    name="entity_description",
    description="Generates company descriptions",
    version="1.0.0"
)
```

### 2. Nodes

Nodes represent processing steps in the workflow:

#### Agent Node
```python
from graphbit import Node

agent_node = Node.agent(
    name="analyzer",           # Unique identifier
    instructions="""           # System prompt for the agent
        You are a data analyst.
        Analyze the provided data and return insights.
    """,
    tools=[tool1, tool2]       # Available tools
)

workflow.add_node(agent_node)
```

#### Function Node
```python
def preprocess(data: dict) -> dict:
    """Pure Python processing - no LLM."""
    return {"processed": True, **data}

function_node = Node.function(
    name="preprocessor",
    func=preprocess
)

workflow.add_node(function_node)
```

#### Router Node
```python
def route_condition(data: dict) -> str:
    """Return the name of the next node."""
    if data.get("type") == "A":
        return "node_a"
    return "node_b"

router_node = Node.router(
    name="router",
    condition=route_condition
)
```

### 3. Edges

Edges connect nodes and define execution flow:

```python
# Linear flow
workflow.add_edge(node_a, node_b)
workflow.add_edge(node_b, node_c)

# Branching with router
workflow.add_edge(router_node, node_a, condition="path_a")
workflow.add_edge(router_node, node_b, condition="path_b")

# Merging
workflow.add_edge(node_a, final_node)
workflow.add_edge(node_b, final_node)
```

### 4. Tools

Tools are Python functions that agents can call:

```python
from graphbit import tool

@tool("Calculate sum of numbers in a list")
def calculate_sum(numbers: list[float]) -> float:
    """
    Calculate the sum of a list of numbers.
    
    Args:
        numbers: List of numbers to sum
        
    Returns:
        The sum of all numbers
    """
    return sum(numbers)
```

**Important**: The `@tool` decorator takes the description as the **first positional argument**, not as a keyword argument.

```python
# ✅ Correct
@tool("This is the tool description")
def my_tool(): ...

# ❌ Incorrect
@tool(description="This is the tool description")
def my_tool(): ...
```

### 5. Executor

The `Executor` runs workflows:

```python
from graphbit import Executor, LlmConfig

# Configure LLM
llm_config = LlmConfig(
    provider="azure",
    model="gpt-4o-mini",
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_base=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version="2024-02-15-preview"
)

# Create executor
executor = Executor(
    workflow=workflow,
    llm_config=llm_config
)

# Run with input
result = executor.run(
    input_data={"data_path": "/path/to/data"},
    timeout=120  # Optional timeout in seconds
)
```

### 6. LlmConfig

Configuration for LLM providers:

```python
# Azure OpenAI
azure_config = LlmConfig(
    provider="azure",
    model="gpt-4o-mini",
    api_key="your-key",
    api_base="https://your-resource.openai.azure.com",
    api_version="2024-02-15-preview",
    temperature=0.7,
    max_tokens=4096
)

# OpenAI
openai_config = LlmConfig(
    provider="openai",
    model="gpt-4o",
    api_key="sk-..."
)

# Anthropic
anthropic_config = LlmConfig(
    provider="anthropic",
    model="claude-3-sonnet-20240229",
    api_key="sk-ant-..."
)
```

---

## Implementation Guide

### Basic Workflow

```python
from graphbit import Workflow, Node, Executor, LlmConfig, tool
import json

# Step 1: Define tools
@tool("Load JSON data from file")
def load_json(file_path: str) -> dict:
    with open(file_path) as f:
        return json.load(f)

@tool("Save content to file")
def save_file(content: str, output_path: str) -> str:
    with open(output_path, 'w') as f:
        f.write(content)
    return f"Saved to {output_path}"

# Step 2: Create workflow
workflow = Workflow("content_generator")

# Step 3: Add agent node
workflow.add_node(
    Node.agent(
        name="generator",
        instructions="""
        You are a content generator.
        
        1. Load the data using the load_json tool
        2. Analyze the data
        3. Generate appropriate content
        4. Save using save_file tool
        
        Return a summary of what you generated.
        """,
        tools=[load_json, save_file]
    )
)

# Step 4: Configure and execute
llm_config = LlmConfig(
    provider="azure",
    model="gpt-4o-mini",
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_base=os.getenv("AZURE_OPENAI_ENDPOINT")
)

executor = Executor(workflow=workflow, llm_config=llm_config)
result = executor.run(input_data={
    "file_path": "input/data.json",
    "output_path": "output/result.txt"
})

print(result)
```

### Multi-Node Workflow

```python
workflow = Workflow("analysis_pipeline")

# Node 1: Data Loading
load_node = Node.function(
    name="loader",
    func=lambda ctx: {**ctx, "data": load_data(ctx["path"])}
)

# Node 2: Analysis Agent
analyze_node = Node.agent(
    name="analyzer",
    instructions="Analyze the loaded data and identify patterns.",
    tools=[pattern_finder, anomaly_detector]
)

# Node 3: Report Generation Agent
report_node = Node.agent(
    name="reporter",
    instructions="Generate a report based on the analysis.",
    tools=[format_report, save_report]
)

# Add nodes and edges
workflow.add_node(load_node)
workflow.add_node(analyze_node)
workflow.add_node(report_node)

workflow.add_edge(load_node, analyze_node)
workflow.add_edge(analyze_node, report_node)
```

### Conditional Workflow

```python
workflow = Workflow("conditional_pipeline")

# Router to decide path
def route_by_type(context: dict) -> str:
    data_type = context.get("data", {}).get("type", "unknown")
    if data_type == "financial":
        return "financial_agent"
    elif data_type == "operational":
        return "operational_agent"
    return "general_agent"

router = Node.router(
    name="type_router",
    condition=route_by_type
)

# Different agents for different data types
financial_agent = Node.agent(
    name="financial_agent",
    instructions="Analyze financial data...",
    tools=[financial_tools]
)

operational_agent = Node.agent(
    name="operational_agent",
    instructions="Analyze operational data...",
    tools=[operational_tools]
)

general_agent = Node.agent(
    name="general_agent",
    instructions="Analyze general data...",
    tools=[general_tools]
)

# Build graph
workflow.add_node(router)
workflow.add_node(financial_agent)
workflow.add_node(operational_agent)
workflow.add_node(general_agent)

workflow.add_edge(router, financial_agent, condition="financial_agent")
workflow.add_edge(router, operational_agent, condition="operational_agent")
workflow.add_edge(router, general_agent, condition="general_agent")
```

---

## Usage in This Project

### Project Architecture with GraphBit

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Main Application                                │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    PipelineOrchestrator                          │   │
│  │                                                                  │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │   │
│  │  │EntityWorkflow│  │MgmtWorkflow │  │TransWorkflow│              │   │
│  │  │             │  │             │  │             │              │   │
│  │  │ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌─────────┐ │              │   │
│  │  │ │GraphBit │ │  │ │GraphBit │ │  │ │GraphBit │ │              │   │
│  │  │ │Workflow │ │  │ │Workflow │ │  │ │Workflow │ │              │   │
│  │  │ └────┬────┘ │  │ └────┬────┘ │  │ └────┬────┘ │              │   │
│  │  │      │      │  │      │      │  │      │      │              │   │
│  │  │ ┌────▼────┐ │  │ ┌────▼────┐ │  │ ┌────▼────┐ │              │   │
│  │  │ │Executor │ │  │ │Executor │ │  │ │Executor │ │              │   │
│  │  │ └─────────┘ │  │ └─────────┘ │  │ └─────────┘ │              │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘              │   │
│  │                                                                  │   │
│  │                    ┌───────────────┐                            │   │
│  │                    │   LlmConfig   │                            │   │
│  │                    │  (Azure GPT)  │                            │   │
│  │                    └───────────────┘                            │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### Entity Description Workflow

```python
# workflows/entity_workflow.py
from graphbit import Workflow, Node, Executor
from tools.entity_tools import load_entity_data, save_entity_content

class EntityWorkflow:
    """
    Workflow for generating entity/company descriptions.
    
    Uses GraphBit to orchestrate:
    1. Loading company data
    2. Generating professional description
    3. Saving output
    """
    
    def __init__(self, timeout_seconds: int = 120):
        self.timeout = timeout_seconds
        self.workflow = None
        
    def build(self):
        """Construct the GraphBit workflow."""
        self.workflow = Workflow("entity_description")
        
        # Single agent node that handles the full process
        self.workflow.add_node(
            Node.agent(
                name="entity_generator",
                instructions="""
                You are a transfer pricing documentation specialist.
                
                Your task is to generate a professional company description
                for official transfer pricing documentation.
                
                Steps:
                1. Use load_entity_data to get company information
                2. Analyze the data (name, address, activities, etc.)
                3. Write a professional 2-4 paragraph description
                4. Use save_entity_content to save the result
                
                Requirements:
                - Formal business language
                - Include all key company details
                - Suitable for regulatory documents
                - Factually accurate (don't invent information)
                """,
                tools=[load_entity_data, save_entity_content]
            )
        )
        
    def execute(self, llm_config, context: dict) -> dict:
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

### Transaction Summary Workflow

```python
# workflows/transaction_workflow.py
from graphbit import Workflow, Node, Executor
from tools.transaction_tools import (
    load_transaction_data,
    group_by_transaction_type,
    detect_region,
    calculate_quantiles,
    save_transaction_summary
)

class TransactionWorkflow:
    """
    Workflow for analyzing and summarizing IC transactions.
    
    Handles complex multi-step analysis:
    1. Load all transaction data
    2. Group by transaction type
    3. Detect regions for counterparties
    4. Calculate statistical measures
    5. Generate summaries per type
    """
    
    def build(self):
        self.workflow = Workflow("transaction_analysis")
        
        # Complex agent with multiple tools
        self.workflow.add_node(
            Node.agent(
                name="transaction_analyzer",
                instructions="""
                You are analyzing intercompany transactions for transfer pricing.
                
                Process:
                1. Load transaction data using load_transaction_data
                2. Group transactions by type (A1, B1, E1, etc.)
                3. For each transaction group:
                   a. Detect regions using detect_region
                   b. Calculate statistics using calculate_quantiles
                   c. Generate a summary narrative
                4. Save all summaries using save_transaction_summary
                
                Output Format:
                - Each transaction type gets its own summary
                - Include transaction count, total value, regions involved
                - Maintain professional tone for documentation
                """,
                tools=[
                    load_transaction_data,
                    group_by_transaction_type,
                    detect_region,
                    calculate_quantiles,
                    save_transaction_summary
                ]
            )
        )
```

### Tool Definitions Used

```python
# tools/entity_tools.py
from graphbit import tool
from pathlib import Path
import json

@tool("Load entity description data from JSON files in the data directory")
def load_entity_data(data_dir: str) -> dict:
    """Load company/entity information."""
    file_path = Path(data_dir) / "description-local-entity.json"
    
    with open(file_path) as f:
        data = json.load(f)
    
    return {
        "company_name": data.get("Company name", ""),
        "address": data.get("Address of company", ""),
        "main_activities": data.get("Main business activities", ""),
        "year_incorporated": data.get("Year of incorporation", ""),
        "industry": data.get("Industry", ""),
        "raw_data": data
    }

@tool("Save generated entity content to the output directory")
def save_entity_content(content: str, company_name: str, output_dir: str) -> str:
    """Save entity description content."""
    output_path = Path(output_dir) / "description-local-entity-content.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    result = {
        "company_name": company_name,
        "entity_content": content,
        "generated_at": datetime.now().isoformat()
    }
    
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2)
    
    return f"Saved entity content to {output_path}"

# tools/transaction_tools.py
@tool("Detect geographic region from entity or company name")
def detect_region(entity_name: str) -> str:
    """
    Detect region based on entity name patterns.
    
    Regions: EMEA, APAC, Americas, Other
    """
    entity_lower = entity_name.lower()
    
    # EMEA patterns
    if any(p in entity_lower for p in ['germany', 'france', 'uk', 'spain', 'italy']):
        return "EMEA"
    
    # APAC patterns  
    if any(p in entity_lower for p in ['china', 'japan', 'korea', 'india', 'singapore']):
        return "APAC"
    
    # Americas patterns
    if any(p in entity_lower for p in ['usa', 'canada', 'mexico', 'brazil']):
        return "Americas"
    
    return "Other"

@tool("Calculate quantile statistics for transaction values")
def calculate_quantiles(values: list[float]) -> dict:
    """Calculate Q1, Q2 (median), Q3 for benchmarking."""
    import numpy as np
    
    if not values:
        return {"error": "No values provided"}
    
    arr = np.array(values)
    return {
        "min": float(np.min(arr)),
        "q1": float(np.percentile(arr, 25)),
        "median": float(np.percentile(arr, 50)),
        "q3": float(np.percentile(arr, 75)),
        "max": float(np.max(arr)),
        "mean": float(np.mean(arr)),
        "count": len(values)
    }
```

---

## Comparison with Other Frameworks

### GraphBit vs LangGraph vs CrewAI vs AutoGen

| Aspect | GraphBit | LangGraph | CrewAI | AutoGen |
|--------|----------|-----------|--------|---------|
| **Primary Use** | Workflow orchestration | State machine agents | Role-based crews | Conversational agents |
| **Complexity** | Low | High | Medium | Medium |
| **Learning Curve** | 1-2 hours | 1-2 days | 4-8 hours | 4-8 hours |
| **Dependencies** | Minimal | LangChain ecosystem | OpenAI-centric | Microsoft stack |
| **Tool Definition** | Simple decorator | Schema-based | Method-based | Function registration |
| **State Management** | Dictionary | TypedDict | Implicit | Memory |
| **Multi-Agent** | Via orchestrator | Native | Native | Native |
| **Streaming** | Limited | Full support | Limited | Full support |
| **Debugging** | Straightforward | Complex tracing | Task-based logs | Conversation logs |

### Code Comparison: Simple Agent

**GraphBit**:
```python
@tool("Search for information")
def search(query: str) -> str:
    return f"Results for: {query}"

workflow = Workflow("search_agent")
workflow.add_node(Node.agent(
    name="searcher",
    instructions="Search and summarize information",
    tools=[search]
))
executor = Executor(workflow=workflow, llm_config=config)
result = executor.run({"query": "transfer pricing"})
```

**LangGraph**:
```python
from langgraph.graph import StateGraph
from langchain_core.tools import tool
from typing import TypedDict

class State(TypedDict):
    query: str
    result: str

@tool
def search(query: str) -> str:
    """Search for information"""
    return f"Results for: {query}"

def search_node(state: State) -> State:
    result = search.invoke(state["query"])
    return {"result": result}

graph = StateGraph(State)
graph.add_node("search", search_node)
graph.set_entry_point("search")
graph.set_finish_point("search")
app = graph.compile()
result = app.invoke({"query": "transfer pricing"})
```

**CrewAI**:
```python
from crewai import Agent, Task, Crew
from crewai_tools import tool

@tool
def search(query: str) -> str:
    """Search for information"""
    return f"Results for: {query}"

researcher = Agent(
    role="Researcher",
    goal="Find information",
    tools=[search],
    llm=llm
)

task = Task(
    description="Search for transfer pricing info",
    agent=researcher
)

crew = Crew(agents=[researcher], tasks=[task])
result = crew.kickoff()
```

---

## Limitations and Considerations

### GraphBit Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **Limited Streaming** | No real-time token streaming | Implement custom callbacks |
| **Basic State Machine** | No complex branching | Combine with Python logic |
| **Smaller Community** | Fewer examples/support | Refer to this documentation |
| **No Checkpointing** | Can't resume failed runs | Implement custom persistence |
| **Limited Observability** | Basic logging only | Add custom instrumentation |

### When GraphBit Falls Short

1. **Complex Conversational Agents**: For multi-turn conversations with memory, consider LangGraph

2. **Dynamic Tool Discovery**: If tools need to be discovered/created at runtime, GraphBit's static tool registration may be limiting

3. **Enterprise Monitoring**: For production systems needing LangSmith-level tracing, additional infrastructure is needed

4. **Streaming Responses**: For real-time UX, GraphBit's batch execution may not suffice

### Workarounds

**Custom Logging**:
```python
import logging

class InstrumentedExecutor(Executor):
    def run(self, input_data, timeout=None):
        logger = logging.getLogger(__name__)
        logger.info(f"Starting workflow: {self.workflow.name}")
        
        start_time = time.time()
        result = super().run(input_data, timeout)
        
        logger.info(f"Completed in {time.time() - start_time:.2f}s")
        return result
```

**Checkpointing**:
```python
class CheckpointedWorkflow:
    def execute_with_checkpoint(self, context):
        checkpoint_file = f"checkpoints/{self.name}.json"
        
        if os.path.exists(checkpoint_file):
            with open(checkpoint_file) as f:
                return json.load(f)
        
        result = self.execute(context)
        
        with open(checkpoint_file, 'w') as f:
            json.dump(result, f)
        
        return result
```

---

## Best Practices

### 1. Tool Design

```python
# ✅ Good: Clear description, typed parameters, error handling
@tool("Load customer transaction data from the database filtered by date range")
def load_transactions(
    start_date: str,
    end_date: str,
    customer_id: Optional[str] = None
) -> dict:
    """Load transactions within date range."""
    try:
        # Implementation
        return {"transactions": [...], "count": 100}
    except Exception as e:
        return {"error": str(e), "transactions": []}

# ❌ Bad: Vague description, no error handling
@tool("Get data")
def get_data(x):
    return json.load(open(x))
```

### 2. Prompt Engineering

```python
# ✅ Good: Structured, clear instructions
instructions = """
You are a financial analyst for transfer pricing documentation.

## Your Task
Analyze intercompany transactions and generate compliant summaries.

## Steps
1. Load transaction data using `load_transactions` tool
2. Group transactions by type
3. For each group, calculate statistics using `calculate_stats`
4. Generate a summary paragraph

## Output Requirements
- Professional tone suitable for regulatory review
- Include: transaction count, total value, regions involved
- Do NOT invent data - use only what's provided

## Example Output
"The company engaged in 15 contract manufacturing transactions 
totaling EUR 2.5M with entities in EMEA and APAC regions..."
"""

# ❌ Bad: Vague instructions
instructions = "Analyze the transactions and write about them."
```

### 3. Workflow Organization

```python
# ✅ Good: Modular, testable workflows
class TransactionWorkflow:
    def __init__(self, config: WorkflowConfig):
        self.config = config
        self.workflow = None
        
    def build(self):
        """Build workflow - separate from execution."""
        self.workflow = Workflow(self.config.name)
        self._add_nodes()
        
    def _add_nodes(self):
        """Add nodes - can be overridden."""
        self.workflow.add_node(self._create_analyzer_node())
        
    def _create_analyzer_node(self):
        """Create node - can be customized."""
        return Node.agent(
            name="analyzer",
            instructions=self.config.instructions,
            tools=self.config.tools
        )
        
    def execute(self, context):
        """Execute with lazy build."""
        if not self.workflow:
            self.build()
        return self._run(context)
```

### 4. Error Handling

```python
class RobustWorkflow:
    def execute(self, context: dict) -> dict:
        try:
            result = self._execute_internal(context)
            return {"status": "success", "data": result}
            
        except TimeoutError:
            return {
                "status": "timeout",
                "error": "Workflow exceeded time limit",
                "partial_result": self._get_partial_result()
            }
            
        except ToolError as e:
            return {
                "status": "tool_error",
                "error": str(e),
                "failed_tool": e.tool_name
            }
            
        except Exception as e:
            logging.exception("Workflow failed")
            return {
                "status": "error",
                "error": str(e)
            }
```

---

## Troubleshooting

### Common Issues

**Issue: Tool not being called**
```python
# Check that tool description is first positional argument
@tool("Description here")  # ✅ Correct
def my_tool(): ...

@tool(desc="Description")  # ❌ Wrong - desc is not valid
def my_tool(): ...
```

**Issue: Timeout errors**
```python
# Increase timeout for complex workflows
executor = Executor(workflow=workflow, llm_config=config)
result = executor.run(
    input_data=context,
    timeout=300  # 5 minutes instead of default
)
```

**Issue: Missing tool in agent**
```python
# Ensure tool is in the list
workflow.add_node(
    Node.agent(
        name="agent",
        instructions="Use the search tool...",
        tools=[search_tool]  # Must include all referenced tools
    )
)
```

**Issue: Context not passed**
```python
# Input data is available to tools via context
@tool("Process data")
def process(data_path: str) -> dict:  # Parameter must match input_data key
    ...

result = executor.run(
    input_data={"data_path": "/path/to/data"}  # Key matches parameter
)
```

---

## Related Documentation

- [README - Project Overview](../README.md)
- [Agent Design Documentation](./AGENT_DESIGN.md)
