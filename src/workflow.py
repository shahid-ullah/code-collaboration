"""
Graphbit AI Agent Workflow Orchestrator
Coordinates all agents: Loader -> Extractor -> AI Summarizer -> Assembler
"""
from src.loader import DataLoader
from src.extractor import DataExtractor
from src.ai_summarizer import AISummarizer
from src.assembler import DocumentAssembler
from src.data_store import DataStore
import os

class GraphbitWorkflow:
    """Main workflow orchestrator for the AI agent system"""
    
    def __init__(self, data_dir="data", template_path="data/Template.docx"):
        self.data_dir = data_dir
        self.template_path = template_path
        self.data_store = DataStore()
        
    def process_single_file(self, xlsx_file_path: str) -> str:
        """
        Process a single Excel file through the complete workflow
        Returns the path to the generated DOCX file
        """
        file_name = os.path.splitext(os.path.basename(xlsx_file_path))[0]
        
        print(f"\n{'='*70}")
        print(f"🚀 Processing: {file_name}")
        print(f"{'='*70}\n")
        
        # STEP 1: Load Data (Agent 1a)
        print("📁 STEP 1: Loading Excel data...")
        loader = DataLoader(self.data_dir)
        registry = loader.load_all()
        
        # STEP 2: Extract Deterministic Values (Agent 1b)
        print("\n🔍 STEP 2: Extracting deterministic values...")
        extractor = DataExtractor(registry)
        
        # Extract from "Description local entity" sheet
        deterministic_values = extractor.extract_from_description_local_entity(file_name)
        
        # Extract business fields for AI summary
        business_fields = extractor.extract_business_fields_for_summary(file_name)
        
        # Extract management reporting data
        management_data = extractor.extract_management_reporting(file_name)
        
        # Store deterministic values
        self.data_store.store_deterministic_values(file_name, deterministic_values)
        
        print(f"\n   ✅ Extracted deterministic values: {list(deterministic_values.keys())}")
        
        # Validation
        missing = [k for k, v in deterministic_values.items() if v == "MISSING" or not v]
        if missing:
            print(f"   ⚠️ Warning: Missing data for: {missing}")
        
        # STEP 3: Generate AI Summaries (Agent 2)
        print("\n🤖 STEP 3: Generating AI summaries using Azure OpenAI...")
        summarizer = AISummarizer()
        
        client_acronym = deterministic_values.get('CLIENT_ACHRONIMOUS', 'the Company')
        year_of_incorporation = deterministic_values.get('YEAR_OF_INCORPORATION', '')
        
        try:
            # 1. Management Report Summary
            if management_data:
                print("   - Generating management structure summary...")
                management_summary = summarizer.generate_management_report_summary(management_data)
                self.data_store.store_ai_summary(file_name, 'LOCAL_MANAGEMENT_STRUCTURE', management_summary)
                print(f"   ✅ Management structure summary generated ({len(management_summary)} chars)")
            
            # 2. Business Description (with year of incorporation)
            if 'local_business_strategy' in business_fields:
                print(f"   - Generating business description for {client_acronym}...")
                business_desc = summarizer.generate_business_description(
                    client_acronym=client_acronym,
                    business_strategy=business_fields['local_business_strategy'],
                    year_of_incorporation=year_of_incorporation
                )
                self.data_store.store_ai_summary(file_name, 'BUSINESS_DESCRIPTION', business_desc)
                print(f"   ✅ Business description generated ({len(business_desc)} chars)")
            
            # 3. Business Strategy Summary
            if 'local_business_strategy' in business_fields:
                print("   - Generating local business strategy summary...")
                strategy_summary = summarizer.generate_business_strategy_summary(
                    business_fields['local_business_strategy']
                )
                self.data_store.store_ai_summary(file_name, 'LOCAL_BUSINESS_STRATEGY', strategy_summary)
                print(f"   ✅ Strategy summary generated ({len(strategy_summary)} chars)")
            
            
        except Exception as e:
            print(f"   ⚠️ AI Summary generation failed: {str(e)}")
            print("   Continuing with deterministic values only...")
        
        # STEP 4: Assemble Document (Agent 3)
        print("\n📝 STEP 4: Assembling document...")
        
        # Get all mappings (deterministic + AI summaries)
        all_mappings = self.data_store.get_all_mappings(file_name)
        
        print(f"   📋 Total mappings available: {len(all_mappings)}")
        print(f"   📋 Mapping keys: {list(all_mappings.keys())}")
        
        # Create document
        assembler = DocumentAssembler(self.template_path)
        assembler.populate(all_mappings)
        
        output_name = f"Local_File_{deterministic_values.get('CLIENT_NAME', 'Unknown')}"
        output_path = assembler.save(output_name)
        
        print(f"\n✅ COMPLETE: Document created: {output_path}")
        
        return output_path
    
    def process_all_files(self):
        """Process all Excel files in the data directory"""
        import glob
        
        xlsx_files = glob.glob(os.path.join(self.data_dir, "*.xlsx"))
        
        if not xlsx_files:
            print(f"⚠️ No Excel files found in {self.data_dir}/")
            return []
        
        results = []
        
        print(f"\n{'='*70}")
        print(f"🚀 Starting batch processing of {len(xlsx_files)} file(s)...")
        print(f"{'='*70}")
        
        for xlsx_file in xlsx_files:
            try:
                output_path = self.process_single_file(xlsx_file)
                results.append({"file": xlsx_file, "status": "success", "output": output_path})
            except Exception as e:
                import traceback
                print(f"\n❌ Error processing {xlsx_file}:")
                print(f"   {str(e)}")
                print(f"   Traceback: {traceback.format_exc()}")
                results.append({"file": xlsx_file, "status": "error", "error": str(e)})
        
        # Summary
        print(f"\n{'='*70}")
        print("📊 BATCH PROCESSING SUMMARY")
        print(f"{'='*70}")
        successful = len([r for r in results if r['status'] == 'success'])
        print(f"✅ Successful: {successful}/{len(results)}")
        print(f"❌ Failed: {len(results) - successful}/{len(results)}")
        
        if successful > 0:
            print(f"\n📂 Generated documents are in the 'output/' directory")
        
        return results