"""Pull fresh LinkedIn job postings via Apify's linkedin-jobs-scraper actor.

The actor takes LinkedIn job-search URLs. We build one URL per
keyword+location using LinkedIn's own filters:
  f_TPR=r86400  -> posted in the last 24 hours
  f_WT=2        -> remote jobs (applied to the country-wide search only)
"""
from urllib.parse import urlencode

import requests

from config import APIFY_TOKEN

ACTOR_ENDPOINT = (
    "https://api.apify.com/v2/acts/curious_coder~linkedin-jobs-scraper"
    "/run-sync-get-dataset-items"
)


def _search_urls(keyword: str, prefs: dict) -> list[str]:
    urls = []
    for location in prefs["locations"]:
        params = {"keywords": keyword, "location": location, "f_TPR": "r86400"}
        if prefs.get("remote_ok") and location.lower() in ("united states", "usa"):
            params["f_WT"] = "2"
        urls.append("https://www.linkedin.com/jobs/search/?" + urlencode(params))
    return urls


def _normalize(item: dict) -> dict | None:
    url = item.get("link") or item.get("jobUrl") or item.get("url")
    title = item.get("title") or item.get("jobTitle")
    if not url or not title:
        return None
    return {
        "job_url": url.split("?")[0],
        "title": title,
        "company": item.get("companyName") or item.get("company") or "Unknown",
        "location": item.get("location") or "",
        "description": (item.get("descriptionText") or item.get("description") or "")[:12000],
        "source": "linkedin/apify",
        "posted_at": item.get("postedAt") or item.get("publishedAt"),
    }


def scrape_jobs(prefs: dict) -> list[dict]:
    jobs: dict[str, dict] = {}
    per_kw = max(10, int(prefs.get("results_per_keyword", 15)))
    for keyword in prefs["search_keywords"]:
        urls = _search_urls(keyword, prefs)
        payload = {"urls": urls, "count": max(10, per_kw * len(urls))}
        try:
            resp = requests.post(
                ACTOR_ENDPOINT,
                params={"token": APIFY_TOKEN},
                json=payload,
                timeout=300,
            )
            resp.raise_for_status()
            items = resp.json()
        except Exception as e:
            print(f"[scraper] '{keyword}' failed: {e}")
            continue
        added = 0
        for item in items if isinstance(items, list) else []:
            job = _normalize(item)
            if job and job["job_url"] not in jobs:
                jobs[job["job_url"]] = job  # dedupe within the batch by URL
                added += 1
        print(f"[scraper] '{keyword}': +{added} jobs")
    print(f"[scraper] {len(jobs)} unique jobs scraped")
    return list(jobs.values())
