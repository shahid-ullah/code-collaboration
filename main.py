"""
Main entry point for the Graphbit AI Agent system
"""
from src.workflow import GraphbitWorkflow
import os

def main():
    print("╔════════════════════════════════════════════════════════════╗")
    print("║    TP AI Agent - Graphbit Workflow System                  ║")
    print("║    Azure OpenAI Integration                                ║")
    print("╚════════════════════════════════════════════════════════════╝\n")
    
    # Initialize workflow
    workflow = GraphbitWorkflow(
        data_dir="data",
        template_path="data/Template.docx"
    )
    
    # Process only the Real Transaction Matrix file
    target_file = "data/Real Transaction Matrix.xlsx"
    
    if not os.path.exists(target_file):
        print(f"❌ Error: File not found: {target_file}")
        print(f"Please ensure 'Real Transaction Matrix.xlsx' exists in the data/ directory")
        return
    
    print(f"🎯 Processing single file: {os.path.basename(target_file)}\n")
    
    try:
        output_path = workflow.process_single_file(target_file)
        print("\n" + "="*70)
        print("✅ SUCCESS!")
        print("="*70)
        print(f"\n📂 Generated document: {output_path}")
        print(f"📂 Data store: output/data_store.json")
        
    except Exception as e:
        import traceback
        print("\n" + "="*70)
        print("❌ PROCESSING FAILED")
        print("="*70)
        print(f"\nError: {str(e)}")
        print(f"\nFull traceback:")
        print(traceback.format_exc())

if __name__ == "__main__":
    main()