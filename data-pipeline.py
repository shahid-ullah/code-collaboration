"""
Consolidated Data Pipeline
==========================
This module handles the complete pipeline for converting Excel transaction data to structured JSON:
1. Excel to JSON conversion (all sheets)
2. Data cleaning and structuring
3. Transaction extraction and aggregation

Author: Data Pipeline Team
Date: 2026-02-01
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd


# ============================================================================
# EXCEL TO JSON CONVERTER
# ============================================================================

class ExcelToJsonConverter:
    """Converts Excel files to JSON format, processing all sheets individually."""

    def __init__(self, excel_file_path: str, output_dir: Optional[str] = None):
        """
        Initialize the converter with an Excel file path.

        Args:
            excel_file_path: Path to the Excel file to convert
            output_dir: Directory where JSON files will be saved 
                       (defaults to same directory as Excel file)
        
        Raises:
            FileNotFoundError: If Excel file doesn't exist
            ValueError: If file format is not supported
        """
        self.excel_file_path = Path(excel_file_path)
        
        if not self.excel_file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_file_path}")
        
        if self.excel_file_path.suffix.lower() not in ['.xlsx', '.xls', '.xlsm']:
            raise ValueError(
                f"Invalid file format. Expected Excel file (.xlsx, .xls, .xlsm), "
                f"got {self.excel_file_path.suffix}"
            )
        
        # Set output directory
        self.output_dir = Path(output_dir) if output_dir else self.excel_file_path.parent
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get base filename without extension
        self.base_filename = self.excel_file_path.stem

    def load_all_sheets(self) -> Dict[str, pd.DataFrame]:
        """
        Load all sheets from the Excel file.

        Returns:
            Dictionary mapping sheet names to DataFrames
        
        Raises:
            RuntimeError: If unable to load Excel file
        """
        try:
            engine = 'openpyxl' if self.excel_file_path.suffix == '.xlsx' else None
            sheets_dict = pd.read_excel(self.excel_file_path, sheet_name=None, engine=engine)
            
            print(f"- Loaded {len(sheets_dict)} sheet(s) from {self.excel_file_path.name}")
            for sheet_name, df in sheets_dict.items():
                print(f"  - '{sheet_name}': {len(df)} rows × {len(df.columns)} columns")
            
            return sheets_dict
        
        except Exception as e:
            raise RuntimeError(f"Error loading Excel file: {str(e)}")

    def convert_sheet_to_json(self, df: pd.DataFrame, sheet_name: str) -> List[Dict]:
        """
        Convert a DataFrame to JSON-serializable format.

        Args:
            df: DataFrame to convert
            sheet_name: Name of the sheet (for logging)

        Returns:
            List of dictionaries representing the data
        """
        # Replace NaN values with None for proper JSON serialization
        df_clean = df.where(pd.notna(df), None)
        
        # Convert to list of dictionaries (records format)
        json_data = df_clean.to_dict(orient='records')
        
        print(f"  - Converted '{sheet_name}': {len(json_data)} records")
        
        return json_data

    def save_json_file(self, data: List[Dict], sheet_name: str) -> str:
        """
        Save JSON data to a file with UTF-8 encoding.

        Args:
            data: JSON data to save
            sheet_name: Name of the sheet

        Returns:
            Path to the saved JSON file
        """
        # Sanitize sheet name for filename (replace invalid characters)
        safe_sheet_name = "".join(
            c if c.isalnum() or c in ('-', '_') else '_' 
            for c in sheet_name
        )
        
        # Create filename: base_filename_sheet_name.json
        json_filename = f"{self.base_filename}_{safe_sheet_name}.json"
        json_filepath = self.output_dir / json_filename
        
        # Write JSON file with UTF-8 encoding
        with open(json_filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"  - Saved: {json_filepath.name}")
        
        return str(json_filepath)

    def convert(self) -> List[str]:
        """
        Execute the main conversion process.

        Returns:
            List of paths to the created JSON files
        """
        print("\n" + "=" * 70)
        print("EXCEL TO JSON CONVERSION")
        print("=" * 70)
        print(f"Input file: {self.excel_file_path}")
        print(f"Output directory: {self.output_dir}")
        print(f"Base filename: {self.base_filename}\n")
        
        # Load all sheets
        print("Loading sheets...")
        sheets_dict = self.load_all_sheets()
        print()
        
        # Convert each sheet to JSON and save
        print("Converting and saving...")
        json_files = []
        
        for sheet_name, df in sheets_dict.items():
            json_data = self.convert_sheet_to_json(df, sheet_name)
            json_filepath = self.save_json_file(json_data, sheet_name)
            json_files.append(json_filepath)
        
        print(f"\n- Conversion completed: {len(json_files)} JSON file(s) created")
        return json_files


# ============================================================================
# JSON DATA CLEANER
# ============================================================================

class JsonDataCleaner:
    """Cleans and structures raw JSON data extracted from Excel files."""

    def __init__(self, json_file_path: str):
        """
        Initialize the cleaner with a JSON file path.

        Args:
            json_file_path: Path to the JSON file to clean
        
        Raises:
            FileNotFoundError: If JSON file doesn't exist
        """
        self.json_file_path = Path(json_file_path)
        
        if not self.json_file_path.exists():
            raise FileNotFoundError(f"JSON file not found: {json_file_path}")
        
        # Load the raw JSON data
        with open(self.json_file_path, 'r', encoding='utf-8') as f:
            self.raw_data = json.load(f)

    @staticmethod
    def extract_company_name(comment: str) -> str:
        """
        Extract company name from comment (text after @).

        Args:
            comment: Comment string containing @ mention

        Returns:
            Company name after @, or empty string if not found
        """
        if not comment or not isinstance(comment, str):
            return ""
        
        match = re.search(r'@(\w+)', comment)
        return match.group(1) if match else ""

    @staticmethod
    def clean_field_name(field_name: str) -> str:
        """
        Clean field name by removing bullets, extra whitespace, etc.

        Args:
            field_name: Raw field name

        Returns:
            Cleaned field name
        """
        if not field_name or not isinstance(field_name, str):
            return ""
        
        # Remove bullet points and leading/trailing whitespace
        cleaned = re.sub(r'^[•\-\*\s]+', '', field_name)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Remove "Thereof" prefix if present
        cleaned = re.sub(r'^Thereof\s+', '', cleaned, flags=re.IGNORECASE)
        
        return cleaned

    @staticmethod
    def parse_contract_string(contract_str: str) -> List[Dict[str, str]]:
        """
        Parse contract string(s) into structured format.
        
        Contract format: #NUMBER_..._TRANSACTION_ABBRV_ENTITY1_ENTITY2_YEAR
        Parsing from the end:
        - -1: Year of Contract
        - -2: Entity 2
        - -3: Entity 1
        - -4: Transaction abbreviation (may contain dots, extract last part after dot)

        Args:
            contract_str: Contract string (may contain multiple contracts separated by newlines)

        Returns:
            List of contract dictionaries with parsed fields, or single dict if only one contract
        """
        if not contract_str or not isinstance(contract_str, str):
            return []
        
        contracts = []
        
        # Split by newline in case of multiple contracts
        contract_lines = [line.strip() for line in contract_str.split('\n') if line.strip()]
        
        for contract_line in contract_lines:
            if not contract_line.startswith('#'):
                continue
            
            # Keep the original contract line for Contract field
            contract_with_hash = contract_line
            # Remove the # prefix for parsing
            contract_line_no_hash = contract_line[1:]
            # Split by underscore
            parts = contract_line_no_hash.split('_')
            
            contract_dict = {
                "Contract": contract_with_hash,
                "Name of Contract": "",
                "Entity 1": "",
                "Entity 2": "",
                "Year of Contract": ""
            }
            
            # Extract Name of Contract (# up to before 2nd underscore)
            if len(parts) >= 1:
                name_of_contract = contract_with_hash
                if len(parts) > 1:
                    first_underscore = contract_with_hash.find('_')
                    if first_underscore != -1:
                        second_underscore = contract_with_hash.find('_', first_underscore + 1)
                        if second_underscore != -1:
                            name_of_contract = contract_with_hash[:second_underscore]
                contract_dict["Name of Contract"] = name_of_contract
            
            # Parse from the end: -1 is year, -2 is entity 2, -3 is entity 1, -4 is transaction_abbrv
            if len(parts) >= 4:
                # Year is at position -1
                contract_dict["Year of Contract"] = parts[-1]
                # Entity 2 is at position -2
                contract_dict["Entity 2"] = parts[-2]
                # Entity 1 is at position -3
                contract_dict["Entity 1"] = parts[-3]
            
            contracts.append(contract_dict)
        
        # Return single dict if only one contract, otherwise return list
        return contracts[0] if len(contracts) == 1 else contracts

    def clean_table1_description_local_entity(self) -> Dict[str, Any]:
        """
        Clean and structure Table 1: Description of local entity.

        Returns:
            Structured dictionary with cleaned data
        """
        result = {
            "Table_1": "",
            "company_first_name": "",
            "comment_on_this_table": ""
        }
        
        # Find table name and comment
        for row in self.raw_data[:10]:
            for key, value in row.items():
                if value and isinstance(value, str):
                    if "Table 1:" in value or "Description of local entity" in value:
                        result["Table_1"] = "Description of local entity"
                    
                    if value.startswith('@'):
                        result["comment_on_this_table"] = value.strip()
                        result["company_first_name"] = self.extract_company_name(value)
        
        # Extract field-value pairs
        for row in self.raw_data:
            field_name = row.get("Unnamed: 1")
            field_value = row.get("Unnamed: 2")
            
            if not field_name or not isinstance(field_name, str):
                continue
            
            # Skip header and comment rows
            if field_name.startswith('@') or field_name.startswith('Table'):
                continue
            
            cleaned_field = self.clean_field_name(field_name)
            
            if cleaned_field:
                # Handle null/NaN values
                if field_value is None or (isinstance(field_value, float) and str(field_value) == 'nan'):
                    field_value = ""
                else:
                    field_value = str(field_value)
                
                result[cleaned_field] = field_value
        
        return result

    def clean_table2_management_reporting(self) -> Dict[str, Any]:
        """
        Clean and structure Table 2: Management reporting overview.

        Returns:
            Structured dictionary with cleaned data including array of personnel records
        """
        result = {
            "Table_2": "Management reporting overview",
            "comment_on_this_table": ""
        }
        
        # Find comment
        for row in self.raw_data[:10]:
            for key, value in row.items():
                if value and isinstance(value, str) and value.strip().startswith('@'):
                    result["comment_on_this_table"] = value.strip()
                    break
        
        # Find header row
        header_row_idx = -1
        for idx, row in enumerate(self.raw_data):
            values = [v for v in row.values() if v and isinstance(v, str)]
            if any("Name, title and position" in str(v) for v in values):
                header_row_idx = idx
                break
        
        # Extract records
        records = []
        if header_row_idx >= 0:
            expected_fields = [
                "Name, title and position of key local management personnel",
                "Individual to whom the local management personnel reports",
                "Country of the legal entity of the individuals to whom local management personnel reports",
                "Remarks"
            ]
            
            for i in range(header_row_idx + 1, len(self.raw_data)):
                row = self.raw_data[i]
                name_val = row.get("Unnamed: 1")
                
                # Skip invalid rows
                if not name_val or not isinstance(name_val, str) or \
                   name_val.strip() == '' or name_val.strip().startswith('@'):
                    continue
                
                record = {}
                for j, field in enumerate(expected_fields):
                    col_key = f"Unnamed: {j+1}"
                    val = row.get(col_key)
                    
                    if val is None or (isinstance(val, float) and str(val) == 'nan'):
                        val = ""
                    else:
                        val = str(val).strip()
                    
                    record[field] = val
                
                # Only add if name/title is present
                if record[expected_fields[0]]:
                    records.append(record)
        
        result["management_personnel"] = records
        return result

    def clean_appendix_a_transactions(self) -> Dict[str, Any]:
        """
        Clean and structure Appendix A: Intercompany transaction volumes.

        Returns:
            Structured dictionary with cleaned transaction data
        """
        result = {
            "Appendix_A": "Intercompany transaction volumes",
            "comment_on_this_table": "",
            "transactions": []
        }
        
        # Find comment
        for row in self.raw_data[:10]:
            for key, value in row.items():
                if value and isinstance(value, str) and value.startswith('@'):
                    result["comment_on_this_table"] = value.strip()
                    break
        
        # Find header row
        header_row_idx = -1
        header_mapping = {}
        
        for idx, row in enumerate(self.raw_data):
            if row.get("Unnamed: 0") == "Transaction type":
                header_row_idx = idx
                # Create mapping from Unnamed: N to actual column names
                for key, value in row.items():
                    if value and isinstance(value, str):
                        header_mapping[key] = value
                break
        
        # Extract transaction records
        if header_row_idx >= 0:
            for row in self.raw_data[header_row_idx + 1:]:
                # Skip empty rows
                if all(not v or str(v) == 'nan' for v in row.values()):
                    continue
                
                transaction = {}
                
                for unnamed_key, actual_header in header_mapping.items():
                    val = row.get(unnamed_key)
                    
                    # Handle None and NaN
                    if val is None or (isinstance(val, float) and str(val) == 'nan'):
                        val = ""
                    else:
                        val = str(val) if not isinstance(val, (int, float)) else val
                    
                    # Parse contract field specially
                    if actual_header == "Contract":
                        transaction["Contract"] = self.parse_contract_string(str(val) if val else "")
                    else:
                        transaction[actual_header] = val
                
                # Only add if transaction has meaningful content
                if transaction.get("Transaction type"):
                    result["transactions"].append(transaction)
        
        return result

    def detect_and_clean(self) -> Dict[str, Any]:
        """
        Automatically detect the table type and apply appropriate cleaning.

        Returns:
            Cleaned and structured data
        """
        # Check first few rows to detect table type
        table_type = None
        
        for row in self.raw_data[:10]:
            for value in row.values():
                if value and isinstance(value, str):
                    if "Table 1:" in value or "Description of local entity" in value:
                        table_type = "table1"
                        break
                    elif "Table 2:" in value or "Management reporting" in value:
                        table_type = "table2"
                        break
                    elif "Appendix A:" in value or "Intercompany transaction" in value:
                        table_type = "appendix_a"
                        break
            if table_type:
                break
        
        # Apply appropriate cleaning method
        if table_type == "table1":
            return self.clean_table1_description_local_entity()
        elif table_type == "table2":
            return self.clean_table2_management_reporting()
        elif table_type == "appendix_a":
            return self.clean_appendix_a_transactions()
        else:
            print(f"WARNING: Warning: Could not detect table type for {self.json_file_path.name}")
            return {"raw_data": self.raw_data}

    def save_cleaned_data(self, output_path: Optional[str] = None, output_dir: Optional[str] = None) -> Tuple[str, str]:
        """
        Clean the data and save to a new JSON file.

        Args:
            output_path: Optional output file path 
                        (defaults to same location with custom naming)
            output_dir: Optional output directory

        Returns:
            Tuple of (file_path, table_type)
        """
        cleaned_data = self.detect_and_clean()
        
        # Detect table type for naming
        table_type = None
        if "Table_1" in cleaned_data:
            table_type = "table1"
            custom_name = "description-local-entity.json"
        elif "Table_2" in cleaned_data:
            table_type = "table2"
            custom_name = "management-reporting.json"
        elif "Appendix_A" in cleaned_data:
            table_type = "appendix_a"
            custom_name = "ic-transaction-volume.json"
        else:
            table_type = "unknown"
            custom_name = f"{self.json_file_path.stem}_cleaned.json"
        
        # Determine output path
        if output_path:
            output_file = Path(output_path)
        elif output_dir:
            output_file = Path(output_dir) / custom_name
        else:
            output_file = self.json_file_path.parent / custom_name
        
        # Save cleaned data with UTF-8 encoding
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
        print(f"  - Cleaned: {output_file.name}")
        
        return str(output_file), table_type


def clean_json_files(json_file_paths: List[str], output_dir: Optional[str] = None) -> Dict[str, str]:
    """
    Clean multiple JSON files.

    Args:
        json_file_paths: List of paths to JSON files to clean
        output_dir: Optional directory for cleaned files

    Returns:
        Dictionary mapping table types to cleaned file paths
    """
    print("\n" + "=" * 70)
    print("JSON DATA CLEANING")
    print("=" * 70)
    print(f"Cleaning {len(json_file_paths)} JSON file(s)...\n")
    
    cleaned_files = {}
    
    for json_path in json_file_paths:
        cleaner = JsonDataCleaner(json_path)
        cleaned_file, table_type = cleaner.save_cleaned_data(output_dir=output_dir)
        cleaned_files[table_type] = cleaned_file
    
    print(f"\n- Cleaned {len(cleaned_files)} file(s) successfully")
    
    return cleaned_files


# ============================================================================
# TRANSACTION EXTRACTOR
# ============================================================================

class TransactionExtractor:
    """Extracts and aggregates transaction data from cleaned JSON files."""

    def __init__(self, cleaned_json_path: str):
        """
        Initialize the extractor with a cleaned JSON file path.

        Args:
            cleaned_json_path: Path to the cleaned JSON file
        
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        self.json_path = Path(cleaned_json_path)
        
        if not self.json_path.exists():
            raise FileNotFoundError(f"JSON file not found: {cleaned_json_path}")
        
        with open(self.json_path, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

    @staticmethod
    def extract_transaction_abbrv(contract: str) -> str:
        """
        Extract the transaction abbreviation from the Contract field.
        The transaction_abbrv is at position -4 when split by underscore.
        If the -4 part contains dots, extract the last segment after the last dot.

        Args:
            contract: Contract string (e.g., "#304_A1_CM_DWES_DWDE_2023" or "#44_6.100.A1.CM_DWCS_DWDE_2016")

        Returns:
            Transaction abbreviation (e.g., "CM")
        """
        if not contract:
            return ''
        
        # Remove # prefix if present
        if contract.startswith('#'):
            contract = contract[1:]
        
        # Split by underscore
        parts = contract.split('_')
        
        # Need at least 4 parts to have a -4 position
        if len(parts) < 4:
            return ''
        
        # Get the -4 position (transaction_abbrv)
        abbrv_part = parts[-4]
        
        # If it contains dots, extract the last segment
        if '.' in abbrv_part:
            dot_parts = abbrv_part.split('.')
            # Get the last part and extract only letters
            last_part = dot_parts[-1]
            match = re.match(r'([A-Za-z]+)', last_part)
            if match:
                return match.group(1)
            return last_part
        
        # Otherwise, extract only letters from the part
        match = re.match(r'([A-Za-z]+)', abbrv_part)
        if match:
            return match.group(1)
        
        return abbrv_part

    def extract_transactions(self) -> Tuple[List[Dict], List[Dict], List[Dict]]:
        """
        Extract and structure transaction data.

        Returns:
            Tuple containing:
                - unique_transactions: List of unique transaction types
                - controlled_transactions: List of aggregated transaction volumes
                - agreements: List of contract details
        """
        transactions_set = set()
        unique_transactions = []
        controlled_transactions_dict = {}
        agreements_dict = {}

        # Get transaction entries
        entries = self.data.get('transactions', [])
        
        for entry in entries:
            transaction_type = entry.get('Transaction type', '')
            transaction_desc = entry.get('Transaction description', '')
            ic_provider = entry.get('IC Provider', '')
            ic_recipient = entry.get('IC Recipient', '')
            eur = entry.get('Transaction volume\n[EUR]', '')

            # Normalize contract to list
            contracts = entry.get('Contract', [])
            if isinstance(contracts, dict):
                contracts = [contracts]
            elif not isinstance(contracts, list):
                contracts = []

            for contract in contracts:
                contract_str = contract.get('Contract', '')
                entity1 = contract.get('Entity 1', '')
                entity2 = contract.get('Entity 2', '')
                year_of_contract = contract.get('Year of Contract', '')
                transaction_abbrv = self.extract_transaction_abbrv(contract_str)

                # Unique transactions
                if transaction_type not in transactions_set:
                    transactions_set.add(transaction_type)
                    unique_transactions.append({
                        'Transaction Type': transaction_type,
                        'Transaction Description': transaction_desc,
                        'Transaction_abbrv': transaction_abbrv
                    })

                # Controlled transactions (aggregated by transaction type)
                key = (transaction_type, transaction_desc)
                if key not in controlled_transactions_dict:
                    controlled_transactions_dict[key] = []
                controlled_transactions_dict[key].append({
                    'IC Provider': ic_provider,
                    'IC Recipient': ic_recipient,
                    'EUR': eur
                })

                # Agreements (contract details by transaction type)
                if key not in agreements_dict:
                    agreements_dict[key] = []
                agreements_dict[key].append({
                    'Contract': contract_str,
                    'Transaction_abbrv': transaction_abbrv,
                    'Entity 1': entity1,
                    'Entity 2': entity2,
                    'Year of Contract': year_of_contract
                })

        # Convert dictionaries to list format
        controlled_transactions = [
            {
                'Transaction Type': k[0],
                'Transaction Description': k[1],
                'Transactions': v
            }
            for k, v in controlled_transactions_dict.items()
        ]

        agreements = [
            {
                'Transaction Type': k[0],
                'Transaction Description': k[1],
                'Details': v
            }
            for k, v in agreements_dict.items()
        ]

        return unique_transactions, controlled_transactions, agreements

    def save_extracted_data(self, output_dir: str) -> Dict[str, str]:
        """
        Extract transaction data and save to separate JSON files.

        Args:
            output_dir: Directory to save output files

        Returns:
            Dictionary with paths to the output files
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Extract data
        unique_transactions, controlled_transactions, agreements = self.extract_transactions()

        # Define output files with custom names
        output_files = {
            'unique_transactions': output_path / 'unique-transactions.json',
            'supplier_recip_eur': output_path / 'supplier-recip-eur.json',
            'details_table': output_path / 'details-table.json'
        }

        # Save files
        with open(output_files['unique_transactions'], 'w', encoding='utf-8') as f:
            json.dump(unique_transactions, f, indent=2, ensure_ascii=False)

        with open(output_files['supplier_recip_eur'], 'w', encoding='utf-8') as f:
            json.dump(controlled_transactions, f, indent=2, ensure_ascii=False)

        with open(output_files['details_table'], 'w', encoding='utf-8') as f:
            json.dump(agreements, f, indent=2, ensure_ascii=False)

        # Print summary
        print(f"  - unique-transactions.json: {len(unique_transactions)} types")
        print(f"  - supplier-recip-eur.json: {len(controlled_transactions)} groups")
        print(f"  - details-table.json: {len(agreements)} groups")

        return {k: str(v) for k, v in output_files.items()}


# ============================================================================
# PIPELINE ORCHESTRATION
# ============================================================================

def run_complete_pipeline(
    excel_file_path: str,
    output_dir: str = 'output',
    clean_data: bool = True,
    extract_transactions: bool = True,
    keep_raw_files: bool = False
) -> Dict[str, Any]:
    """
    Execute the complete data pipeline from Excel to structured JSON.

    Args:
        excel_file_path: Path to the Excel file to process
        output_dir: Directory for all output files
        clean_data: Whether to clean and structure the data (default: True)
        extract_transactions: Whether to extract transaction data (default: True)
        keep_raw_files: Whether to keep raw JSON files (default: False)

    Returns:
        Dictionary containing paths to all generated files:
            - 'cleaned_files': Dict mapping table types to cleaned file paths
            - 'extracted_files': Dict with paths to extracted transaction files

    Example:
        >>> result = run_complete_pipeline('data/transactions.xlsx', 'output/')
        >>> print(result['extracted_files']['details_table'])
    """
    print("\n" + "=" * 70)
    print("DATA PIPELINE EXECUTION")
    print("=" * 70)
    print(f"Excel file: {excel_file_path}")
    print(f"Output directory: {output_dir}")
    print(f"Clean data: {clean_data}")
    print(f"Extract transactions: {extract_transactions}")
    print(f"Keep raw files: {keep_raw_files}")
    print("=" * 70)

    result = {
        'raw_files': [],
        'cleaned_files': {},
        'extracted_files': {}
    }

    # Step 1: Convert Excel to raw JSON
    converter = ExcelToJsonConverter(excel_file_path, output_dir)
    result['raw_files'] = converter.convert()

    # Step 2: Clean and structure the data
    if clean_data:
        result['cleaned_files'] = clean_json_files(result['raw_files'], output_dir)

        # Step 3: Extract transaction data
        if extract_transactions:
            print("\n" + "=" * 70)
            print("TRANSACTION EXTRACTION")
            print("=" * 70)
            print("Extracting transaction data...\n")
            
            # Find the IC transaction volumes file
            ic_transaction_file = result['cleaned_files'].get('appendix_a')
            
            if ic_transaction_file:
                print(f"Processing: {Path(ic_transaction_file).name}\n")
                extractor = TransactionExtractor(ic_transaction_file)
                result['extracted_files'] = extractor.save_extracted_data(output_dir)
                print(f"\n- Transaction extraction completed")
            else:
                print("WARNING: Warning: No IC transaction volumes file found")

    # Step 4: Clean up raw files if requested
    if not keep_raw_files and result['raw_files']:
        print("\n" + "=" * 70)
        print("CLEANUP")
        print("=" * 70)
        print("Removing raw JSON files...\n")
        
        for raw_file in result['raw_files']:
            try:
                Path(raw_file).unlink()
                print(f"  - Deleted: {Path(raw_file).name}")
            except Exception as e:
                print(f"  WARNING: Could not delete {Path(raw_file).name}: {e}")
        
        result['raw_files'] = []

    # Final summary
    print("\n" + "=" * 70)
    print("PIPELINE SUMMARY")
    print("=" * 70)
    print(f"- Cleaned JSON files: {len(result['cleaned_files'])}")
    print(f"- Extracted files: {len(result['extracted_files'])}")
    if keep_raw_files:
        print(f"- Raw JSON files (kept): {len(result['raw_files'])}")
    print("=" * 70 + "\n")

    return result


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    # Configuration
    EXCEL_FILE = "Real Transaction Matrix.xlsx"
    OUTPUT_DIR = "data/xlsx/"

    try:
        # Run the complete pipeline
        pipeline_result = run_complete_pipeline(
            excel_file_path=EXCEL_FILE,
            output_dir=OUTPUT_DIR,
            clean_data=True,
            extract_transactions=True,
            keep_raw_files=False  # Delete raw files after processing
        )

        # Display results
        print("GENERATED FILES:")
        print("-" * 70)
        
        if pipeline_result['cleaned_files']:
            print("\n✨ Cleaned JSON files:")
            for table_type, file in pipeline_result['cleaned_files'].items():
                print(f"  • {Path(file).name}")
        
        if pipeline_result['extracted_files']:
            print("\n Extracted transaction files:")
            for name, path in pipeline_result['extracted_files'].items():
                print(f"  • {Path(path).name}")
        
        print("\n" + "=" * 70)
        print("- PIPELINE COMPLETED SUCCESSFULLY")
        print("=" * 70 + "\n")

    except Exception as e:
        print(f"\n[ERROR] ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)