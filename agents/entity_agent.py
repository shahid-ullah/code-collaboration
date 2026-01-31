"""
Entity Description Agent - Generates content from local entity data.
"""

from graphbit import Node


def create_entity_description_agent(entity_data: dict) -> Node:
    """
    Create an agent that generates comprehensive prose describing the local entity.
    
    Args:
        entity_data: Dictionary containing local entity information
        
    Returns:
        GraphBit Node agent
    """
    # Format entity data for the prompt
    entity_info = f"""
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
- Employees Carrying Out a Distribution (sales) Related Function: {entity_data.get('number of employees carrying out a distribution (sales) related function', 'N/A')}
- Employees Carrying Out a Manufacturing Function: {entity_data.get('number of employees carrying out a manufacturing function', 'N/A')}
- Employees Carrying Out R&D: {entity_data.get('number of employees carrying out R&D', 'N/A')}
- Employees Carrying Out Administrative Tasks: {entity_data.get('number of employees carrying out administrative tasks', 'N/A')}

Business Relationships:
- Local Customers: {entity_data.get('Local customers (examples)', 'N/A')}
- Local Suppliers: {entity_data.get('Local suppliers (examples)', 'N/A')}
- Local Competitors: {entity_data.get('Local competitors (examples)', 'N/A')}

Significant Changes in the activities and functions performed by the local entity (such as shifts of production functions to other entities, closures, divestures, intangible transfers, restructurings, etc.):
{entity_data.get('Significant changes in the activities and functions performed by the local entity (such as shifts of production functions to other entities, closures, divestures, intangible transfers, restructurings, etc.)', 'N/A')}
"""
    prompt = f"""
You are a professional transfer pricing documentation writer.

Using the company information below, generate a **short, concise company overview** suitable for a one-paragraph description in transfer pricing documentation.
STRICT INSTRUCTIONS:
- Write **only one paragraph** .
- Do NOT use headings, numbering, bullet points, or lists.
- Do NOT repeat the company name excessively (use it naturally).
- Use formal, neutral business language.
- Focus ONLY on:
  • year of incorporation
  • core business activities
  • key products/services
  • overall scope of operations
- If information is missing, omit it smoothly.

{entity_info}

Generate the comprehensive entity description:
"""

    agent = Node.agent(
        name="Entity Description Generator",
        prompt=prompt,
        agent_id="entity_description_agent"
    )
    
    return agent
