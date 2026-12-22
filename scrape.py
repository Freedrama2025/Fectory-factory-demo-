#!/usr/bin/env python3
"""
Web scraping pipeline for cc-work (Termux Android).
Uses requests + beautifulsoup4 — pure Python, no native deps.
Works with pip install (no Rust/maturin/libxml2-dev required).
"""

import csv
import sys
from typing import List, Dict

import requests
from bs4 import BeautifulSoup

# Configuration
USER_AGENT = "Mozilla/5.0 (Android; Termux; aarch64) AppleWebKit/537.36"
TIMEOUT = 30  # seconds


def fetch_page(url: str) -> str:
    """Fetch a webpage and return its HTML content."""
    headers = {"User-Agent": USER_AGENT}
    response = requests.get(url, headers=headers, timeout=TIMEOUT)
    response.raise_for_status()
    return response.text


def parse_html(html: str, base_url: str) -> List[Dict]:
    """Parse HTML and extract links, titles, and descriptions."""
    soup = BeautifulSoup(html, "html.parser")

    results = []

    # Extract all links with text
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        text = a_tag.get_text(strip=True)

        # Resolve relative URLs
        from urllib.parse import urljoin
        full_url = urljoin(base_url, href)

        results.append(
            {
                "url": full_url,
                "title": text or None,
                "description": None,  # Will be populated if meta tags found
            }
        )

    # Try to extract meta description
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc and meta_desc.get("content"):
        for result in results:
            if result["description"] is None:
                result["description"] = meta_desc["content"]

    return results


def scrape_url(url: str) -> List[Dict]:
    """Scrape a single URL and return parsed results."""
    print(f"Fetching: {url}")
    html = fetch_page(url)
    return parse_html(html, url)


def scrape_multiple(urls: List[str], output_file: str = None) -> List[Dict]:
    """Scrape multiple URLs and optionally save to CSV."""
    all_results = []

    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Scraping: {url}")
        try:
            results = scrape_url(url)
            all_results.extend(results)
        except Exception as e:
            print(f"  ✗ Error: {e}")

    # Save to CSV if output_file specified
    if output_file:
        write_csv(all_results, output_file)

    return all_results


def write_csv(results: List[Dict], filepath: str) -> None:
    """Write results to a CSV file."""
    fieldnames = ["url", "title", "description"]
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    print(f"Saved {len(results)} results to {filepath}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python scrape.py <url> [url2] [url3] ... [--output <csv_file>]")
        print("Example: python scrape.py https://example.com")
        print("Example: python scrape.py url1 url2 --output results.csv")
        sys.exit(1)

    # Parse arguments
    urls = []
    output_file = None

    i = 1
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--output" and i + 1 < len(sys.argv):
            output_file = sys.argv[i + 1]
            i += 2
        else:
            urls.append(arg)
            i += 1

    if not urls:
        print("Error: No URLs provided.")
        sys.exit(1)

    # Scrape
    results = scrape_multiple(urls, output_file)

    # Summary
    print(f"\n{'='*50}")
    print(f"Scraped {len(results)} total items")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()