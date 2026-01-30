import re
import pandas as pd

class DataExtractor:
    """Agent 1: Extracts deterministic values from Excel files"""
    
    def __init__(self, data_registry):
        self.data = data_registry

    def extract_from_description_local_entity(self, file_name: str):
        """
        Extract deterministic values from 'Description local entity' sheet
        Returns a dictionary with all required mappings
        """
        mappings = {}
        
        # Find the specific sheet in registry
        target_key = None
        for k in self.data.keys():
            if "Description_local_entity" in k or "Description_Local_Entity" in k.lower():
                target_key = k
                break
        
        if not target_key:
            print(f"⚠️ Warning: No 'Description local entity' sheet found")
            print(f"Available sheets: {list(self.data.keys())}")
            return mappings
        
        df = self.data[target_key]
        print(f"\n📊 Processing sheet: {target_key}")
        
        # Extract from header content (@Acronym and FYs)
        # Search first sheet (column index 1) for @ symbol
        for idx, val in enumerate(df.iloc[:, 1].dropna().astype(str)):
            if '@' in val:
                # Extract CLIENT_ACHRONIMOUS (first value after @)
                match = re.search(r'@(\w+)', val)
                if match:
                    acronym = match.group(1)
                    mappings['CLIENT_ACHRONIMOUS'] = acronym
                    mappings['CLIENT_NAME'] = acronym
                    print(f"   ✅ Found CLIENT_ACHRONIMOUS: {acronym}")
                
                # Extract Financial Years - looking for FY patterns
                # FINANCIAL_YEAR_ANALYSIS = 2nd numerical value after FY
                # CLIENT_FINANCIAL_YEAR = 2nd only numerical value that starts with FY
                fys = re.findall(r'FY\s*(\d{4})', val)
                if len(fys) >= 2:
                    mappings['FINANCIAL_YEAR_ANALYSIS'] = fys[1]  # 2nd numerical value
                    mappings['CLIENT_FINANCIAL_YEAR'] = fys[1]     # 2nd numerical value
                    print(f"   ✅ Found FINANCIAL_YEAR_ANALYSIS: {fys[1]}")
                    print(f"   ✅ Found CLIENT_FINANCIAL_YEAR: {fys[1]}")
                elif len(fys) >= 1:
                    mappings['FINANCIAL_YEAR_ANALYSIS'] = fys[0]
                    mappings['CLIENT_FINANCIAL_YEAR'] = fys[0]
                    print(f"   ⚠️ Only one FY found, using: {fys[0]}")
                break
        
        # Search for specific labeled fields in the sheet
        # Look for exact field names as specified
        lookup_fields = {
            "Company name": "CLIENT_GROUP_NAME",
            "Address of company": "CLIENT_ADDRESS",
            "Commercial register": "CLIENT_COMMERCIAL_REGISTER",
            "Year of incorporation": "YEAR_OF_INCORPORATION"
        }
        
        for row_idx, row in df.iterrows():
            for col_idx in range(len(row)):
                cell_value = str(row.iloc[col_idx]).strip()
                
                # Check if this cell matches any of our lookup fields
                for field_label, var_name in lookup_fields.items():
                    if field_label.lower() in cell_value.lower():
                        # Get value from next column (col_idx + 1)
                        if col_idx + 1 < len(row):
                            value = str(row.iloc[col_idx + 1]).strip()
                            if value and value != 'nan':
                                mappings[var_name] = value
                                print(f"   ✅ Found {var_name}: {value[:50]}...")
                            else:
                                mappings[var_name] = "MISSING"
                                print(f"   ⚠️ {var_name} field found but value is empty")
        
        return mappings
    
    def extract_business_fields_for_summary(self, file_name: str):
        """
        Extract fields needed for AI summary generation from 'Description local entity' sheet
        Exact field names as specified:
        - "Local business strategy"
        - "Significant changes in the activities and functions performed by the local entity..."
        """
        fields = {}
        
        # Find Description local entity sheet
        target_key = None
        for k in self.data.keys():
            if "Description_local_entity" in k or "Description_Local_Entity" in k.lower():
                target_key = k
                break
        
        if not target_key:
            print(f"⚠️ Warning: No 'Description local entity' sheet found for business fields")
            return fields
        
        df = self.data[target_key]
        print(f"\n📝 Extracting business fields from: {target_key}")
        
        # Search for exact field names
        field_searches = {
            "Local business strategy": "local_business_strategy",
            "Significant changes in the activities and functions performed by the local entity": "business_restructurings",
            "Year of incorporation": "year_of_incorporation"
        }
        
        for row_idx, row in df.iterrows():
            for col_idx in range(len(row)):
                cell_value = str(row.iloc[col_idx]).strip()
                
                for search_term, field_name in field_searches.items():
                    # Case-insensitive partial match
                    if search_term.lower() in cell_value.lower():
                        # Get value from next column
                        if col_idx + 1 < len(row):
                            value = str(row.iloc[col_idx + 1]).strip()
                            if value and value != 'nan':
                                fields[field_name] = value
                                print(f"   ✅ Found {field_name}: {value[:100]}...")
        
        return fields
    
    def extract_management_reporting(self, file_name: str):
        """
        Extract management reporting data from 'Management reporting' sheet
        Fields needed:
        - "Name, title and position of key local management personnel"
        - "Individual to whom the local management personnel reports"
        - "Country of the legal entity of the individuals to whom local management personnel reports"
        """
        management_data = []
        
        # Find Management reporting sheet
        target_key = None
        for k in self.data.keys():
            if "Management_reporting" in k or "Management_Reporting" in k.lower():
                target_key = k
                break
        
        if not target_key:
            print(f"⚠️ Warning: No 'Management reporting' sheet found")
            return management_data
        
        df = self.data[target_key]
        print(f"\n👔 Extracting management data from: {target_key}")
        
        # Find column indices for the required fields
        column_mappings = {
            "Name, title and position of key local management personnel": None,
            "Individual to whom the local management personnel reports": None,
            "Country of the legal entity of the individuals to whom local management personnel reports": None
        }
        
        # Search first few rows for column headers
        for row_idx in range(min(10, len(df))):
            for col_idx in range(len(df.columns)):
                cell_value = str(df.iloc[row_idx, col_idx]).strip()
                
                for target_col_name in column_mappings.keys():
                    if target_col_name.lower() in cell_value.lower():
                        column_mappings[target_col_name] = col_idx
                        print(f"   ✅ Found column '{target_col_name}' at index {col_idx}")
        
        # If we found the columns, extract data rows
        if all(v is not None for v in column_mappings.values()):
            name_col = column_mappings["Name, title and position of key local management personnel"]
            reports_to_col = column_mappings["Individual to whom the local management personnel reports"]
            country_col = column_mappings["Country of the legal entity of the individuals to whom local management personnel reports"]
            
            # Find the data start row (after header)
            data_start_row = max([row_idx for target_col, col_idx in column_mappings.items() 
                                  for row_idx in range(min(10, len(df))) 
                                  if col_idx is not None and target_col.lower() in str(df.iloc[row_idx, col_idx]).lower()]) + 1
            
            # Extract data rows
            for row_idx in range(data_start_row, len(df)):
                name = str(df.iloc[row_idx, name_col]).strip()
                reports_to = str(df.iloc[row_idx, reports_to_col]).strip()
                country = str(df.iloc[row_idx, country_col]).strip()
                
                # Only add if there's actual data
                if name and name != 'nan' and name != '':
                    management_data.append({
                        "name": name,
                        "reports_to": reports_to if reports_to != 'nan' else "N/A",
                        "country": country if country != 'nan' else "N/A"
                    })
            
            print(f"   ✅ Extracted {len(management_data)} management personnel records")
        else:
            missing_cols = [k for k, v in column_mappings.items() if v is None]
            print(f"   ⚠️ Could not find columns: {missing_cols}")
        
        return management_data

