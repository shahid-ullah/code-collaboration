import json
import os
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

# Import the cleaner module
try:
    from src.json_cleaner import clean_json_files
except ImportError:
    from json_cleaner import clean_json_files


class ExcelToJsonConverter:
    """
    Converts Excel files to JSON format, processing all sheets individually.
    """

    def __init__(self, excel_file_path: str, output_dir: Optional[str] = None):
        """
        Initialize the converter with an Excel file path.

        Args:
            excel_file_path: Path to the Excel file to convert
            output_dir: Directory where JSON files will be saved (defaults to same directory as Excel file)
        """
        self.excel_file_path = Path(excel_file_path)
        
        if not self.excel_file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {excel_file_path}")
        
        if not self.excel_file_path.suffix.lower() in ['.xlsx', '.xls', '.xlsm']:
            raise ValueError(f"Invalid file format. Expected Excel file (.xlsx, .xls, .xlsm)")
        
        # Set output directory
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = self.excel_file_path.parent
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get base filename without extension
        self.base_filename = self.excel_file_path.stem

    def load_all_sheets(self) -> Dict[str, pd.DataFrame]:
        """
        Load all sheets from the Excel file.

        Returns:
            Dictionary mapping sheet names to DataFrames
        """
        try:
            # Load all sheets into a dictionary
            sheets_dict = pd.read_excel(
                self.excel_file_path,
                sheet_name=None,
                engine='openpyxl' if self.excel_file_path.suffix == '.xlsx' else None
            )
            
            print(f"Successfully loaded {len(sheets_dict)} sheet(s) from {self.excel_file_path.name}")
            for sheet_name in sheets_dict.keys():
                print(f"  - Sheet: '{sheet_name}' ({len(sheets_dict[sheet_name])} rows)")
            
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
        # Handle NaN values by converting them to None
        df_clean = df.where(pd.notna(df), None)
        
        # Convert to list of dictionaries (records format)
        json_data = df_clean.to_dict(orient='records')
        
        print(f"  Converted sheet '{sheet_name}': {len(json_data)} records")
        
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
        safe_sheet_name = "".join(c if c.isalnum() or c in ('-', '_') else '_' for c in sheet_name)
        
        # Create filename: base_file_name_sheet_name.json
        json_filename = f"{self.base_filename}_{safe_sheet_name}.json"
        json_filepath = self.output_dir / json_filename
        
        # Write JSON file with UTF-8 encoding
        with open(json_filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"  Saved: {json_filepath}")
        
        return str(json_filepath)

    def convert(self) -> List[str]:
        """
        Main conversion method

        Returns:
            List of paths to the created JSON files
        """
        print(f"Input file: {self.excel_file_path}")
        print(f"Output directory: {self.output_dir}")
        print(f"Base filename: {self.base_filename}\n")
        
        # Step 1: Load all sheets
        print("Step 1: Loading all sheets...")
        sheets_dict = self.load_all_sheets()
        print()
        
        # Step 2: Convert each sheet to JSON and save
        print("Step 2: Converting and saving sheets...")
        json_files = []
        
        for sheet_name, df in sheets_dict.items():
            # Convert sheet to JSON format
            json_data = self.convert_sheet_to_json(df, sheet_name)
            
            # Save JSON file
            json_filepath = self.save_json_file(json_data, sheet_name)
            json_files.append(json_filepath)
        
        print()
        print(f"Conversion completed successfully!")
        print(f"Created {len(json_files)} JSON file(s)")
        return json_files


def excel_to_json_pipeline(excel_file_path: str, output_dir: Optional[str] = None, clean_data: bool = True) -> Dict[str, List[str]]:
    """
    Pipeline function to convert an Excel file to JSON format.

    Args:
        excel_file_path: Path to the Excel file to convert
        output_dir: Optional directory where JSON files will be saved
                   (defaults to same directory as the Excel file)
        clean_data: Whether to clean and structure the data (default: True)

    Returns:
        Dictionary containing:
            - 'raw_files': List of paths to raw JSON files
            - 'cleaned_files': List of paths to cleaned JSON files (if clean_data=True)

    Example:
        >>> result = excel_to_json_pipeline('data/my_data.xlsx', 'output/')
        >>> print(f"Created {len(result['raw_files'])} raw and {len(result['cleaned_files'])} cleaned files")
    """
    # Step 1: Convert Excel to raw JSON
    converter = ExcelToJsonConverter(excel_file_path, output_dir)
    raw_json_files = converter.convert()
    
    result = {
        'raw_files': raw_json_files,
        'cleaned_files': []
    }
    
    # Step 2: Clean and structure the data if requested
    if clean_data:
        print("\n" + "="*60)
        print("Starting data cleaning and structuring")
        print("="*60)
        
        cleaned_files = clean_json_files(raw_json_files, output_dir)
        result['cleaned_files'] = cleaned_files
        
        print("="*60)
        print("Pipeline completed successfully!")
        print(f"Raw files: {len(raw_json_files)}")
        print(f"Cleaned files: {len(cleaned_files)}")
        print("="*60 + "\n")
    
    return result


if __name__ == "__main__":
    # Example usage
    excel_path = "data/Real Transaction Matrix.xlsx"
    output_directory = "output/"
    
    try:
        result = excel_to_json_pipeline(excel_path, output_directory, clean_data=True)
        
        print("\n" + "="*60)
        print("FINAL RESULTS")
        print("="*60)
        print("\nRaw JSON files:")
        for json_file in result['raw_files']:
            print(f"  - {json_file}")
        
        if result['cleaned_files']:
            print("\nCleaned JSON files:")
            for json_file in result['cleaned_files']:
                print(f"  - {json_file}")
        print("="*60 + "\n")
    
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
