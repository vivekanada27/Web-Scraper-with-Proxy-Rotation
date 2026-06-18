import logging
import re
import random
import time
from typing import Dict, Any, Optional, Callable
import requests
from bs4 import BeautifulSoup
from proxy_manager import ProxyManager, Proxy
from stealth import get_random_headers, random_delay
from captcha_solver import CaptchaSolver

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("StealthScraper")

class StealthScraper:
    def __init__(
        self,
        proxy_manager: Optional[ProxyManager] = None,
        captcha_solver: Optional[CaptchaSolver] = None,
        max_retries: int = 5,
        base_backoff_sec: float = 2.0,
        rotate_session_on_proxy_change: bool = True
    ):
        """
        StealthScraper coordinates proxy rotation, header injection, CAPTCHA handling, and resilient retries.
        :param proxy_manager: An instance of ProxyManager. If None, requests will be sent without proxies.
        :param captcha_solver: An instance of CaptchaSolver. If None, CAPTCHAs will be flagged but not solved.
        :param max_retries: Maximum attempts to request a page before raising an exception.
        :param base_backoff_sec: Base delay for exponential backoff.
        :param rotate_session_on_proxy_change: If True, refreshes the requests.Session object on proxy change
                                                to prevent session tracking cross-talk.
        """
        self.proxy_manager = proxy_manager or ProxyManager(initial_proxies=[])
        self.captcha_solver = captcha_solver or CaptchaSolver()
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec
        self.rotate_session_on_proxy_change = rotate_session_on_proxy_change
        
        self.session = requests.Session()
        self.current_proxy: Optional[Proxy] = None
        self._init_new_session()

    def _init_new_session(self):
        """Initializes or resets the requests.Session, applying a fresh proxy and headers."""
        if self.rotate_session_on_proxy_change:
            self.session.close()
            self.session = requests.Session()
            
        # Get proxy
        self.current_proxy = self.proxy_manager.get_proxy(strategy="round_robin")
        if self.current_proxy:
            logger.info(f"Using proxy: {self.current_proxy.address}")
            self.session.proxies = {
                "http": self.current_proxy.address,
                "https": self.current_proxy.address,
            }
        else:
            logger.info("No active proxies available. Scraping using local IP connection.")
            self.session.proxies = {}

    def _detect_captcha(self, html_content: str) -> bool:
        """Inspects HTML content to detect the presence of CAPTCHAs or Cloudflare challenges."""
        lowercased = html_content.lower()
        captcha_signals = [
            "g-recaptcha",
            "recaptcha",
            "h-captcha",
            "hcaptcha",
            "captcha-delivery",
            "cf-challenge",
            "solve a challenge",
            "distil-captcha",
            "please verify you are a human"
        ]
        return any(signal in lowercased for signal in captcha_signals)

    def _extract_recaptcha_sitekey(self, html_content: str) -> Optional[str]:
        """Attempts to extract reCAPTCHA v2 sitekey from HTML using BeautifulSoup and RegEx."""
        soup = BeautifulSoup(html_content, "lxml")
        
        # Method 1: Look for g-recaptcha class
        recaptcha_div = soup.find(class_="g-recaptcha")
        if recaptcha_div and recaptcha_div.has_attr("data-sitekey"):
            return recaptcha_div["data-sitekey"]
            
        # Method 2: Look for script-based sitekey via regex
        match = re.search(r"sitekey\s*:\s*['\"]([a-zA-Z0-9_-]+)['\"]", html_content)
        if match:
            return match.group(1)
            
        return None

    def _handle_captcha_challenge(self, url: str, html_content: str) -> Optional[requests.Response]:
        """Runs the CAPTCHA detection and solving pipeline."""
        if not self._detect_captcha(html_content):
            return None
            
        logger.warning(f"CAPTCHA detected at {url}!")
        site_key = self._extract_recaptcha_sitekey(html_content)
        
        if site_key:
            logger.info(f"Extracted reCAPTCHA Site Key: {site_key}")
            try:
                # Resolve CAPTCHA
                solution_token = self.captcha_solver.solve_recaptcha_v2(site_key=site_key, page_url=url)
                
                # Formulate CAPTCHA submission payload (standard POST submission pattern)
                # Note: Real websites might submit it via query parameter or a custom form.
                # Here we simulate submitting it back to the same URL or the login form.
                logger.info("Resubmitting request with solved CAPTCHA token...")
                
                headers = get_random_headers(url)
                payload = {
                    "g-recaptcha-response": solution_token
                }
                
                # Attempt to resubmit request
                response = self.session.post(url, data=payload, headers=headers, timeout=15)
                return response
            except Exception as e:
                logger.error(f"Failed to solve and resubmit CAPTCHA: {e}")
        else:
            logger.warning("Could not extract CAPTCHA sitekey/details. Manual verification may be required.")
            
        return None

    def get(self, url: str, **kwargs) -> requests.Response:
        """
        Sends a GET request, rotating proxies, headers, handling retries,
        exponential backoff, and CAPTCHA detection/resolution.
        """
        retries = 0
        
        while retries < self.max_retries:
            # 1. Random delay to mimic human behavior
            random_delay(1.0, 3.0)
            
            # 2. Inject fresh headers
            headers = get_random_headers(url)
            # Update request headers but preserve custom ones if passed
            req_headers = {**headers, **kwargs.get("headers", {})}
            kwargs["headers"] = req_headers
            kwargs["timeout"] = kwargs.get("timeout", 10)
            
            start_time = time.time()
            try:
                logger.info(f"Fetching URL: {url} (Attempt {retries+1}/{self.max_retries})")
                response = self.session.get(url, **kwargs)
                latency = time.time() - start_time
                
                # Record success on the current proxy
                if self.current_proxy:
                    self.current_proxy.record_success(latency)
                
                # Check for rate limiting / server errors
                if response.status_code == 429:
                    logger.warning(f"Rate limited (429) on {url}.")
                    self._handle_failure(response.status_code, retries)
                    retries += 1
                    continue
                elif response.status_code == 403:
                    logger.warning(f"Forbidden (403) on {url}. Proxy might be blocked.")
                    self._handle_failure(response.status_code, retries)
                    retries += 1
                    continue
                elif response.status_code in [500, 502, 503, 504]:
                    logger.warning(f"Server Error ({response.status_code}) on {url}.")
                    self._handle_failure(response.status_code, retries)
                    retries += 1
                    continue
                
                # 3. Check for CAPTCHA
                captcha_res = self._handle_captcha_challenge(url, response.text)
                if captcha_res is not None:
                    # Check if the CAPTCHA resubmission succeeded
                    if captcha_res.status_code == 200 and not self._detect_captcha(captcha_res.text):
                        logger.info("Successfully bypassed CAPTCHA challenge.")
                        return captcha_res
                    else:
                        logger.warning("Resubmitted request was still rejected or CAPTCHA reappeared.")
                        self._handle_failure(403, retries)
                        retries += 1
                        continue
                
                # Success
                response.raise_for_status()
                return response
                
            except requests.RequestException as e:
                logger.warning(f"Request exception on {url}: {e}")
                self._handle_failure(None, retries)
                retries += 1
                
        raise requests.RequestException(f"Failed to fetch {url} after {self.max_retries} attempts.")

    def _handle_failure(self, status_code: Optional[int], attempt: int):
        """Handles a failed request by recording failure, blacklisting if necessary, and sleeping with backoff."""
        if self.current_proxy:
            self.current_proxy.record_failure()
            
        # Calculate exponential backoff: base * 2^attempt + jitter
        jitter = random.uniform(0.5, 1.5)
        sleep_duration = (self.base_backoff_sec * (2 ** attempt)) * jitter
        
        # If rate limited, force a longer cooldown
        if status_code == 429:
            sleep_duration = max(sleep_duration, 10.0 + random.uniform(1.0, 5.0))
            
        logger.info(f"Cooldown active: Sleeping for {sleep_duration:.2f} seconds before retry.")
        time.sleep(sleep_duration)
        
        # Rotate proxy/session for the next attempt
        self._init_new_session()


if __name__ == "__main__":
    print("Testing StealthScraper with local connections (Mocking ProxyManager)...")
    # Initialize without real proxies for a fast local endpoint test
    pm = ProxyManager(initial_proxies=[])
    scraper = StealthScraper(proxy_manager=pm)
    
    # Try requesting a public info site (httpbin)
    try:
        res = scraper.get("https://httpbin.org/get")
        print(f"Fetch Successful! Status Code: {res.status_code}")
        print("Response Head:")
        print(res.text[:300])
    except Exception as e:
        print(f"Fetch failed: {e}")
