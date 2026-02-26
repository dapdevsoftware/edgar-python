"""
edgar-client: Python client for the SEC EDGAR Financial Data API

Get your API key at:
https://rapidapi.com/dapdev-dapdev-default/api/sec-edgar-financial-data-api
"""

from .client import EdgarAPI, Portfolio, Holding, Company

__all__ = ["EdgarAPI", "Portfolio", "Holding", "Company"]
__version__ = "0.1.0"
