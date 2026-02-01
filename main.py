"""
GraphBit Content Generation Pipeline for Transfer Pricing Documentation
=========================================================================

This is the main entry point using the new multi-agent orchestrated architecture.

Architecture:
- PipelineOrchestrator: Coordinates all sub-pipelines
- EntityWorkflow: Multi-agent workflow for entity descriptions
- ManagementWorkflow: Multi-agent workflow for management reporting
- TransactionWorkflow: Multi-agent workflow for transaction documentation
- SQLite Database: Persistent storage for input/output data

Author: Transfer Pricing Documentation Team
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional

from dotenv import load_dotenv
load_dotenv()

# Import configuration
from config.settings import settings
from config.llm_config import get_llm_config

# Import core components
from core.orchestrator import PipelineOrchestrator, OrchestratorConfig
from core.memory import SharedMemory, ContextManager

# Import workflows
from workflows.entity_workflow import EntityWorkflow
from workflows.management_workflow import ManagementWorkflow
from workflows.transaction_workflow import TransactionWorkflow

# Import tools
from tools.json_loader import (
    load_entity_data,
    load_management_data,
    load_transaction_data,
    group_transactions_by_type,
    get_unique_transaction_types,
    save_json_file
)

# Import database
from database import (
    init_db,
    get_db_session,
    create_pipeline_run,
    update_pipeline_run,
    save_entity_data as db_save_entity,
    save_management_data as db_save_management,
    save_transaction_data as db_save_transactions,
    save_generated_content,
    save_quantile_stats,
    load_all_data_to_db,
    export_pipeline_data,
    get_entity_content,
    get_management_content,
    get_transaction_summaries
)


def save_outputs(outputs: Dict[str, Any], output_dir: Path, db_session=None, pipeline_run_id: int = None):
    """Save all generated content to JSON files and database."""
    
    # Save entity content
    if "entity_content" in outputs.get("entity", {}):
        entity_data = {
            "content": outputs["entity"]["entity_content"],
            "company_name": outputs["entity"].get("company_name", "Unknown")
        }
        save_json_file(entity_data, str(output_dir / "description-local-entity-content.json"))
        
        # Save to database
        if db_session and pipeline_run_id:
            save_generated_content(
                db_session, pipeline_run_id,
                content_type="entity_description",
                content=outputs["entity"]["entity_content"]
            )
    
    # Save management content
    if "management_content" in outputs.get("management", {}):
        management_data = {
            "content": outputs["management"]["management_content"],
            "personnel_count": outputs["management"].get("personnel_count", 0)
        }
        save_json_file(management_data, str(output_dir / "management-reporting-content.json"))
        
        # Save to database
        if db_session and pipeline_run_id:
            save_generated_content(
                db_session, pipeline_run_id,
                content_type="management_report",
                content=outputs["management"]["management_content"]
            )
    
    # Save transaction summaries
    if "transaction_summaries" in outputs.get("transactions", {}):
        summaries = outputs["transactions"]["transaction_summaries"]
        save_json_file(summaries, str(output_dir / "ic-transaction-summary.json"))
        
        # Save each summary to database
        if db_session and pipeline_run_id:
            for trans_key, content in summaries.get("summaries", {}).items():
                # Extract transaction type from key like "A1 - Contract Manufacturing"
                trans_type = trans_key.split(" - ")[0] if " - " in trans_key else trans_key
                save_generated_content(
                    db_session, pipeline_run_id,
                    content_type="transaction_summary",
                    transaction_type=trans_type,
                    content=content
                )
    
    # Save regions mapping
    if "regions_mapping" in outputs.get("transactions", {}):
        save_json_file(
            outputs["transactions"]["regions_mapping"],
            str(output_dir / "transaction-regions.json")
        )


def main(xlsx_filename: str = "input.xlsx"):
    """Main pipeline execution using orchestrated multi-agent architecture."""
    
    start_time = time.time()
    
    print("=" * 70)
    print("🚀 GraphBit Multi-Agent Content Generation Pipeline")
    print("=" * 70)
    print(f"📁 Data Directory: {settings.DATA_DIR}")
    print(f"📁 Output Directory: {settings.OUTPUT_DIR}")
    print()
    
    # =========================================================================
    # Initialize Database
    # =========================================================================
    print("🗄️  Initializing Database...")
    init_db()
    db = get_db_session()
    
    # Create pipeline run record
    pipeline_run = create_pipeline_run(db, xlsx_filename)
    print(f"  ✓ Pipeline Run ID: {pipeline_run.id}")
    
    try:
        # Get LLM configuration
        llm_config = get_llm_config()
        
        # Ensure output directory exists
        settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Update status to processing
        update_pipeline_run(db, pipeline_run.id, status="processing")
        
        # =========================================================================
        # PHASE 1: Load Data and Store in Database
        # =========================================================================
        print("\n" + "─" * 70)
        print("📥 PHASE 1: Loading Data & Storing in Database")
        print("─" * 70)
        
        # Load entity data
        entity_data = load_entity_data(str(settings.DATA_DIR))
        print(f"  ✓ Entity: {entity_data.get('Company name', 'Unknown')}")
        
        # Load management data
        management_data = load_management_data(str(settings.DATA_DIR))
        print(f"  ✓ Management: {len(management_data)} personnel entries")
        
        # Load transaction data
        transaction_data = load_transaction_data(str(settings.DATA_DIR))
        grouped_transactions = group_transactions_by_type(transaction_data)
        unique_types = get_unique_transaction_types(transaction_data)
        
        print(f"  ✓ Transactions: {len(transaction_data)} records")
        print(f"  ✓ Transaction Types: {len(unique_types)}")
        for t in unique_types:
            print(f"      - {t['type']}: {t['description']}")
        
        # Store all input data in database
        print("\n  📦 Storing input data in database...")
        db_result = load_all_data_to_db(
            db, pipeline_run.id,
            entity_data=entity_data,
            management_data=management_data,
            transactions=transaction_data
        )
        print(f"  ✓ Stored: {db_result['entity']} entity, {db_result['management']} personnel, {db_result['transactions']} transactions")
        
        # =========================================================================
        # PHASE 2: Initialize Orchestrator and Workflows
        # =========================================================================
        print("\n" + "─" * 70)
        print("⚙️  PHASE 2: Initializing Multi-Agent Workflows")
        print("─" * 70)
        
        # Configure orchestrator
        orchestrator_config = OrchestratorConfig(
            max_concurrent_workflows=3,
            enable_parallel_execution=True,
            fail_fast=False,
            timeout_seconds=300,
            debug_mode=settings.DEBUG_MODE
        )
        
        orchestrator = PipelineOrchestrator(llm_config, orchestrator_config)
        
        # Create and register workflows
        entity_workflow = EntityWorkflow(timeout_seconds=settings.LLM_TIMEOUT_SECONDS)
        management_workflow = ManagementWorkflow(timeout_seconds=settings.LLM_TIMEOUT_SECONDS)
        transaction_workflow = TransactionWorkflow(timeout_seconds=settings.LLM_TIMEOUT_SECONDS)
        
        orchestrator.register_pipeline("entity", entity_workflow)
        orchestrator.register_pipeline("management", management_workflow)
        orchestrator.register_pipeline("transactions", transaction_workflow)
        
        print("  ✓ Entity Description Workflow (2 agents: Generator → Validator)")
        print("  ✓ Management Reporting Workflow (2 agents: Generator → Validator)")
        print("  ✓ Transaction Documentation Workflow (Dynamic agents per type)")
        
        # =========================================================================
        # PHASE 3: Execute Pipelines
        # =========================================================================
        print("\n" + "─" * 70)
        print("🎯 PHASE 3: Executing Multi-Agent Pipelines")
        print("─" * 70)
        
        # Set shared context data
        orchestrator.context.set_workflow_context(
            entity_data=entity_data,
            management_data=management_data,
            grouped_transactions=grouped_transactions
        )
        
        # Execute pipelines - Entity and Management can run in parallel,
        # then Transactions (which may depend on context)
        # 
        # Execution Groups:
        #   Group 1 (Parallel): [entity, management]
        #   Group 2 (Sequential): [transactions]
        
        pipeline_groups = [
            ["entity", "management"],  # Run in parallel
            ["transactions"]           # Run after
        ]
        
        print("\n📦 Execution Strategy:")
        print("  • Group 1 (Parallel): Entity + Management workflows")
        print("  • Group 2 (Sequential): Transaction workflows")
        
        result = orchestrator.execute_parallel(pipeline_groups)
        
        # =========================================================================
        # PHASE 4: Save Results to Files and Database
        # =========================================================================
        print("\n" + "─" * 70)
        print("💾 PHASE 4: Saving Results to Files & Database")
        print("─" * 70)
        
        if result.is_success:
            # Save to files and database
            save_outputs(result.outputs, settings.OUTPUT_DIR, db, pipeline_run.id)
            
            # Calculate execution time
            execution_time_ms = (time.time() - start_time) * 1000
            
            # Update pipeline run with success
            update_pipeline_run(
                db, pipeline_run.id,
                status="completed",
                execution_time_ms=execution_time_ms
            )
            
            print(f"\n  📊 Pipeline Statistics:")
            print(f"     • Status: {'✅ Success' if result.status.value == 'success' else '⚠️ Partial Success'}")
            print(f"     • Execution Time: {execution_time_ms:.2f}ms")
            print(f"     • Errors: {len(result.errors)}")
            print(f"     • Warnings: {len(result.warnings)}")
            print(f"     • Database Run ID: {pipeline_run.id}")
        else:
            # Update pipeline run with failure
            update_pipeline_run(
                db, pipeline_run.id,
                status="failed",
                error_message="; ".join(result.errors)
            )
            print(f"\n  ❌ Pipeline failed with errors:")
            for error in result.errors:
                print(f"     • {error}")
        
        # =========================================================================
        # SUMMARY
        # =========================================================================
        print("\n" + "=" * 70)
        print("✅ Pipeline Complete!")
        print("=" * 70)
        print(f"📁 Output Directory: {settings.OUTPUT_DIR}")
        print(f"🗄️  Database Run ID: {pipeline_run.id}")
        print("\n📄 Generated Files:")
        
        output_files = list(settings.OUTPUT_DIR.glob("*.json"))
        for f in output_files:
            print(f"   • {f.name}")
        
        print("\n" + "=" * 70)
        
        return result
        
    except Exception as e:
        # Handle any unexpected errors
        update_pipeline_run(
            db, pipeline_run.id,
            status="failed",
            error_message=str(e)
        )
        print(f"\n❌ Pipeline failed with exception: {e}")
        raise
    finally:
        # Close database session
        db.close()


if __name__ == "__main__":
    main()
