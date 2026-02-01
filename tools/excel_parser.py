"""
Excel Parser Tool - Parse and extract data from Excel files.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import pandas as pd
from graphbit import tool


@tool("Parse an Excel file and return all sheets as JSON data")
def parse_excel_file(file_path: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Parse an Excel file and convert all sheets to JSON format.
    
    Args:
        file_path: Path to the Excel file
        
    Returns:
        Dictionary mapping sheet names to list of row dictionaries
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {file_path}")
    
    # Determine engine based on file extension
    engine = 'openpyxl' if path.suffix == '.xlsx' else None
    
    # Load all sheets
    sheets_dict = pd.read_excel(file_path, sheet_name=None, engine=engine)
    
    result = {}
    for sheet_name, df in sheets_dict.items():
        # Replace NaN with None
        df_clean = df.where(pd.notna(df), None)
        result[sheet_name] = df_clean.to_dict(orient='records')
    
    return result


@tool("Extract data from a specific sheet in an Excel file")
def extract_sheet_data(
    file_path: str,
    sheet_name: str,
    columns: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """
    Extract data from a specific sheet, optionally filtering columns.
    
    Args:
        file_path: Path to the Excel file
        sheet_name: Name of the sheet to extract
        columns: Optional list of columns to include
        
    Returns:
        List of row dictionaries
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {file_path}")
    
    engine = 'openpyxl' if path.suffix == '.xlsx' else None
    
    df = pd.read_excel(file_path, sheet_name=sheet_name, engine=engine)
    
    if columns:
        # Filter to requested columns that exist
        existing_cols = [c for c in columns if c in df.columns]
        df = df[existing_cols]
    
    df_clean = df.where(pd.notna(df), None)
    return df_clean.to_dict(orient='records')


def save_sheets_as_json(excel_path: str, output_dir: str) -> Dict[str, str]:
    """
    Save each sheet of an Excel file as a separate JSON file.
    
    Args:
        excel_path: Path to the Excel file
        output_dir: Directory to save JSON files
        
    Returns:
        Dictionary mapping sheet names to output file paths
    """
    sheets_data = parse_excel_file(excel_path)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    base_name = Path(excel_path).stem
    saved_files = {}
    
    for sheet_name, data in sheets_data.items():
        # Sanitize sheet name for filename
        safe_name = "".join(c if c.isalnum() or c in ('-', '_') else '_' for c in sheet_name)
        json_path = output_path / f"{base_name}_{safe_name}.json"
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        saved_files[sheet_name] = str(json_path)
    
    return saved_files
