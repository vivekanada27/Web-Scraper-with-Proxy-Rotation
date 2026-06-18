import random
import time
from urllib.parse import urlparse

# Pool of realistic user agents for different browsers and operating systems
USER_AGENTS = [
    # Chrome on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 11.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    # Chrome on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    # Firefox on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
    # Firefox on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:123.0) Gecko/20100101 Firefox/123.0",
    # Safari on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_3_1) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3.1 Safari/605.1.15",
    # Edge on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0"
]

ACCEPT_LANGUAGES = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.8,en-US;q=0.6",
    "en-US,en;q=0.8,fr;q=0.6,de;q=0.4"
]

REFERERS = [
    "https://www.google.com/",
    "https://www.bing.com/",
    "https://duckduckgo.com/",
    "https://www.yahoo.com/"
]

def get_random_headers(target_url: str = None) -> dict:
    """
    Generates a full set of realistic, randomized browser headers.
    If target_url is provided, it populates Host and Referer appropriately.
    """
    ua = random.choice(USER_AGENTS)
    lang = random.choice(ACCEPT_LANGUAGES)
    
    headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": lang,
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "cross-site",
        "Sec-Fetch-User": "?1",
        "DNT": "1", # Do Not Track
    }
    
    if target_url:
        parsed = urlparse(target_url)
        headers["Host"] = parsed.netloc
        # Don't set referer as the target site itself unless we are deep-linking
        # A search engine referer mimics direct user land from a search result
        headers["Referer"] = random.choice(REFERERS)
        
    # Standard Chrome/Edge user-agent client hints if we picked chrome
    if "Chrome" in ua:
        headers["sec-ch-ua"] = '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"'
        headers["sec-ch-ua-mobile"] = "?0"
        headers["sec-ch-ua-platform"] = '"Windows"' if "Windows" in ua else '"macOS"'
        
    return headers

def random_delay(min_sec: float = 1.0, max_sec: float = 5.0):
    """
    Suspends execution for a randomized duration to mimic human reading and scrolling speeds.
    Uses uniform distribution for request timing randomization.
    """
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)

if __name__ == "__main__":
    print("Testing Stealth Headers:")
    headers = get_random_headers("https://example.com/products")
    for k, v in headers.items():
        print(f"  {k}: {v}")
    
    print("\nSimulating random human delay (1-3 seconds)...")
    start = time.time()
    random_delay(1.0, 3.0)
    print(f"Delayed for {time.time() - start:.2f} seconds.")
