"""
Transaction Summary Agent - Generates IC transaction summaries grouped by transaction type.
Uses fields from ic-transaction-volume.json:
- Transaction type, Transaction description
- IC Provider, Provider country, IC Recipient, Receiver country
- Transaction volume\n[EUR]
"""

from typing import List, Dict, Any
from graphbit import Node


def create_transaction_summary_agent(
    transaction_type: str,
    transactions: List[Dict[str, Any]]
) -> Node:
    """
    Create an agent that generates a summary for a specific transaction type.
    """
    # Get transaction description
    description = transactions[0].get('Transaction description', 'Unknown') if transactions else 'Unknown'
    
    # Format transaction data
    transaction_entries = []
    total_volume_eur = 0
    
    for txn in transactions:
        provider = txn.get('IC Provider', 'N/A')
        provider_country = txn.get('Provider country', 'N/A')
        recipient = txn.get('IC Recipient', 'N/A')
        recipient_country = txn.get('Receiver country', 'N/A')
        # Handle both field name formats
        volume_eur = txn.get('Transaction volume\n[EUR]', 0)
        
        # Sum EUR volume
        try:
            total_volume_eur += float(volume_eur)
        except (ValueError, TypeError):
            pass
        
        entry_str = f"- {provider} ({provider_country}) → {recipient} ({recipient_country}): EUR {float(volume_eur):,.0f}"
        transaction_entries.append(entry_str)
    
    transactions_text = "\n".join(transaction_entries)

    prompt = f"""You are a professional transfer pricing documentation writer.

Generate a comprehensive summary for the following intercompany transaction type.

TRANSACTION DETAILS:
- Type: {transaction_type} - {description}
- Number of Transactions: {len(transactions)}
- Total Volume (EUR): {total_volume_eur:,.0f}

TRANSACTIONS:
{transactions_text}

Generate a professional summary that includes:
1. Overview of the transaction type
2. Key statistics (number of transactions, total volume)
3. Provider and recipient entities involved
4. Geographic distribution of transactions
5. Key observations or patterns

strictly Instruction:
- Do NOT use headings, numbering, bullet points, or lists.
- Do NOT repeat the company name excessively (use it naturally).
- Use formal, neutral business language.

Write in formal, professional language suitable for transfer pricing documentation:
"""

    agent = Node.agent(
        name=f"Transaction Summary Generator - {transaction_type}",
        prompt=prompt,
        agent_id=f"transaction_summary_agent_{transaction_type.lower()}"
    )
    
    return agent
