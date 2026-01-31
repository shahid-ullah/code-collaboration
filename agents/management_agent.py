"""
Management Reporting Agent - Generates narrative hierarchy descriptions.
"""

from typing import List, Dict, Any
from graphbit import Node


def format_reports_to(reports_to: Any) -> str:
    """Format the reports_to field which can be a string or list."""
    if isinstance(reports_to, list):
        return ", ".join(reports_to)
    return str(reports_to) if reports_to else "N/A"


def create_management_reporting_agent(management_data: List[Dict[str, Any]]) -> Node:
    """
    Create an agent that generates natural language description of management hierarchy.
    
    Args:
        management_data: List of management reporting entries
        
    Returns:
        GraphBit Node agent
    """
    # Format management data
    management_entries = []
    
    for entry in management_data:
        name_position = entry.get('name_title_position', 'N/A')
        reports_to = format_reports_to(entry.get('reports_to', 'N/A'))
        country = entry.get('reporting_country', 'N/A')
        remarks = entry.get('remarks', '')
        
        entry_str = f"""Person: {name_position}
Reports To: {reports_to}
Reporting Country: {country}
Remarks: {remarks if remarks else 'None'}"""
        management_entries.append(entry_str)
    
    management_info = "\n---\n".join(management_entries)

    prompt = f"""You are a professional transfer pricing documentation writer.

Based on the management reporting structure below, generate a natural language narrative 
describing the management hierarchy and reporting relationships.

INSTRUCTIONS:
- Write in professional prose (not bullet points)
- Introduce each person with their name and position
- Explain who they report to and where supervisors are based
- Include any remarks about changes (resignations, replacements)
- Flow naturally as one or two cohesive paragraphs

MANAGEMENT STRUCTURE:
{management_info}

Generate the management hierarchy narrative:
"""

    agent = Node.agent(
        name="Management Reporting Generator",
        prompt=prompt,
        agent_id="management_reporting_agent"
    )
    
    return agent
