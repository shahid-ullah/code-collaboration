"""
JSON Data Cleaner Module

This module cleans and structures raw JSON data from Excel conversions
into a standardized, clean format for further processing.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional


class JsonDataCleaner:
    """
    Cleans and structures raw JSON data extracted from Excel files.
    """

    def __init__(self, json_file_path: str):
        """
        Initialize the cleaner with a JSON file path.

        Args:
            json_file_path: Path to the JSON file to clean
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

        Args:
            contract_str: Contract string (may contain multiple contracts separated by newlines)

        Returns:
            List of contract dictionaries with parsed fields
        """
        if not contract_str or not isinstance(contract_str, str):
            return []
        
        contracts = []
        
        # Split by newline in case of multiple contracts
        contract_lines = [line.strip() for line in contract_str.split('\n') if line.strip()]
        
        for contract_line in contract_lines:
            if not contract_line.startswith('#'):
                continue
            
            # Keep the original contract line for Contract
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
            if len(parts) >= 1:
                # Name of Contract: from # up to before 2nd _ (i.e., # + parts[0] if exists)
                # If there is a second part, include up to that underscore
                name_of_contract = contract_with_hash
                if len(parts) > 1:
                    # Find the position of the second underscore
                    first_underscore = contract_with_hash.find('_')
                    if first_underscore != -1:
                        second_underscore = contract_with_hash.find('_', first_underscore + 1)
                        if second_underscore != -1:
                            name_of_contract = contract_with_hash[:second_underscore]
                contract_dict["Name of Contract"] = name_of_contract
            if len(parts) >= 4:
                # Entity 1: after 2nd _ to before 3rd _
                contract_dict["Entity 1"] = parts[2] if len(parts) > 2 else ""
                
                # Entity 2: after 3rd _ to before 4th _
                contract_dict["Entity 2"] = parts[3] if len(parts) > 3 else ""
            
            if len(parts) >= 5:
                # Year of Contract: after 4th _ to till last
                contract_dict["Year of Contract"] = parts[4] if len(parts) > 4 else ""
            
            contracts.append(contract_dict)
        
        # If only one contract, return the dict directly (not in a list) for cleaner output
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
        for row in self.raw_data[:10]:  # Check first 10 rows
            # Look for table name in any column
            for key, value in row.items():
                if value and isinstance(value, str):
                    if "Table 1:" in value or "Description of local entity" in value:
                        result["Table_1"] = "Description of local entity"
                    
                    if value.startswith('@'):
                        result["comment_on_this_table"] = value.strip()
                        result["company_first_name"] = self.extract_company_name(value)
        
        # Extract field-value pairs (skip header rows)
        for row in self.raw_data:
            # Look for rows with field name in column 1 (Unnamed: 1) and value in column 2 (Unnamed: 2)
            field_name = row.get("Unnamed: 1")
            field_value = row.get("Unnamed: 2")
            
            if not field_name or not isinstance(field_name, str):
                continue
            
            # Skip header and comment rows
            if field_name.startswith('@') or field_name.startswith('Table'):
                continue
            
            # Clean the field name
            cleaned_field = self.clean_field_name(field_name)
            
            if cleaned_field:
                # Convert value to string, handle nulls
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

        # Extract records in order, including remarks
        records = []
        if header_row_idx >= 0:
            # The expected fields in order
            expected_fields = [
                "Name, title and position of key local management personnel",
                "Individual to whom the local management personnel reports",
                "Country of the legal entity of the individuals to whom local management personnel reports",
                "Remarks"
            ]
            i = header_row_idx + 1
            while i < len(self.raw_data):
                row = self.raw_data[i]
                # Check if this row is a valid record (first field present)
                name_val = row.get("Unnamed: 1")
                if not name_val or not isinstance(name_val, str) or name_val.strip() == '' or name_val.strip().startswith('@'):
                    i += 1
                    continue

                record = {}
                # Map each expected field from the correct column
                for j, field in enumerate(expected_fields):
                    col_key = f"Unnamed: {j+1}"
                    val = row.get(col_key)
                    if val is None or (isinstance(val, float) and str(val) == 'nan'):
                        val = ""
                    else:
                        val = str(val).strip()
                    record[field] = val

                # Only add if at least the name/title is present
                if record[expected_fields[0]]:
                    records.append(record)
                i += 1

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
        
        # Find header row (row with "Transaction type", "Transaction description", etc.)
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
            # Return raw data if type cannot be determined
            print(f"Warning: Could not detect table type for {self.json_file_path.name}")
            return {"raw_data": self.raw_data}

    def save_cleaned_data(self, output_path: Optional[str] = None) -> str:
        """
        Clean the data and save to a new JSON file.

        Args:
            output_path: Optional output file path (defaults to same location with _cleaned suffix)

        Returns:
            Path to the saved cleaned JSON file
        """
        cleaned_data = self.detect_and_clean()
        
        # Determine output path
        if output_path:
            output_file = Path(output_path)
        else:
            # Add _cleaned suffix before .json extension
            output_file = self.json_file_path.parent / f"{self.json_file_path.stem}_cleaned.json"
        
        # Save cleaned data with UTF-8 encoding
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
        print(f"  Cleaned: {output_file.name}")
        
        return str(output_file)


def clean_json_files(json_file_paths: List[str], output_dir: Optional[str] = None) -> List[str]:
    """
    Clean multiple JSON files.

    Args:
        json_file_paths: List of paths to JSON files to clean
        output_dir: Optional directory for cleaned files

    Returns:
        List of paths to cleaned JSON files
    """
    cleaned_files = []
    
    print(f"\nCleaning {len(json_file_paths)} JSON file(s)...")
    
    for json_path in json_file_paths:
        cleaner = JsonDataCleaner(json_path)
        
        # Determine output path
        if output_dir:
            output_path = Path(output_dir) / f"{Path(json_path).stem}_cleaned.json"
        else:
            output_path = None
        
        cleaned_file = cleaner.save_cleaned_data(output_path)
        cleaned_files.append(cleaned_file)
    
    print(f"Cleaned {len(cleaned_files)} file(s) successfully!\n")
    
    return cleaned_files
    


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python json_cleaner.py <json_file_path> [output_path]")
        print("\nExample:")
        print("  python json_cleaner.py output/data_Sheet1.json")
        print("  python json_cleaner.py output/data_Sheet1.json output/data_Sheet1_cleaned.json")
        sys.exit(1)
    
    json_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        cleaner = JsonDataCleaner(json_path)
        cleaned_file = cleaner.save_cleaned_data(output_path)
        print(f"\nCleaned file saved: {cleaned_file}")
    
    except Exception as e:
        print(f"\nError: {str(e)}")
        sys.exit(1)
