import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ProxyManager")

class Proxy:
    def __init__(self, address: str, protocol: str = "http"):
        # Format address properly (e.g., ensuring protocol is prefixed)
        if "://" not in address:
            self.address = f"{protocol}://{address}"
        else:
            self.address = address
            protocol = address.split("://")[0]
            
        self.protocol = protocol
        self.latency: float = 0.0
        self.success_count: int = 0
        self.failure_count: int = 0
        self.consecutive_failures: int = 0
        self.anonymity: str = "unknown"
        self.is_active: bool = True
        self.last_used: float = 0.0

    @property
    def total_requests(self) -> int:
        return self.success_count + self.failure_count

    @property
    def success_rate(self) -> float:
        total = self.total_requests
        return (self.success_count / total) if total > 0 else 0.0

    def record_success(self, latency: float):
        self.success_count += 1
        self.consecutive_failures = 0
        # Rolling average latency
        if self.latency == 0.0:
            self.latency = latency
        else:
            self.latency = (self.latency * 0.7) + (latency * 0.3)
        self.last_used = time.time()

    def record_failure(self):
        self.failure_count += 1
        self.consecutive_failures += 1
        self.last_used = time.time()
        if self.consecutive_failures >= 3:
            self.is_active = False
            logger.info(f"Blacklisting proxy {self.address} due to {self.consecutive_failures} consecutive failures.")

    def __str__(self):
        return f"{self.address} [Success: {self.success_count}/{self.total_requests}, Latency: {self.latency:.2f}s, Active: {self.is_active}]"


class ProxyManager:
    def __init__(self, initial_proxies: Optional[List[str]] = None, test_url: str = "https://httpbin.org/ip", max_test_workers: int = 10):
        self.proxies: List[Proxy] = []
        self.test_url = test_url
        self.max_test_workers = max_test_workers
        
        if initial_proxies:
            for p in initial_proxies:
                self.add_proxy(p)
        else:
            logger.info("No initial proxies provided. Sourcing free proxies...")
            self.source_free_proxies()

    def add_proxy(self, address: str, protocol: str = "http"):
        if not any(p.address == address for p in self.proxies):
            self.proxies.append(Proxy(address, protocol))

    def source_free_proxies(self):
        """Source free proxies from public API lists."""
        sources = [
            "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=all",
            "https://www.proxy-list.download/api/v1/get?type=http",
            "https://www.proxy-list.download/api/v1/get?type=https"
        ]
        
        for url in sources:
            try:
                logger.info(f"Fetching proxies from {url}...")
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    lines = response.text.strip().split("\n")
                    added_count = 0
                    for line in lines:
                        ip_port = line.strip()
                        if ip_port and ":" in ip_port:
                            # Verify format (simple basic test)
                            parts = ip_port.split(":")
                            if len(parts) == 2 and parts[1].isdigit():
                                self.add_proxy(ip_port)
                                added_count += 1
                    logger.info(f"Retrieved {added_count} proxies from source.")
            except Exception as e:
                logger.warning(f"Failed to source proxies from {url}: {e}")
        
        # If still empty, add a default fallback local/mock proxy or log warning
        if not self.proxies:
            logger.warning("Failed to source any free proxies. Proxy pool is empty.")

    def test_proxy(self, proxy: Proxy) -> bool:
        """Test a proxy's latency, anonymity level, and health."""
        proxies = {
            "http": proxy.address,
            "https": proxy.address
        }
        start_time = time.time()
        try:
            # We use a short timeout for health check
            response = requests.get(
                self.test_url,
                proxies=proxies,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                timeout=5
            )
            if response.status_code == 200:
                latency = time.time() - start_time
                proxy.record_success(latency)
                
                # Check anonymity level (if httpbin.org is used, we can inspect headers)
                try:
                    data = response.json()
                    origin = data.get("origin", "")
                    # If origin doesn't contain user's real IP, it's anonymous.
                    # We can mark as high anonymity if 'via' or 'x-forwarded-for' is absent.
                    headers = data.get("headers", {})
                    if "Via" not in headers and "X-Forwarded-For" not in headers:
                        proxy.anonymity = "elite"
                    else:
                        proxy.anonymity = "anonymous"
                except Exception:
                    proxy.anonymity = "transparent"
                    
                return True
            else:
                proxy.record_failure()
                return False
        except Exception:
            proxy.record_failure()
            return False

    def validate_pool(self):
        """Validate all loaded proxies in parallel and filter inactive ones."""
        logger.info(f"Validating {len(self.proxies)} proxies in pool...")
        active_before = sum(1 for p in self.proxies if p.is_active)
        
        with ThreadPoolExecutor(max_workers=self.max_test_workers) as executor:
            futures = {executor.submit(self.test_proxy, p): p for p in self.proxies}
            for future in as_completed(futures):
                p = futures[future]
                # Results are updated inline in the Proxy object

        active_after = sum(1 for p in self.proxies if p.is_active)
        logger.info(f"Proxy pool validation completed. Active proxies: {active_after}/{len(self.proxies)} (was {active_before})")

    def get_proxy(self, strategy: str = "best") -> Optional[Proxy]:
        """
        Get an active proxy from the pool using the specified strategy.
        Strategies:
            - 'best': Lowest latency and highest success rate.
            - 'random': Random choice among active proxies.
            - 'round_robin': Rotate through active proxies sequentially.
        """
        active_proxies = [p for p in self.proxies if p.is_active]
        if not active_proxies:
            logger.warning("No active proxies available. Trying to source new ones.")
            self.source_free_proxies()
            active_proxies = [p for p in self.proxies if p.is_active]
            if not active_proxies:
                return None

        if strategy == "random":
            return random.choice(active_proxies)
        
        elif strategy == "best":
            # Sort by success rate desc, latency asc
            # Fallback for division by zero or 0 requests
            def sort_key(p: Proxy):
                # High success rate (default 1.0 if untested), low latency (default 10.0 if untested)
                sr = p.success_rate if p.total_requests > 0 else 0.5
                lat = p.latency if p.latency > 0 else 5.0
                return (-sr, lat)
            
            sorted_proxies = sorted(active_proxies, key=sort_key)
            return sorted_proxies[0]
            
        else:  # Round robin or default rotation based on last_used
            # Pick the proxy that was used longest ago
            sorted_proxies = sorted(active_proxies, key=lambda p: p.last_used)
            return sorted_proxies[0]

    def report_status(self):
        """Log stats of current proxy pool."""
        active_proxies = [p for p in self.proxies if p.is_active]
        logger.info(f"--- Proxy Pool Report ---")
        logger.info(f"Total Proxies: {len(self.proxies)} | Active: {len(active_proxies)}")
        if active_proxies:
            avg_latency = sum(p.latency for p in active_proxies) / len(active_proxies)
            logger.info(f"Average Active Proxy Latency: {avg_latency:.2f}s")
            for i, p in enumerate(sorted(active_proxies, key=lambda x: x.latency)[:5]):
                logger.info(f" Top {i+1} Proxy: {p}")
        logger.info(f"-------------------------")

if __name__ == "__main__":
    # Test execution
    print("Testing ProxyManager Sourcing and Validation...")
    pm = ProxyManager(max_test_workers=10)
    print(f"Loaded {len(pm.proxies)} proxies.")
    # Test top 5 proxies for validation
    pm.proxies = pm.proxies[:15]  # Limit to 15 for faster run during test
    pm.validate_pool()
    pm.report_status()
    best_proxy = pm.get_proxy(strategy="best")
    print(f"Recommended Proxy: {best_proxy}")
