"""
Universal Transaction Content Agent - Dynamically generates content for ANY transaction type
using LLM's internal knowledge, with Contract-Manufacturing.json as example template.

Uses fields from ic-transaction-volume.json:
- Transaction type, Transaction description
- IC Provider, Provider country, IC Recipient, Receiver country
- Transaction volume\n[EUR]
"""

from typing import Dict, List, Any
from graphbit import Node

# Example template from Contract-Manufacturing.json
EXAMPLE_TEMPLATE = '''[
  {"header": "A1 - Contract Manufacturing", "content": "Transfer pricing documentation for contract manufacturing transactions within CLIENT_GROUP_NAME"},
  {"header": "Description of Controlled Transaction", "content": "In the transaction under review, a manufacturing entity within CLIENT_GROUP_NAME (Contract Manufacturer) fabricates finished goods according to specific product and quality standards mandated by another CLIENT_GROUP_NAME entity (Principal or Recipient). Within this framework, the Contract Manufacturer (Supplier) additionally performs activities associated with assembling, testing and repairing of finished goods on behalf of the Principal."},
  {"header": "Research and Development", "content": "CLIENT_ACHRONIMOUS oversees R&D functions within the CLIENT_GROUP_NAME. Additionally, a specific entity within the group, serving as a Contract R&D Service Provider, conducts contract R&D services for another CLIENT_GROUP_NAME entity, typically CLIENT_ACHRONIMOUS (Contract R&D Recipient/Principal), following detailed instructions provided."},
  {"header": "Determination of the Production Program", "content": "The production program is determined at the beginning of each fiscal year based on the sales plan for the whole CLIENT_GROUP_NAME by CLIENT_ACHRONIMOUS. During the year the production program is adapted, taking the actual sales figures into account."},
  {"header": "Operative Production Planning", "content": "The operative production planning and control is carried out independently by the CLIENT_GROUP_NAME manufacturing entity, while CLIENT_ACHRONIMOUS (Principal) is responsible for the Strategic Production Planning."},
  {"header": "Logistics", "content": "1. Stock-Keeping/Inventory Management, 2. Delivery Scheduling, Packing and Shipping, 3. Import/Export Customs Procedures. While each entity is responsible for its logistics activities, they may receive support through intra-group logistics services."},
  {"header": "Assets Used", "content": "The CLIENT_GROUP_NAME manufacturing entities are the owners of the production facilities and other fixed assets including: Local Technical Infrastructure/IT, Machinery and Equipment, Offices and Office Equipment."},
  {"header": "Capacity Utilization Risk", "content": "As part of the CLIENT_GROUP_NAME budgeting process, the ongoing remuneration between Principal and CLIENT_GROUP_NAME manufacturing entities is determined on the basis of an external target margin."},
  {"header": "Product Liability and Warranty Risk", "content": "The CLIENT_GROUP_NAME manufacturing entities are liable for internal costs incurred as the result of non-compliance with defined quality requirements, whereas the Principal (Recipient) is liable for any external defect costs including product liability."}
]'''


def create_transaction_content_agent(
    transaction_type: str,
    description: str,
    transactions: List[Dict[str, Any]]
) -> Node:
    """
    Create a universal agent that generates documentation for ANY transaction type dynamically.
    """
    # Build transaction details using correct field names
    transaction_details = []
    for txn in transactions:
        provider = txn.get("IC Provider", "Unknown")
        provider_country = txn.get("Provider country", "Unknown")
        recipient = txn.get("IC Recipient", "Unknown")
        recipient_country = txn.get("Receiver country", "Unknown")
        volume = txn.get("Transaction volume\n[EUR]", 0)
        
        transaction_details.append(
            f"- {provider} ({provider_country}) → {recipient} ({recipient_country}): EUR {float(volume):,.0f}"
        )
    
    transactions_text = "\n".join(transaction_details)

    prompt = f"""You are a professional transfer pricing documentation writer with deep expertise in 
intercompany transactions and OECD Transfer Pricing Guidelines.

Generate comprehensive documentation for the following transaction type using your internal knowledge.

TRANSACTION DETAILS:
- Type Code: {transaction_type}
- Description: {description}
- Number of Transactions: {len(transactions)}

SPECIFIC TRANSACTIONS:
{transactions_text}

EXAMPLE TEMPLATE (Contract Manufacturing):
{EXAMPLE_TEMPLATE}

INSTRUCTIONS:
1. Follow the EXACT same JSON structure as the example above
2. Adapt the headers and content based on the transaction type "{description}":
   - For Manufacturing: Keep headers like "Determination of the Production Program", "Operative Production Planning", "Capacity Utilization Risk"
   - For Distribution: Use headers like "Determination of the Distribution Program", "Operative Distribution Planning", "Market Risk"
   - For Services: Use headers like "Service Scope", "Service Delivery", "Performance Risk"
   - For IP/Royalty: Use headers like "IP Ownership", "Licensing Terms", "Development Activities"
   - For Financial: Use headers like "Loan Terms", "Interest Rate", "Credit Risk"
3. Write 2-4 professional sentences for each content section
4. Use placeholders: CLIENT_GROUP_NAME, CLIENT_ACHRONIMOUS, CLIENT_BRAND
5. Match the formal, regulatory documentation style of the example

OUTPUT: Return ONLY a valid JSON array following the exact structure of the example template.
Generate the complete JSON array for {transaction_type} - {description}:
"""

    agent = Node.agent(
        name=f"Transaction Content Generator - {transaction_type}",
        prompt=prompt,
        agent_id=f"transaction_content_agent_{transaction_type.lower()}"
    )
    
    return agent
