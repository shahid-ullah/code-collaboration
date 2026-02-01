"""
Quantile Calculator Tool - Calculate statistical quartiles for transaction data.
"""

import numpy as np
from typing import Dict, List, Any, Optional
from graphbit import tool

from .region_detector import detect_region


@tool("Calculate quantile statistics (min, Q1, median, Q3, max) for a list of values")
def calculate_quantiles(values: List[float]) -> Dict[str, float]:
    """
    Calculate quantile statistics for a list of numeric values.
    
    Args:
        values: List of numeric values
        
    Returns:
        Dictionary with min, lower_quartile, median, upper_quartile, max
    """
    if not values:
        return {
            "minimum": 0.0,
            "lower_quartile": 0.0,
            "median": 0.0,
            "upper_quartile": 0.0,
            "maximum": 0.0,
            "count": 0
        }
    
    arr = np.array([v for v in values if v is not None and not np.isnan(v)])
    
    if len(arr) == 0:
        return {
            "minimum": 0.0,
            "lower_quartile": 0.0,
            "median": 0.0,
            "upper_quartile": 0.0,
            "maximum": 0.0,
            "count": 0
        }
    
    return {
        "minimum": float(np.min(arr)),
        "lower_quartile": float(np.percentile(arr, 25)),
        "median": float(np.median(arr)),
        "upper_quartile": float(np.percentile(arr, 75)),
        "maximum": float(np.max(arr)),
        "count": len(arr)
    }


@tool("Calculate quantile statistics for transactions grouped by type and region")
def calculate_transaction_quantiles(
    transactions: List[Dict[str, Any]],
    value_field: str = "Transaction volume\n[EUR]",
    group_by_region: bool = True
) -> Dict[str, Any]:
    """
    Calculate quantile statistics for transaction data.
    
    Args:
        transactions: List of transaction dictionaries
        value_field: Field name containing the numeric value
        group_by_region: Whether to group by provider country region
        
    Returns:
        Dictionary with quantiles per transaction type (and region if grouped)
    """
    # Group transactions by type
    by_type = {}
    for txn in transactions:
        txn_type = txn.get("Transaction type", "Unknown")
        if txn_type not in by_type:
            by_type[txn_type] = []
        by_type[txn_type].append(txn)
    
    result = {}
    
    for txn_type, txns in by_type.items():
        description = txns[0].get("Transaction description", "Unknown") if txns else "Unknown"
        type_key = f"{txn_type} - {description}"
        
        if group_by_region:
            # Group by region
            by_region = {}
            for txn in txns:
                country = txn.get("Provider country", "Unknown")
                region = detect_region(country)
                if region not in by_region:
                    by_region[region] = []
                
                value = txn.get(value_field, 0)
                try:
                    by_region[region].append(float(value))
                except (ValueError, TypeError):
                    pass
            
            result[type_key] = {
                "regions": {
                    region: calculate_quantiles(values)
                    for region, values in by_region.items()
                }
            }
        else:
            # Calculate for all transactions of this type
            values = []
            for txn in txns:
                value = txn.get(value_field, 0)
                try:
                    values.append(float(value))
                except (ValueError, TypeError):
                    pass
            
            result[type_key] = calculate_quantiles(values)
    
    return result


def calculate_and_save_quantiles(
    transactions: List[Dict[str, Any]],
    output_path: str,
    eur_to_usd: float = 1.08
) -> Dict[str, Any]:
    """
    Calculate quantiles and save to file with both EUR and USD values.
    
    Args:
        transactions: List of transaction dictionaries
        output_path: Path to save the results
        eur_to_usd: EUR to USD conversion rate
        
    Returns:
        Calculated quantiles data
    """
    import json
    from pathlib import Path
    
    # Calculate EUR quantiles
    eur_quantiles = calculate_transaction_quantiles(transactions)
    
    # Add USD conversions
    result = {}
    for type_key, type_data in eur_quantiles.items():
        result[type_key] = {"regions": {}}
        
        for region, stats in type_data.get("regions", {}).items():
            eur_stats = stats.copy()
            usd_stats = {}
            
            for key, value in stats.items():
                if key != "count" and isinstance(value, (int, float)):
                    usd_stats[key] = round(value * eur_to_usd, 2)
            
            result[type_key]["regions"][region] = {
                "EUR": eur_stats,
                "USD": usd_stats
            }
    
    # Save to file
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Saved quantiles: {output_path}")
    return result
