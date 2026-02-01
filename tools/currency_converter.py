"""
Currency Converter Tool - Convert between currencies and format values.
"""

from typing import Union
from graphbit import tool


# Default conversion rates
EUR_TO_USD = 1.08
EUR_TO_GBP = 0.86
EUR_TO_JPY = 163.5
EUR_TO_CNY = 7.85


@tool("Convert EUR amount to USD")
def convert_eur_to_usd(amount: float, rate: float = EUR_TO_USD) -> float:
    """
    Convert EUR to USD.
    
    Args:
        amount: Amount in EUR
        rate: Conversion rate (default: 1.08)
        
    Returns:
        Amount in USD
    """
    return round(amount * rate, 2)


@tool("Format a currency value with thousand separators and currency symbol")
def format_currency(
    amount: float,
    currency: str = "EUR",
    decimals: int = 0,
    include_symbol: bool = True
) -> str:
    """
    Format a currency value for display.
    
    Args:
        amount: Numeric amount
        currency: Currency code (EUR, USD, GBP, etc.)
        decimals: Number of decimal places
        include_symbol: Whether to include currency symbol
        
    Returns:
        Formatted currency string
    """
    symbols = {
        "EUR": "€",
        "USD": "$",
        "GBP": "£",
        "JPY": "¥",
        "CNY": "¥"
    }
    
    symbol = symbols.get(currency, currency)
    
    if decimals == 0:
        formatted = f"{amount:,.0f}"
    else:
        formatted = f"{amount:,.{decimals}f}"
    
    if include_symbol:
        if currency in ["EUR", "GBP"]:
            return f"{symbol}{formatted}"
        else:
            return f"{symbol}{formatted}"
    
    return formatted


def convert_currency(
    amount: float,
    from_currency: str,
    to_currency: str,
    rates: dict = None
) -> float:
    """
    Convert between currencies.
    
    Args:
        amount: Amount to convert
        from_currency: Source currency code
        to_currency: Target currency code
        rates: Optional custom rates dict
        
    Returns:
        Converted amount
    """
    default_rates = {
        ("EUR", "USD"): EUR_TO_USD,
        ("EUR", "GBP"): EUR_TO_GBP,
        ("EUR", "JPY"): EUR_TO_JPY,
        ("EUR", "CNY"): EUR_TO_CNY,
        ("USD", "EUR"): 1 / EUR_TO_USD,
    }
    
    if rates:
        default_rates.update(rates)
    
    key = (from_currency, to_currency)
    if key in default_rates:
        return round(amount * default_rates[key], 2)
    
    # Try reverse
    reverse_key = (to_currency, from_currency)
    if reverse_key in default_rates:
        return round(amount / default_rates[reverse_key], 2)
    
    raise ValueError(f"No conversion rate for {from_currency} to {to_currency}")
