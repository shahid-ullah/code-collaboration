"""
Content saver utilities for saving generated content to JSON files.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Union


def ensure_output_dir(output_dir: str) -> None:
    """
    Ensure the output directory exists.
    
    Args:
        output_dir: Path to the output directory
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)


def save_json_file(data: Union[Dict, List], file_path: str) -> None:
    """
    Save data to a JSON file.
    
    Args:
        data: Data to save (dict or list)
        file_path: Path to the output JSON file
    """
    # Ensure parent directory exists
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved: {file_path}")


def save_entity_content(content: str, output_dir: str) -> str:
    """
    Save generated entity description content.
    
    Args:
        content: Generated content string
        output_dir: Path to the output directory
        
    Returns:
        Path to the saved file
    """
    ensure_output_dir(output_dir)
    file_path = Path(output_dir) / "description-local-entity-content.json"
    
    data = {
        "type": "local_entity_description",
        "content": content
    }
    
    save_json_file(data, str(file_path))
    return str(file_path)


def save_management_content(content: str, output_dir: str) -> str:
    """
    Save generated management reporting content.
    
    Args:
        content: Generated content string
        output_dir: Path to the output directory
        
    Returns:
        Path to the saved file
    """
    ensure_output_dir(output_dir)
    file_path = Path(output_dir) / "management-reporting-content.json"
    
    data = {
        "type": "management_reporting",
        "content": content
    }
    
    save_json_file(data, str(file_path))
    return str(file_path)


def save_transaction_summary(summaries: Dict[str, Any], output_dir: str) -> str:
    """
    Save generated transaction summaries.
    
    Args:
        summaries: Dictionary of transaction summaries by type
        output_dir: Path to the output directory
        
    Returns:
        Path to the saved file
    """
    ensure_output_dir(output_dir)
    file_path = Path(output_dir) / "ic-transaction-summary.json"
    
    data = {
        "type": "transaction_summary",
        "summaries": summaries
    }
    
    save_json_file(data, str(file_path))
    return str(file_path)


def save_transaction_type_content(
    transaction_type: str,
    description: str,
    content: List[Dict[str, str]],
    output_dir: str
) -> str:
    """
    Save generated transaction type documentation.
    
    Args:
        transaction_type: Transaction type code (e.g., "A1", "B1")
        description: Transaction description (e.g., "Contract Manufacturing")
        content: List of header/content pairs
        output_dir: Path to the output directory
        
    Returns:
        Path to the saved file
    """
    # Create transaction-types subdirectory
    types_dir = Path(output_dir) / "transaction-types"
    ensure_output_dir(str(types_dir))
    
    # Create filename from type and description
    filename = f"{transaction_type.lower()}-{description.lower().replace(' ', '-')}.json"
    file_path = types_dir / filename
    
    save_json_file(content, str(file_path))
    return str(file_path)


def save_transaction_regions(
    regions_data: Dict[str, List[str]],
    output_dir: str
) -> str:
    """
    Save transaction type to regions mapping.
    
    Args:
        regions_data: Dictionary mapping transaction type to list of regions
                      e.g., {"A1 - Contract Manufacturing": ["European"], ...}
        output_dir: Path to the output directory
        
    Returns:
        Path to the saved file
    """
    ensure_output_dir(output_dir)
    file_path = Path(output_dir) / "transaction-regions.json"
    
    data = {
        "type": "transaction_regions_mapping",
        "description": "Maps each transaction type to its involved regions based on provider/recipient countries",
        "mappings": regions_data
    }
    
    save_json_file(data, str(file_path))
    return str(file_path)

