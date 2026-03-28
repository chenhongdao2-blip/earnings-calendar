#!/usr/bin/env python3
"""Test file to demonstrate Claude auto-fix capability"""

def calculate_revenue(price, quantity):
    """Calculate total revenue - intentionally has a bug"""
    return price * quantity  # Missing validation

def format_currency(amount)
    """Format amount as currency - syntax error here"""
    return f"${amount:,.2f}"

if __name__ == "__main__":
    revenue = calculate_revenue(100, 50)
    print(format_currency(revenue))
