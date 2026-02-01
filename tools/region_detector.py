"""
Region Detector Tool - Detect geographic regions from country names.
"""

from typing import Dict, List, Any, Optional
from graphbit import tool


# Region mapping - specific countries and regional groups
REGION_MAPPING = {
    "pan-European": [
        "Germany", "Spain", "Hungary", "Portugal", "Netherlands", "Belgium",
        "Poland", "Austria", "Switzerland", "Sweden", "Norway", "Denmark",
        "Finland", "Ireland", "Greece", "Czech Republic", "Czechia",
        "Romania", "Bulgaria", "Slovakia", "Slovenia", "Croatia", "Serbia",
        "Estonia", "Latvia", "Lithuania", "Luxembourg", "Malta", "Cyprus",
        "United Kingdom", "UK"
    ],
    "Pan-Asian-Pacific": [
        "China", "Japan", "South Korea", "Korea", "Singapore", "Indonesia",
        "Thailand", "Vietnam", "Malaysia", "Philippines", "Taiwan",
        "Hong Kong", "Australia", "New Zealand", "Pakistan", "Bangladesh",
        "Sri Lanka", "Myanmar", "Cambodia", "Laos"
    ],
    "Pan-American": [
        "United States", "USA", "US", "Canada", "Mexico", "Argentina",
        "Chile", "Colombia", "Peru", "Venezuela", "Ecuador", "Bolivia",
        "Paraguay", "Uruguay", "Costa Rica", "Panama", "Puerto Rico",
        "Dominican Republic", "Cuba"
    ],
    "Brazil": ["Brazil"],
    "France": ["France"],
    "Italy": ["Italy"],
    "India": ["India"]
}

# Region code mapping for placeholders
REGION_CODES = {
    "pan-European": "eu",
    "Pan-Asian-Pacific": "ap",
    "Pan-American": "am",
    "Brazil": "bra",
    "France": "fra",
    "Italy": "ita",
    "India": "ind"
}

# Create reverse lookup
_COUNTRY_TO_REGION: Dict[str, str] = {}
for _region, _countries in REGION_MAPPING.items():
    for _country in _countries:
        _COUNTRY_TO_REGION[_country.lower().strip()] = _region


@tool("Detect the geographic region for a given country name")
def detect_region(country: str) -> str:
    """
    Detect the region for a given country.
    
    Args:
        country: Country name
        
    Returns:
        Region name (e.g., 'pan-European', 'Pan-Asian-Pacific')
    """
    if not country:
        return "Unknown"
    
    country_lower = country.lower().strip()
    
    # Direct match
    if country_lower in _COUNTRY_TO_REGION:
        return _COUNTRY_TO_REGION[country_lower]
    
    # Partial match
    for known_country, region in _COUNTRY_TO_REGION.items():
        if known_country in country_lower or country_lower in known_country:
            return region
    
    return "Unknown"


@tool("Get region summary for a list of transactions")
def get_region_summary(transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Get a summary of regions from transaction data.
    
    Args:
        transactions: List of transaction dictionaries with 'Provider country'
        
    Returns:
        Dictionary with regions and their transaction counts
    """
    region_counts = {}
    region_countries = {}
    
    for txn in transactions:
        country = txn.get("Provider country", "Unknown")
        region = detect_region(country)
        
        if region not in region_counts:
            region_counts[region] = 0
            region_countries[region] = set()
        
        region_counts[region] += 1
        region_countries[region].add(country)
    
    return {
        "regions": {
            region: {
                "count": count,
                "countries": list(region_countries[region])
            }
            for region, count in region_counts.items()
        },
        "total_transactions": len(transactions)
    }


def get_region_code(region: str) -> str:
    """Get the short code for a region."""
    return REGION_CODES.get(region, "unk")


def get_regions_for_transaction_type(
    transactions: List[Dict[str, Any]]
) -> List[str]:
    """Get list of unique regions for a set of transactions."""
    summary = get_region_summary(transactions)
    return list(summary.get("regions", {}).keys())
