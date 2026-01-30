import pandas as pd
import os
import glob

class DataLoader:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.registry = {}

    def load_specific_file(self, file_path):
        """Load only a specific Excel file"""
        self.registry = {}
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # e.g., "Real Transaction Matrix"
        base_name = os.path.splitext(os.path.basename(file_path))[0].replace(" ", "_")
        xls = pd.ExcelFile(file_path)
        
        for sheet_name in xls.sheet_names:
            clean_sheet = sheet_name.replace(" ", "_")
            # Create the key: file_name_sheet_name
            key = f"{base_name}_{clean_sheet}"
            
            # Load without header to handle the messy TP layouts
            self.registry[key] = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
            print(f"   ✅ Loaded sheet: {sheet_name}")
        
        return self.registry

    def load_all(self):
        """Loads all .xlsx files and maps them as file_name_sheet_name."""
        self.registry = {}
        files = glob.glob(os.path.join(self.data_dir, "*.xlsx"))
        
        for file_path in files:
            # e.g., "Real Transaction Matrix"
            base_name = os.path.splitext(os.path.basename(file_path))[0].replace(" ", "_")
            xls = pd.ExcelFile(file_path)
            
            for sheet_name in xls.sheet_names:
                clean_sheet = sheet_name.replace(" ", "_")
                # Create the key: master_sheet_name_sub_sheet_name
                key = f"{base_name}_{clean_sheet}"
                
                # Load without header to handle the messy TP layouts
                self.registry[key] = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
                print(f"Successfully registered: {key}")
        
        return self.registry