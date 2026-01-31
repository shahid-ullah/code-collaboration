"""
Region Detection Utility - Maps countries to regions automatically.
Uses fields from ic-transaction-volume.json:
- Provider country, Receiver country
"""

from typing import Dict, List, Any, Optional


# Comprehensive region mapping
REGION_MAPPING = {
    "European": [
        "Germany", "France", "Italy", "Spain", "United Kingdom", "UK",
        "Netherlands", "Belgium", "Poland", "Austria", "Switzerland",
        "Sweden", "Norway", "Denmark", "Finland", "Ireland", "Portugal",
        "Greece", "Czech Republic", "Czechia", "Hungary", "Romania",
        "Bulgaria", "Slovakia", "Slovenia", "Croatia", "Serbia",
        "Estonia", "Latvia", "Lithuania", "Luxembourg", "Malta", "Cyprus"
    ],
    "Asian-Pacific": [
        "China", "Japan", "South Korea", "Korea", "India", "Singapore",
        "Indonesia", "Thailand", "Vietnam", "Malaysia", "Philippines",
        "Taiwan", "Hong Kong", "Australia", "New Zealand", "Pakistan",
        "Bangladesh", "Sri Lanka", "Myanmar", "Cambodia", "Laos"
    ],
    "Americas": [
        "United States", "USA", "US", "Canada", "Mexico", "Brazil",
        "Argentina", "Chile", "Colombia", "Peru", "Venezuela",
        "Ecuador", "Bolivia", "Paraguay", "Uruguay", "Costa Rica",
        "Panama", "Puerto Rico", "Dominican Republic", "Cuba"
    ],
    "Middle East/Africa": [
        "United Arab Emirates", "UAE", "Saudi Arabia", "Qatar", "Kuwait",
        "Bahrain", "Oman", "Israel", "Turkey", "Egypt", "South Africa",
        "Nigeria", "Kenya", "Morocco", "Algeria", "Tunisia", "Ghana",
        "Ethiopia", "Tanzania", "Uganda", "Zimbabwe", "Botswana"
    ]
}

# Create reverse lookup for faster matching
_COUNTRY_TO_REGION: Dict[str, str] = {}
for region, countries in REGION_MAPPING.items():
    for country in countries:
        _COUNTRY_TO_REGION[country.lower().strip()] = region


def detect_region(country: str) -> str:
    """
    Detect the region for a given country.
    """
    if not country:
        return "Unknown"
    
    country_lower = country.lower().strip()
    
    # Direct match
    if country_lower in _COUNTRY_TO_REGION:
        return _COUNTRY_TO_REGION[country_lower]
    
    # Partial match (for variations like "United States ")
    for known_country, region in _COUNTRY_TO_REGION.items():
        if known_country in country_lower or country_lower in known_country:
            return region
    
    return "Unknown"


def get_region_summary(transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Get a summary of regions involved in transactions.
    Uses field names from ic-transaction-volume.json:
    - Provider country
    - Receiver country
    """
    regions = {}
    countries = set()
    
    for txn in transactions:
        provider_country = txn.get("Provider country", "")
        recipient_country = txn.get("Receiver country", "")
        
        for country in [provider_country, recipient_country]:
            if country:
                country_clean = country.strip()
                countries.add(country_clean)
                region = detect_region(country_clean)
                if region not in regions:
                    regions[region] = {"count": 0, "countries": set()}
                regions[region]["count"] += 1
                regions[region]["countries"].add(country_clean)
    
    # Convert sets to lists for JSON serialization
    for region in regions:
        regions[region]["countries"] = list(regions[region]["countries"])
    
    return {
        "total_countries": len(countries),
        "countries": list(countries),
        "regions": regions
    }
