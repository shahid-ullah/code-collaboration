"""
Inspector utility to understand Excel file structure
Run this to see what sheets and columns exist in your data files
"""
import pandas as pd
import os
import glob

def inspect_excel_files():
    """Inspect all Excel files in data directory"""
    files = glob.glob(os.path.join("data", "*.xlsx"))
    
    for file_path in files:
        print(f"\n{'='*70}")
        print(f"File: {os.path.basename(file_path)}")
        print(f"{'='*70}")
        
        xls = pd.ExcelFile(file_path)
        print(f"Sheet names: {xls.sheet_names}\n")
        
        for sheet_name in xls.sheet_names:
            print(f"\n--- Sheet: {sheet_name} ---")
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=20)
            print(df.to_string())
            print()

inspect_excel_files()