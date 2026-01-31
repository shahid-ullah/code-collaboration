"""
Data loader utilities for loading JSON data files.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Union


def load_json_file(file_path: str) -> Union[Dict, List]:
    """Load a JSON file and return its contents."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_local_entity_data(data_dir: str) -> Dict[str, Any]:
    """Load the local entity description data."""
    file_path = Path(data_dir) / "description-local-entity.json"
    return load_json_file(str(file_path))


def load_management_reporting_data(data_dir: str) -> List[Dict[str, Any]]:
    """Load the management reporting data."""
    file_path = Path(data_dir) / "management-reporting.json"
    return load_json_file(str(file_path))


def load_transaction_volumes_data(data_dir: str) -> List[Dict[str, Any]]:
    """
    Load the IC transaction volumes data from ic-transaction-volume.json.
    Returns the transactions array from the nested structure.
    """
    file_path = Path(data_dir) / "ic-transaction-volume.json"
    data = load_json_file(str(file_path))
    
    # Handle nested structure with 'transactions' key
    if isinstance(data, dict) and 'transactions' in data:
        return data['transactions']
    
    return data if isinstance(data, list) else []


def load_template_data(template_path: str) -> List[Dict[str, str]]:
    """Load a template JSON file (e.g., Contract-Manufacturing.json)."""
    return load_json_file(template_path)


def group_transactions_by_type(
    transactions: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Group transactions by their transaction type.
    
    Field mapping for ic-transaction-volume.json:
    - "Transaction type": A1, B1, C1, D1, etc.
    - "Transaction description": Contract Manufacturing, etc.
    - "IC Provider": Entity acronym
    - "Provider country": Country name
    - "IC Recipient": Entity acronym
    - "Receiver country": Country name
    - "Transaction volume\\n[EUR]": Volume in EUR
    """
    grouped = {}
    for txn in transactions:
        txn_type = txn.get("Transaction type", "Unknown")
        if txn_type not in grouped:
            grouped[txn_type] = []
        grouped[txn_type].append(txn)
    return grouped


def get_unique_transaction_types(
    transactions: List[Dict[str, Any]]
) -> List[Dict[str, str]]:
    """Get unique transaction types with their descriptions."""
    seen = {}
    for txn in transactions:
        txn_type = txn.get("Transaction type", "Unknown")
        txn_desc = txn.get("Transaction description", "Unknown")
        if txn_type not in seen:
            seen[txn_type] = txn_desc
    
    return [{"type": k, "description": v} for k, v in seen.items()]
