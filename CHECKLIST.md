# Feature Factory Demo — Scraping Pipeline Checklist

## Pre-Scrape

- [ ] Verify target URL is reachable (no auth wall, robots.txt compliant)
- [ ] Confirm `requests` + `beautifulsoup4` are installed
  ```bash
  python -c "import requests; import bs4; print('OK')"
  ```
- [ ] Check CLAUDE.md hooks are active (try reading .env — should block)
- [ ] Set USER_AGENT in scrape.py for target site

## During Scrape

- [ ] Run with single URL first: `python3 scrape.py https://example.com`
- [ ] Verify output format: `scrape_results.csv` with headers url,title,description
- [ ] Check for rate-limiting (respect 1-2 requests/second)
- [ ] Handle errors gracefully (try/except around each URL)

## Post-Scrape

- [ ] Verify CSV has expected data (urls resolved, titles not empty)
- [ ] Run `python3 -c "import csv; r=csv.DictReader(open('scrape_results.csv')); print(sum(1 for _ in r))"` to count rows
- [ ] Add new results to existing CSV (append mode) or create fresh run
- [ ] Log scrape metadata:
  - Date: _(today's date)_
  - URLs scraped: _(count)_
  - Success rate: _(% successful)_
  - Notes: _(any issues, CAPTCHAs, rate limits)_

## Maintenance

- [ ] Refresh `scrape.py` if requests/bs4 API changes
- [ ] Update USER_AGENT if site detects Termux
- [ ] Add new URLs to pipeline as needed
- [ ] Review scrape_results.csv for data quality monthly

## Termux-Specific Notes

- [ ] No `crawl4ai`/`ddgs` — use `requests`+`beautifulsoup4` only (pure Python)
- [ ] ffmpeg not needed for scraping (only for media processing in proot-distro)
- [ ] Memory persistence: results stored in `~/cc-work/` for future sessions
- [ ] Back up important CSVs to external storage if needed