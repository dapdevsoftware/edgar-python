"""
Example: Search for a Company and View its Profile

Demonstrates searching for companies by name or ticker, then fetching the
full company profile including recent SEC filings.

Get your free API key:
https://rapidapi.com/dapdev-dapdev-default/api/sec-edgar-financial-data-api
"""

import os
import sys
from edgar_client import EdgarAPI

API_KEY = os.environ.get("RAPIDAPI_KEY", "YOUR_API_KEY_HERE")


def main():
    query = sys.argv[1] if len(sys.argv) > 1 else "Apple"

    with EdgarAPI(api_key=API_KEY) as api:
        # --- Search ---
        print(f'Searching for "{query}"...\n')
        results = api.search_companies(query, limit=5)

        if not results:
            print("No companies found.")
            return

        print(f"{'CIK':<12} {'Ticker':<8} {'Name'}")
        print("-" * 50)
        for c in results:
            print(f"{c.cik:<12} {c.ticker:<8} {c.name}")

        # --- Profile for the first result ---
        first = results[0]
        print(f"\nFetching profile for {first.name} (CIK {first.cik})...\n")
        profile = api.company(first.cik)

        sep = "=" * 60
        print(sep)
        print("  " + profile.get("name", "N/A"))
        print("  Ticker      : " + profile.get("ticker", "N/A"))
        print("  SIC         : " + str(profile.get("sic", "N/A")))
        print("  Industry    : " + profile.get("sic_description", "N/A"))
        print("  State       : " + profile.get("state_of_inc", "N/A"))
        print("  Fiscal Year : " + profile.get("fiscal_year_end", "N/A"))
        print(sep)

        # --- Recent filings ---
        filings = profile.get("recent_filings", [])[:10]
        if filings:
            print("\nRecent Filings:")
            print(f"  {'Form':<12} {'Filed':<14} {'Description'}")
            print("  " + "-" * 55)
            for f in filings:
                form = f.get("form", "")
                filed = f.get("filed", "")
                desc = f.get("description", "")[:40]
                print(f"  {form:<12} {filed:<14} {desc}")


if __name__ == "__main__":
    main()
