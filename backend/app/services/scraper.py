"""
Lead Scraper Service
Finds businesses from Google Maps (via SerpAPI), Yelp, and Yellow Pages.
Uses Playwright for direct scraping with rate limiting.
"""
import asyncio
import re
import json
import httpx
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from tenacity import retry, stop_after_attempt, wait_exponential
import tldextract

from app.core.config import settings
from app.schemas.schemas import LeadCreate


ua = UserAgent()

HEADERS = {
    "User-Agent": ua.random,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}


class BusinessScraper:
    """Scrapes business listings from multiple sources."""

    def __init__(self):
        self.delay = settings.SCRAPE_DELAY_SECONDS

    async def find_businesses(
        self,
        city: str,
        country: str,
        business_type: str,
        max_results: int = 50,
    ) -> List[Dict[str, Any]]:
        """Aggregate results from all sources."""
        all_results = []
        seen_names = set()

        sources = [
            self._scrape_yelp(city, country, business_type, max_results // 2),
            self._scrape_yellow_pages(city, country, business_type, max_results // 2),
        ]

        if settings.SERPAPI_KEY:
            sources.append(
                self._scrape_google_maps(city, country, business_type, max_results)
            )

        results = await asyncio.gather(*sources, return_exceptions=True)

        for source_results in results:
            if isinstance(source_results, Exception):
                print(f"Scraper error: {source_results}")
                continue
            for biz in source_results:
                key = biz["business_name"].lower().strip()
                if key not in seen_names:
                    seen_names.add(key)
                    all_results.append(biz)

        return all_results[:max_results]

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _scrape_google_maps(
        self, city: str, country: str, business_type: str, limit: int
    ) -> List[Dict[str, Any]]:
        """Use SerpAPI to get Google Maps results."""
        if not settings.SERPAPI_KEY:
            return []

        results = []
        async with httpx.AsyncClient(timeout=30) as client:
            params = {
                "engine": "google_maps",
                "q": f"{business_type} in {city}, {country}",
                "type": "search",
                "api_key": settings.SERPAPI_KEY,
                "num": min(limit, 20),
            }
            try:
                resp = await client.get("https://serpapi.com/search", params=params)
                data = resp.json()

                for place in data.get("local_results", []):
                    results.append({
                        "business_name": place.get("title", ""),
                        "website": place.get("website"),
                        "phone": place.get("phone"),
                        "address": place.get("address"),
                        "city": city,
                        "country": country,
                        "business_type": business_type,
                        "rating": place.get("rating"),
                        "review_count": place.get("reviews", 0),
                        "source": "google_maps",
                    })
            except Exception as e:
                print(f"SerpAPI error: {e}")

        await asyncio.sleep(self.delay)
        return results

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _scrape_yelp(
        self, city: str, country: str, business_type: str, limit: int
    ) -> List[Dict[str, Any]]:
        """Scrape Yelp search results."""
        results = []
        location = f"{city}, {country}"
        url = (
            f"https://www.yelp.com/search"
            f"?find_desc={business_type.replace(' ', '+')}"
            f"&find_loc={location.replace(' ', '+')}"
            f"&limit=20"
        )

        async with httpx.AsyncClient(
            headers={**HEADERS, "User-Agent": ua.random},
            follow_redirects=True,
            timeout=20,
        ) as client:
            try:
                resp = await client.get(url)
                soup = BeautifulSoup(resp.text, "lxml")

                # Yelp embeds data in script tags as JSON
                scripts = soup.find_all("script", type="application/json")
                for script in scripts:
                    try:
                        data = json.loads(script.string or "{}")
                        # Navigate Yelp's JSON structure
                        businesses = self._extract_yelp_businesses(data)
                        results.extend(businesses)
                        if results:
                            break
                    except (json.JSONDecodeError, TypeError):
                        pass

                # Fallback: HTML parsing
                if not results:
                    results = self._parse_yelp_html(soup, city, country, business_type)

            except Exception as e:
                print(f"Yelp scrape error: {e}")

        await asyncio.sleep(self.delay)
        return results[:limit]

    def _extract_yelp_businesses(self, data: Dict) -> List[Dict]:
        """Extract businesses from Yelp's JSON structure."""
        results = []
        try:
            # Yelp embeds search results in a specific JSON path
            if "legacyProps" in data:
                search_results = (
                    data.get("legacyProps", {})
                    .get("searchAppProps", {})
                    .get("searchPageProps", {})
                    .get("mainContentComponentsListProps", [])
                )
                for item in search_results:
                    biz = item.get("bizId") or item.get("searchResultBusiness", {})
                    if isinstance(biz, dict) and biz.get("name"):
                        results.append({
                            "business_name": biz.get("name", ""),
                            "website": biz.get("website", {}).get("href"),
                            "phone": biz.get("phone"),
                            "address": " ".join(
                                biz.get("formattedAddress", [])
                            ),
                            "rating": biz.get("rating"),
                            "review_count": biz.get("reviewCount", 0),
                            "source": "yelp",
                        })
        except Exception:
            pass
        return results

    def _parse_yelp_html(
        self, soup: BeautifulSoup, city: str, country: str, business_type: str
    ) -> List[Dict]:
        """Fallback HTML parser for Yelp."""
        results = []
        listings = soup.select('[data-testid="serp-ia-card"]') or soup.select(".businessName__09f24__EYSZE")
        
        for listing in listings[:20]:
            name_el = listing.select_one("a[name]") or listing.select_one("h3 a")
            if not name_el:
                continue
            
            name = name_el.get_text(strip=True)
            rating_el = listing.select_one('[aria-label*="star rating"]')
            rating = None
            if rating_el:
                match = re.search(r"([\d.]+)", rating_el.get("aria-label", ""))
                if match:
                    rating = float(match.group(1))

            results.append({
                "business_name": name,
                "website": None,
                "phone": None,
                "address": f"{city}, {country}",
                "city": city,
                "country": country,
                "business_type": business_type,
                "rating": rating,
                "review_count": 0,
                "source": "yelp",
            })
        return results

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _scrape_yellow_pages(
        self, city: str, country: str, business_type: str, limit: int
    ) -> List[Dict[str, Any]]:
        """Scrape Yellow Pages (US) or equivalent."""
        results = []
        slug_type = business_type.lower().replace(" ", "-")
        slug_city = city.lower().replace(" ", "-")
        url = f"https://www.yellowpages.com/search?search_terms={business_type}&geo_location_terms={city}+{country}"

        async with httpx.AsyncClient(
            headers={**HEADERS, "User-Agent": ua.random},
            follow_redirects=True,
            timeout=20,
        ) as client:
            try:
                resp = await client.get(url)
                soup = BeautifulSoup(resp.text, "lxml")
                listings = soup.select(".result")

                for listing in listings[:limit]:
                    name_el = listing.select_one(".business-name") or listing.select_one("a.business-name")
                    if not name_el:
                        continue

                    name = name_el.get_text(strip=True)
                    phone_el = listing.select_one(".phones")
                    website_el = listing.select_one("a.track-visit-website")
                    address_el = listing.select_one(".street-address")
                    rating_el = listing.select_one(".rating")

                    rating = None
                    if rating_el:
                        match = re.search(r"([\d.]+)", rating_el.get_text())
                        if match:
                            rating = float(match.group(1))

                    results.append({
                        "business_name": name,
                        "website": website_el.get("href") if website_el else None,
                        "phone": phone_el.get_text(strip=True) if phone_el else None,
                        "address": address_el.get_text(strip=True) if address_el else f"{city}, {country}",
                        "city": city,
                        "country": country,
                        "business_type": business_type,
                        "rating": rating,
                        "review_count": 0,
                        "source": "yellowpages",
                    })
            except Exception as e:
                print(f"Yellow Pages scrape error: {e}")

        await asyncio.sleep(self.delay)
        return results


class EmailFinder:
    """Extracts email addresses from business websites."""

    EMAIL_PATTERN = re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    )
    COMMON_PATTERNS = [
        "info@{domain}",
        "contact@{domain}",
        "hello@{domain}",
        "admin@{domain}",
        "support@{domain}",
    ]

    async def find_email(self, website_url: str) -> Optional[Dict[str, Any]]:
        """Try to find an email for a business website."""
        if not website_url:
            return None

        extracted = tldextract.extract(website_url)
        domain = f"{extracted.domain}.{extracted.suffix}"

        # 1. Scan homepage and contact page
        emails = await self._scan_website(website_url)

        if emails:
            best = self._rank_emails(emails, domain)
            return {"email": best, "confidence": 0.9, "method": "website_scan"}

        # 2. Generate pattern-based guesses
        pattern_email = f"info@{domain}"
        return {"email": pattern_email, "confidence": 0.3, "method": "pattern"}

    async def _scan_website(self, url: str) -> List[str]:
        """Scan homepage and /contact page for emails."""
        found = set()
        pages = [url, url.rstrip("/") + "/contact", url.rstrip("/") + "/about"]

        async with httpx.AsyncClient(
            headers={**HEADERS, "User-Agent": ua.random},
            follow_redirects=True,
            timeout=15,
        ) as client:
            for page_url in pages[:2]:
                try:
                    resp = await client.get(page_url)
                    emails = self.EMAIL_PATTERN.findall(resp.text)
                    for email in emails:
                        # Filter out false positives
                        if not any(x in email.lower() for x in [
                            "example", "test", "noreply", "no-reply",
                            "sentry", "png", "jpg", "svg", "woff"
                        ]):
                            found.add(email.lower())
                    await asyncio.sleep(0.5)
                except Exception:
                    pass

        return list(found)

    def _rank_emails(self, emails: List[str], domain: str) -> str:
        """Pick the best email from a list."""
        # Prefer business-domain emails over generic ones
        domain_emails = [e for e in emails if domain in e]
        if domain_emails:
            # Prefer common business prefixes
            for prefix in ["info", "contact", "hello", "admin"]:
                for e in domain_emails:
                    if e.startswith(prefix):
                        return e
            return domain_emails[0]
        return emails[0]
