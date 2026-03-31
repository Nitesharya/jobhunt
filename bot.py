import os
import json
import time
import hashlib
import logging
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import schedule
import threading

# ── Config ────────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8780813700:AAGFtnK3f5KpuUTC4mTzAAy70VDrVU5_CEY")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "-1003792745502")
CHECK_INTERVAL_MINUTES = 30
SEEN_JOBS_FILE = "seen_jobs.json"

# Job search keywords & location
KEYWORDS = ["data science fresher", "data scientist fresher", "junior data scientist", "data analyst fresher"]
LOCATION = "Bengaluru"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# ── Seen jobs store ────────────────────────────────────────────────────────────
def load_seen():
    if os.path.exists(SEEN_JOBS_FILE):
        with open(SEEN_JOBS_FILE) as f:
            return set(json.load(f))
    return set()

def save_seen(seen: set):
    with open(SEEN_JOBS_FILE, "w") as f:
        json.dump(list(seen), f)

def job_id(title: str, company: str, source: str) -> str:
    return hashlib.md5(f"{title}{company}{source}".lower().encode()).hexdigest()

# ── Telegram sender ────────────────────────────────────────────────────────────
def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        log.info("✅ Telegram message sent")
    except Exception as e:
        log.error(f"❌ Telegram error: {e}")

# ── LinkedIn scraper ───────────────────────────────────────────────────────────
def scrape_linkedin(keyword: str) -> list[dict]:
    jobs = []
    query = keyword.replace(" ", "%20")
    url = (
        f"https://www.linkedin.com/jobs/search?"
        f"keywords={query}&location={LOCATION}&f_E=1&f_TPR=r1800&sortBy=DD"
    )
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select("div.base-card")[:10]
        for card in cards:
            title_el = card.select_one("h3.base-search-card__title")
            company_el = card.select_one("h4.base-search-card__subtitle")
            link_el = card.select_one("a.base-card__full-link")
            location_el = card.select_one("span.job-search-card__location")
            if title_el and company_el and link_el:
                jobs.append({
                    "title": title_el.get_text(strip=True),
                    "company": company_el.get_text(strip=True),
                    "location": location_el.get_text(strip=True) if location_el else LOCATION,
                    "link": link_el["href"].split("?")[0],
                    "source": "LinkedIn",
                })
    except Exception as e:
        log.error(f"LinkedIn scrape error: {e}")
    return jobs

# ── Naukri scraper ─────────────────────────────────────────────────────────────
def scrape_naukri(keyword: str) -> list[dict]:
    jobs = []
    query = keyword.replace(" ", "-")
    url = f"https://www.naukri.com/{query}-jobs-in-bengaluru?experience=0"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    try:
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select("article.jobTuple")[:10]
        for card in cards:
            title_el = card.select_one("a.title")
            company_el = card.select_one("a.subTitle")
            if title_el and company_el:
                jobs.append({
                    "title": title_el.get_text(strip=True),
                    "company": company_el.get_text(strip=True),
                    "location": LOCATION,
                    "link": title_el.get("href", "https://naukri.com"),
                    "source": "Naukri",
                })
    except Exception as e:
        log.error(f"Naukri scrape error: {e}")
    return jobs

# ── Format & dispatch ──────────────────────────────────────────────────────────
SOURCE_EMOJI = {"LinkedIn": "💼", "Naukri": "🔍"}

def format_job(job: dict) -> str:
    emoji = SOURCE_EMOJI.get(job["source"], "📌")
    return (
        f"{emoji} <b>{job['title']}</b>\n"
        f"🏢 {job['company']}\n"
        f"📍 {job['location']}\n"
        f"🌐 {job['source']}\n"
        f"🔗 <a href='{job['link']}'>Apply Now</a>"
    )

# ── Main check loop ────────────────────────────────────────────────────────────
def check_jobs():
    log.info("🔎 Checking for new jobs...")
    seen = load_seen()
    new_jobs = []

    for keyword in KEYWORDS:
        log.info(f"  Scraping LinkedIn for: {keyword}")
        new_jobs += scrape_linkedin(keyword)
        time.sleep(2)
        log.info(f"  Scraping Naukri for: {keyword}")
        new_jobs += scrape_naukri(keyword)
        time.sleep(2)

    dispatched = 0
    for job in new_jobs:
        jid = job_id(job["title"], job["company"], job["source"])
        if jid not in seen:
            seen.add(jid)
            send_telegram(format_job(job))
            dispatched += 1
            time.sleep(1)  # rate limit

    save_seen(seen)
    log.info(f"✅ Done. {dispatched} new job(s) sent.")

    if dispatched == 0:
        log.info("No new jobs found this cycle.")

# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log.info("🤖 Job Alert Bot started!")
    send_telegram(
        "🤖 <b>Job Alert Bot is now LIVE!</b>\n\n"
        f"🔎 Monitoring: LinkedIn & Naukri\n"
        f"📍 Location: {LOCATION}\n"
        f"⏱ Checking every {CHECK_INTERVAL_MINUTES} minutes\n\n"
        "I'll ping you the moment new Data Science jobs are posted! 🚀"
    )

    # Run once immediately
    check_jobs()

    # Schedule every 30 minutes
    schedule.every(CHECK_INTERVAL_MINUTES).minutes.do(check_jobs)

    while True:
        schedule.run_pending()
        time.sleep(60)
