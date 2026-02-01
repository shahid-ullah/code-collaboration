"""Test BitPulse tracing with GraphBit workflow."""

import asyncio
from bitpulse import AutoTracer
from graphbit import Workflow, Node, Executor
from config.llm_config import get_llm_config


async def test_traced_workflow():
    """Test workflow execution with BitPulse tracing."""
    # Initialize tracer
    tracer = await AutoTracer.create()
    print(f"Tracer initialized: {tracer is not None}")
    
    # Get LLM config
    llm_config = get_llm_config()
    
    # Create a simple workflow using Node.agent() factory
    workflow = Workflow("test_traced_workflow")
    test_node = Node.agent(
        name="test_agent",
        prompt="You are a helpful assistant. Respond with a brief greeting.",
        agent_id="test_agent_001"
    )
    workflow.add_node(test_node)
    workflow.validate()
    
    # Execute with tracing
    executor = Executor(llm_config, timeout_seconds=60)
    traced_executor = tracer.wrap_executor(executor, llm_config)
    
    print("Using traced executor...")
    result = await traced_executor.execute(workflow)
    
    # Check result
    print(f"Result type: {type(result)}")
    print(f"Is success: {result.is_success()}")
    
    # Get outputs
    if result.is_success():
        outputs = result.get_all_node_outputs()
        print(f"Node outputs: {outputs}")
    
    # Send traces to BitPulse API
    print("\nSending traces to BitPulse...")
    results = await tracer.send()
    print(f"Traces sent: {results['sent']}, Failed: {results['failed']}")


if __name__ == "__main__":
    asyncio.run(test_traced_workflow())
