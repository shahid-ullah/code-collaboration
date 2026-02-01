"""
JSON Loader Tool - Load and save JSON data files.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Union
from graphbit import tool


@tool("Load data from a JSON file")
def load_json_file(file_path: str) -> Union[Dict[str, Any], List[Any]]:
    """
    Load and parse a JSON file.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        Parsed JSON data (dict or list)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


@tool("Save data to a JSON file")
def save_json_file(data: Any, file_path: str, pretty: bool = True) -> str:
    """
    Save data to a JSON file.
    
    Args:
        data: Data to save (must be JSON serializable)
        file_path: Path for the output file
        pretty: Whether to format with indentation
        
    Returns:
        Path to the saved file
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w', encoding='utf-8') as f:
        if pretty:
            json.dump(data, f, ensure_ascii=False, indent=2)
        else:
            json.dump(data, f, ensure_ascii=False)
    
    print(f"✅ Saved: {file_path}")
    return str(path)


def load_entity_data(data_dir: str) -> Dict[str, Any]:
    """Load local entity description data."""
    file_path = Path(data_dir) / "description-local-entity.json"
    return load_json_file(str(file_path))


def load_management_data(data_dir: str) -> List[Dict[str, Any]]:
    """
    Load management reporting data with field mapping.
    """
    file_path = Path(data_dir) / "management-reporting.json"
    data = load_json_file(str(file_path))
    
    # Handle nested structure
    if isinstance(data, dict) and 'management_personnel' in data:
        personnel_list = data['management_personnel']
    elif isinstance(data, list):
        personnel_list = data
    else:
        return []
    
    # Map long field names to short ones
    mapped_list = []
    for entry in personnel_list:
        if isinstance(entry, dict):
            mapped_entry = {
                'name_title_position': entry.get(
                    'Name, title and position of key local management personnel', 'N/A'
                ),
                'reports_to': entry.get(
                    'Individual to whom the local management personnel reports', 'N/A'
                ),
                'reporting_country': entry.get(
                    'Country of the legal entity of the individuals to whom local management personnel reports', 'N/A'
                ),
                'remarks': entry.get('Remarks', '')
            }
            mapped_list.append(mapped_entry)
    
    return mapped_list


def load_transaction_data(data_dir: str) -> List[Dict[str, Any]]:
    """Load IC transaction volumes data."""
    file_path = Path(data_dir) / "ic-transaction-volume.json"
    data = load_json_file(str(file_path))
    
    # Handle nested structure
    if isinstance(data, dict) and 'transactions' in data:
        return data['transactions']
    
    return data if isinstance(data, list) else []


def group_transactions_by_type(transactions: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Group transactions by their transaction type."""
    grouped = {}
    for txn in transactions:
        txn_type = txn.get("Transaction type", "Unknown")
        if txn_type not in grouped:
            grouped[txn_type] = []
        grouped[txn_type].append(txn)
    return grouped


def get_unique_transaction_types(transactions: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Get unique transaction types with descriptions."""
    seen = {}
    for txn in transactions:
        txn_type = txn.get("Transaction type", "Unknown")
        if txn_type not in seen:
            seen[txn_type] = txn.get("Transaction description", "Unknown")
    
    return [{"type": k, "description": v} for k, v in seen.items()]
