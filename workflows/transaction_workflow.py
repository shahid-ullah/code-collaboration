

from typing import Dict, Any, List, Optional
from graphbit import Workflow, Node, Executor, LlmConfig
from bitpulse import AutoTracer

from core.pipeline import BasePipeline, PipelineResult, PipelineStatus
from core.memory import ContextManager
from tools.region_detector import get_region_summary


class TransactionWorkflow(BasePipeline):
    """
    Multi-agent workflow for generating transaction documentation.
    
    Handles all transaction types with parallel processing where possible.
    """
    
    def __init__(self, timeout_seconds: int = 120):
        super().__init__("Transaction Documentation Workflow")
        self.timeout_seconds = timeout_seconds
    
    async def execute(
        self,
        context: Optional[ContextManager] = None,
        llm_config: Optional[LlmConfig] = None,
        grouped_transactions: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        tracer: Optional[AutoTracer] = None
    ) -> PipelineResult:
        """
        Execute the transaction documentation workflow.
        
        Args:
            context: Shared context manager
            llm_config: LLM configuration
            grouped_transactions: Transactions grouped by type
            tracer: BitPulse AutoTracer for tracing LLM calls
        """
        result = self._start_execution()
        
        # Get transaction data from context or parameter
        if grouped_transactions is None and context:
            grouped_transactions = context.get_data("grouped_transactions", {})
        
        if not grouped_transactions:
            result.add_error("No transaction data provided")
            return self._end_execution(success=False)
        
        try:
            summaries = {}
            regions_mapping = {}
            
            # Process each transaction type
            for txn_type, transactions in grouped_transactions.items():
                description = transactions[0].get('Transaction description', 'Unknown') if transactions else 'Unknown'
                type_key = f"{txn_type} - {description}"
                
                print(f"  > Processing {type_key}...")
                
                # Generate summary for this transaction type
                summary = await self._generate_transaction_summary(
                    txn_type, description, transactions, llm_config, tracer
                )
                
                if summary:
                    summaries[type_key] = summary
                
                # Get region information
                region_info = get_region_summary(transactions)
                regions_mapping[type_key] = list(region_info.get("regions", {}).keys())
            
            result.add_output("transaction_summaries", summaries)
            result.add_output("regions_mapping", regions_mapping)
            result.add_output("transaction_types_count", len(grouped_transactions))
            
            # Record in context
            if context:
                context.record_agent_output("transaction_summaries", str(summaries))
            
            print(f"  [OK] Transaction documentation generated ({len(grouped_transactions)} types)")
            
        except Exception as e:
            self._handle_error(e, "Transaction workflow execution")
        
        return self._end_execution()
    
    async def _generate_transaction_summary(
        self,
        txn_type: str,
        description: str,
        transactions: List[Dict[str, Any]],
        llm_config: LlmConfig,
        tracer: Optional[AutoTracer] = None
    ) -> str:
        """Generate summary for a single transaction type using multi-agent workflow."""
        
        # Build transaction details
        transaction_entries = []
        total_volume_eur = 0
        
        for txn in transactions:
            provider = txn.get('IC Provider', 'N/A')
            provider_country = txn.get('Provider country', 'N/A')
            recipient = txn.get('IC Recipient', 'N/A')
            recipient_country = txn.get('Receiver country', 'N/A')
            volume_eur = txn.get('Transaction volume\n[EUR]', 0)
            
            try:
                total_volume_eur += float(volume_eur)
            except (ValueError, TypeError):
                pass
            
            entry_str = f"- {provider} ({provider_country}) -> {recipient} ({recipient_country}): EUR {float(volume_eur):,.0f}"
            transaction_entries.append(entry_str)
        
        transactions_text = "\n".join(transaction_entries)
        
        # Build workflow for this transaction type
        workflow = Workflow(f"Transaction Summary - {txn_type}")
        
        # Summary Generator Agent
        summary_agent = Node.agent(
            name=f"Transaction Summary Generator - {txn_type}",
            prompt=f"""You are a professional transfer pricing documentation writer.

Generate a comprehensive summary for the following intercompany transaction type.

TRANSACTION DETAILS:
- Type: {txn_type} - {description}
- Number of Transactions: {len(transactions)}
- Total Volume (EUR): {total_volume_eur:,.0f}

TRANSACTIONS:
{transactions_text}

Generate a professional summary that includes:
1. Overview of the transaction type
2. Key statistics (number of transactions, total volume)
3. Provider and recipient entities involved
4. Geographic distribution of transactions
5. Key observations or patterns

STRICT INSTRUCTIONS:
- Do NOT use headings, numbering, bullet points, or lists
- Do NOT repeat the company name excessively
- Use formal, neutral business language
- Write as cohesive paragraphs

Write in formal, professional language suitable for transfer pricing documentation:""",
            agent_id=f"transaction_summary_agent_{txn_type.lower()}"
        )
        
        workflow.add_node(summary_agent)
        workflow.validate()
        
        # Execute workflow with tracing
        executor = Executor(llm_config, timeout_seconds=self.timeout_seconds)
        
        if tracer:
            # Use traced executor
            traced_executor = tracer.wrap_executor(executor, llm_config)
            result = await traced_executor.execute(workflow)
        else:
            # Fallback to sync execution
            result = executor.execute(workflow)
        
        if result.is_success():
            outputs = result.get_all_node_outputs()
            return outputs.get(f"Transaction Summary Generator - {txn_type}", "")
        
        return ""
    
    def execute_parallel(
        self,
        context: Optional[ContextManager] = None,
        llm_config: Optional[LlmConfig] = None,
        grouped_transactions: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        max_workers: int = 3
    ) -> PipelineResult:
        """
        Execute transaction workflows in parallel for better performance.
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        result = self._start_execution()
        
        if grouped_transactions is None and context:
            grouped_transactions = context.get_data("grouped_transactions", {})
        
        if not grouped_transactions:
            result.add_error("No transaction data provided")
            return self._end_execution(success=False)
        
        try:
            summaries = {}
            regions_mapping = {}
            
            # Process transaction types in parallel
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {}
                
                for txn_type, transactions in grouped_transactions.items():
                    description = transactions[0].get('Transaction description', 'Unknown') if transactions else 'Unknown'
                    type_key = f"{txn_type} - {description}"
                    
                    future = executor.submit(
                        self._generate_transaction_summary,
                        txn_type, description, transactions, llm_config
                    )
                    futures[future] = (type_key, transactions)
                
                for future in as_completed(futures):
                    type_key, transactions = futures[future]
                    try:
                        summary = future.result()
                        if summary:
                            summaries[type_key] = summary
                        
                        # Get region information
                        region_info = get_region_summary(transactions)
                        regions_mapping[type_key] = list(region_info.get("regions", {}).keys())
                        
                        print(f"  [OK] {type_key}")
                    except Exception as e:
                        result.add_warning(f"Failed to process {type_key}: {str(e)}")
            
            result.add_output("transaction_summaries", summaries)
            result.add_output("regions_mapping", regions_mapping)
            result.add_output("transaction_types_count", len(grouped_transactions))
            
        except Exception as e:
            self._handle_error(e, "Parallel transaction workflow execution")
        
        return self._end_execution()
