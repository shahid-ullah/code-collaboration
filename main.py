"""
GraphBit Content Generation Pipeline for Transfer Pricing Documentation
"""

import os
import json
import sys
from pathlib import Path
from typing import Dict, Any, List

from dotenv import load_dotenv
load_dotenv()

from graphbit import Workflow, Node, LlmConfig, Executor

from utils.data_loader import (
    load_local_entity_data,
    load_management_reporting_data,
    load_transaction_volumes_data,
    group_transactions_by_type,
    get_unique_transaction_types
)
from utils.content_saver import (
    save_entity_content,
    save_management_content,
    save_transaction_summary,
    save_transaction_regions
)
from agents.entity_agent import create_entity_description_agent
from agents.management_agent import create_management_reporting_agent
from agents.transaction_summary_agent import create_transaction_summary_agent
from utils.region_detector import get_region_summary


DATA_DIR = Path(__file__).parent / "data" / "xlsx"
OUTPUT_DIR = Path(__file__).parent / "output"


def get_llm_config() -> LlmConfig:
    """Get LLM configuration based on available API keys."""
    if os.getenv("AZURE_OPENAI_API_KEY") and os.getenv("AZURE_OPENAI_ENDPOINT"):
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21")
        print(f"🔧 Using Azure OpenAI (deployment: {deployment})")
        return LlmConfig.azure_openai(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            deployment_name=deployment,
            endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_version=api_version
        )
    
    if os.getenv("OPENAI_API_KEY"):
        print("🔧 Using OpenAI")
        return LlmConfig.openai(
            api_key=os.getenv("OPENAI_API_KEY"),
            model="gpt-4o-mini"
        )
    
    if os.getenv("ANTHROPIC_API_KEY"):
        print("🔧 Using Anthropic")
        return LlmConfig.anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY"),
            model="claude-sonnet-4-20250514"
        )
    
    if os.getenv("DEEPSEEK_API_KEY"):
        print("🔧 Using DeepSeek")
        return LlmConfig.deepseek(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            model="deepseek-chat"
        )
    
    print("\n ERROR: No LLM API key found!")
    print("Set one of: AZURE_OPENAI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, DEEPSEEK_API_KEY")
    sys.exit(1)


def generate_entity_description(entity_data: Dict[str, Any], llm_config: LlmConfig) -> str:
    """Generate entity description content."""
    print("\n Generating Entity Description...")
    
    workflow = Workflow("Entity Description Generation")
    agent = create_entity_description_agent(entity_data)
    workflow.add_node(agent)
    workflow.validate()
    
    executor = Executor(llm_config, timeout_seconds=120)
    result = executor.execute(workflow)
    
    if result.is_success():
        outputs = result.get_all_node_outputs()
        return outputs.get("Entity Description Generator", "")
    
    print(" Entity description generation failed")
    return ""


def generate_management_reporting(management_data: List[Dict[str, Any]], llm_config: LlmConfig) -> str:
    """Generate management reporting content."""
    print("\n Generating Management Reporting...")
    
    workflow = Workflow("Management Reporting Generation")
    agent = create_management_reporting_agent(management_data)
    workflow.add_node(agent)
    workflow.validate()
    
    executor = Executor(llm_config, timeout_seconds=120)
    result = executor.execute(workflow)
    
    if result.is_success():
        outputs = result.get_all_node_outputs()
        return outputs.get("Management Reporting Generator", "")
    
    print(" Management reporting generation failed")
    return ""


def generate_transaction_summaries(
    grouped_transactions: Dict[str, List[Dict[str, Any]]],
    llm_config: LlmConfig
) -> Dict[str, str]:
    """Generate transaction summaries for each transaction type."""
    print("\n Generating Transaction Summaries...")
    
    summaries = {}
    
    for txn_type, transactions in grouped_transactions.items():
        description = transactions[0].get('Transaction description', 'Unknown')
        print(f"  → {txn_type} - {description}...")
        
        workflow = Workflow(f"Transaction Summary - {txn_type}")
        agent = create_transaction_summary_agent(txn_type, transactions)
        workflow.add_node(agent)
        workflow.validate()
        
        executor = Executor(llm_config, timeout_seconds=120)
        result = executor.execute(workflow)
        
        if result.is_success():
            outputs = result.get_all_node_outputs()
            agent_name = f"Transaction Summary Generator - {txn_type}"
            summaries[f"{txn_type} - {description}"] = outputs.get(agent_name, "")
        else:
            print(f"   Failed for {txn_type}")
            summaries[f"{txn_type} - {description}"] = ""
    
    return summaries


def main():
    """Main pipeline execution."""
    print("=" * 60)
    print("🚀 GraphBit Content Generation Pipeline")
    print("=" * 60)
    
    llm_config = get_llm_config()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Load data
    print("\n Loading data...")
    
    entity_data = load_local_entity_data(str(DATA_DIR))
    print(f"   Entity: {entity_data.get('Company name', 'Unknown')}")
    
    management_data = load_management_reporting_data(str(DATA_DIR))
    print(f"   Management: {len(management_data)} entries")
    
    transaction_data = load_transaction_volumes_data(str(DATA_DIR))
    print(f"   Transactions: {len(transaction_data)} records")
    
    grouped_transactions = group_transactions_by_type(transaction_data)
    unique_types = get_unique_transaction_types(transaction_data)
    print(f"   Types: {len(unique_types)}")
    for t in unique_types:
        print(f"     - {t['type']}: {t['description']}")
    
    # Generate Entity Description
    entity_content = generate_entity_description(entity_data, llm_config)
    if entity_content:
        save_entity_content(entity_content, str(OUTPUT_DIR))
    
    # Generate Management Reporting
    management_content = generate_management_reporting(management_data, llm_config)
    if management_content:
        save_management_content(management_content, str(OUTPUT_DIR))
    
    # Generate Transaction Summaries
    summaries = generate_transaction_summaries(grouped_transactions, llm_config)
    if summaries:
        save_transaction_summary(summaries, str(OUTPUT_DIR))
    
    # Generate Regions Mapping
    print("\n Generating Regions Mapping...")
    regions_mapping = {}
    for txn_type, transactions in grouped_transactions.items():
        description = transactions[0].get('Transaction description', 'Unknown')
        region_info = get_region_summary(transactions)
        regions_list = list(region_info.get("regions", {}).keys())
        regions_mapping[f"{txn_type} - {description}"] = regions_list
    save_transaction_regions(regions_mapping, str(OUTPUT_DIR))
    
    print("\n" + "=" * 60)
    print(" Pipeline Complete!")
    print(f"   Output: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
