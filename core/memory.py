"""
Shared Memory and Context Management for Multi-Agent Workflows.

Provides context sharing between agents and memory persistence across workflow executions.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class ContextEntry:
    """A single context entry with metadata."""
    key: str
    value: Any
    source_agent: str
    timestamp: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)


class SharedMemory:
    """
    Shared memory store for multi-agent communication.
    
    Allows agents to share data, results, and context across workflow execution.
    """
    
    def __init__(self):
        self._store: Dict[str, ContextEntry] = {}
        self._history: List[Dict[str, Any]] = []
    
    def set(self, key: str, value: Any, source_agent: str = "system", tags: List[str] = None):
        """Store a value in shared memory."""
        entry = ContextEntry(
            key=key,
            value=value,
            source_agent=source_agent,
            tags=tags or []
        )
        self._store[key] = entry
        self._history.append({
            "action": "set",
            "key": key,
            "source": source_agent,
            "timestamp": entry.timestamp.isoformat()
        })
    
    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a value from shared memory."""
        entry = self._store.get(key)
        return entry.value if entry else default
    
    def get_entry(self, key: str) -> Optional[ContextEntry]:
        """Get full context entry with metadata."""
        return self._store.get(key)
    
    def get_by_tag(self, tag: str) -> Dict[str, Any]:
        """Get all entries with a specific tag."""
        return {
            key: entry.value 
            for key, entry in self._store.items() 
            if tag in entry.tags
        }
    
    def get_by_agent(self, agent_name: str) -> Dict[str, Any]:
        """Get all entries created by a specific agent."""
        return {
            key: entry.value 
            for key, entry in self._store.items() 
            if entry.source_agent == agent_name
        }
    
    def keys(self) -> List[str]:
        """Get all keys in memory."""
        return list(self._store.keys())
    
    def clear(self):
        """Clear all memory."""
        self._store.clear()
        self._history.append({
            "action": "clear",
            "timestamp": datetime.now().isoformat()
        })
    
    def to_dict(self) -> Dict[str, Any]:
        """Export memory as dictionary."""
        return {key: entry.value for key, entry in self._store.items()}
    
    def get_history(self) -> List[Dict[str, Any]]:
        """Get memory operation history."""
        return self._history.copy()


class ContextManager:
    """
    Context manager for workflow execution.
    
    Manages the flow of context between agents and provides
    formatted context for prompts.
    """
    
    def __init__(self, memory: Optional[SharedMemory] = None):
        self.memory = memory or SharedMemory()
        self._workflow_context: Dict[str, Any] = {}
        self._agent_outputs: Dict[str, str] = {}
    
    def set_workflow_context(self, **kwargs):
        """Set initial workflow context."""
        self._workflow_context.update(kwargs)
        for key, value in kwargs.items():
            self.memory.set(key, value, source_agent="workflow_init")
    
    def record_agent_output(self, agent_name: str, output: str):
        """Record an agent's output for use by subsequent agents."""
        self._agent_outputs[agent_name] = output
        self.memory.set(
            f"output_{agent_name}",
            output,
            source_agent=agent_name,
            tags=["agent_output"]
        )
    
    def get_agent_output(self, agent_name: str) -> Optional[str]:
        """Get a specific agent's output."""
        return self._agent_outputs.get(agent_name)
    
    def get_all_agent_outputs(self) -> Dict[str, str]:
        """Get all recorded agent outputs."""
        return self._agent_outputs.copy()
    
    def build_context_prompt(self, include_agents: List[str] = None) -> str:
        """
        Build a context string from previous agent outputs.
        
        Args:
            include_agents: List of agent names to include. If None, include all.
            
        Returns:
            Formatted context string for prompts.
        """
        if include_agents:
            outputs = {k: v for k, v in self._agent_outputs.items() if k in include_agents}
        else:
            outputs = self._agent_outputs
        
        if not outputs:
            return ""
        
        context_parts = ["PREVIOUS CONTEXT:"]
        for agent_name, output in outputs.items():
            context_parts.append(f"\n[{agent_name}]:\n{output}")
        
        return "\n".join(context_parts)
    
    def get_data(self, key: str, default: Any = None) -> Any:
        """Get data from workflow context or memory."""
        if key in self._workflow_context:
            return self._workflow_context[key]
        return self.memory.get(key, default)
    
    def reset(self):
        """Reset context for new workflow execution."""
        self._workflow_context.clear()
        self._agent_outputs.clear()
        # Keep memory for cross-workflow persistence
