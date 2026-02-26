"""SEC EDGAR Financial Data API Client"""
import httpx
from dataclasses import dataclass


@dataclass
class Holding:
    """A single position in a 13F institutional holdings report."""
    name_of_issuer: str
    title_of_class: str
    cusip: str
    value_usd: int
    shares: int
    share_type: str
    investment_discretion: str

    @property
    def value_millions(self) -> float:
        """Position value in millions of USD."""
        return self.value_usd / 1_000_000


@dataclass
class Portfolio:
    """A complete 13F filing snapshot for an institutional investor."""
    cik: int
    company_name: str
    report_date: str
    total_value_usd: int
    total_holdings: int
    holdings: list[Holding]

    @property
    def total_value_billions(self) -> float:
        """Total portfolio value in billions of USD."""
        return self.total_value_usd / 1_000_000_000

    def top(self, n: int = 10) -> list[Holding]:
        """Return the top N holdings sorted by value (largest first)."""
        return sorted(self.holdings, key=lambda h: h.value_usd, reverse=True)[:n]


@dataclass
class Company:
    """A company returned from a search query."""
    cik: int
    name: str
    ticker: str


class EdgarAPI:
    """Client for the SEC EDGAR Financial Data API on RapidAPI.

    Provides access to institutional 13F holdings, SEC filings, and
    company profiles for over 10,000 public companies.

    Get your API key at:
    https://rapidapi.com/dapdev-dapdev-default/api/sec-edgar-financial-data-api

    Basic usage::

        from edgar_client import EdgarAPI

        with EdgarAPI(api_key="YOUR_KEY") as api:
            portfolio = api.holdings(EdgarAPI.BERKSHIRE)
            for h in portfolio.top(5):
                print(f"{h.name_of_issuer}: ${h.value_millions:.1f}M")
    """

    BASE_URL = "https://sec-edgar-financial-data-api.p.rapidapi.com"

    # Handy CIK constants for well-known institutional investors
    BERKSHIRE = 1067983
    BRIDGEWATER = 1350694
    CITADEL = 1423053
    RENAISSANCE = 1037389
    VANGUARD = 102909
    BLACKROCK = 1364742

    def __init__(self, api_key: str):
        """Initialise the client with your RapidAPI key.

        Args:
            api_key: Your RapidAPI key. Obtain one (free tier available) at
                https://rapidapi.com/dapdev-dapdev-default/api/sec-edgar-financial-data-api
        """
        self.api_key = api_key
        self._client = httpx.Client(
            base_url=self.BASE_URL,
            headers={
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": "sec-edgar-financial-data-api.p.rapidapi.com",
            },
            timeout=30.0,
        )

    # ------------------------------------------------------------------
    # Holdings
    # ------------------------------------------------------------------

    def holdings(self, cik: int, limit: int = 100) -> Portfolio:
        """Get the latest 13F holdings for an institutional investor.

        Args:
            cik: SEC Central Index Key for the institution.
                 Use the built-in constants (e.g. ``EdgarAPI.BERKSHIRE``)
                 or search with :meth:`search_companies`.
            limit: Maximum number of individual positions to return
                   (default 100).

        Returns:
            A :class:`Portfolio` object with holdings and aggregate stats.

        Example::

            portfolio = api.holdings(EdgarAPI.BERKSHIRE)
            print(f"Total: ${portfolio.total_value_billions:.1f}B")
        """
        resp = self._client.get(f"/holdings/13f/{cik}", params={"limit": limit})
        resp.raise_for_status()
        data = resp.json()
        return Portfolio(
            cik=data["cik"],
            company_name=data["company_name"],
            report_date=data["report_date"],
            total_value_usd=data["total_value_usd"],
            total_holdings=data["total_holdings"],
            holdings=[Holding(**h) for h in data["holdings"]],
        )

    # ------------------------------------------------------------------
    # Companies
    # ------------------------------------------------------------------

    def search_companies(self, query: str, limit: int = 10) -> list[Company]:
        """Search for companies by name or ticker symbol.

        Args:
            query: Company name or ticker (e.g. ``"Apple"`` or ``"AAPL"``).
            limit: Maximum number of results to return (default 10).

        Returns:
            A list of :class:`Company` objects.

        Example::

            results = api.search_companies("Tesla")
            for c in results:
                print(c.cik, c.ticker, c.name)
        """
        resp = self._client.get(
            "/companies/search", params={"query": query, "limit": limit}
        )
        resp.raise_for_status()
        return [Company(**c) for c in resp.json()["results"]]

    def company(self, cik: int) -> dict:
        """Get a company profile including recent SEC filings.

        Args:
            cik: SEC Central Index Key for the company.

        Returns:
            A dict with company metadata and a list of recent filings.

        Example::

            profile = api.company(320193)   # Apple Inc.
            print(profile["name"], profile["sic_description"])
        """
        resp = self._client.get(f"/companies/{cik}")
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Filings
    # ------------------------------------------------------------------

    def search_filings(
        self,
        query: str = "",
        form_type: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """Search SEC filings across all filers.

        Args:
            query: Free-text search term (company name, topic, etc.).
            form_type: Filter by form type, e.g. ``"10-K"``, ``"13F-HR"``,
                       ``"8-K"``.
            limit: Maximum number of results to return (default 20).

        Returns:
            A list of filing dicts, each containing metadata and a link
            to the full filing document.

        Example::

            filings = api.search_filings(form_type="10-K", limit=5)
            for f in filings:
                print(f["company_name"], f["filed_date"])
        """
        params: dict = {"limit": limit}
        if query:
            params["query"] = query
        if form_type:
            params["type"] = form_type
        resp = self._client.get("/filings/search", params=params)
        resp.raise_for_status()
        return resp.json()["results"]

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self._client.close()

    def close(self):
        """Close the underlying HTTP connection pool."""
        self._client.close()
