import base64
import logging
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("CaptchaSolver")

class CaptchaSolver:
    def __init__(self, api_key: str = None, service: str = "2captcha"):
        """
        Initialize CaptchaSolver.
        Reads API key from 2CAPTCHA_API_KEY environment variable if not passed.
        If no API key is provided, the solver runs in Mock/Sandbox mode.
        """
        self.api_key = api_key or os.getenv("TWOCAPTCHA_API_KEY")
        self.service = service.lower()
        self.balance: float = 0.0
        self.mock_mode = not self.api_key
        
        if self.mock_mode:
            logger.info("No API key found for 2Captcha. Running in MOCK / SANDBOX mode.")
        else:
            logger.info(f"Initialized CAPTCHA Solver using {self.service}.")
            self.check_balance()

    def check_balance(self) -> float:
        """Retrieves and caches the current account balance."""
        if self.mock_mode:
            self.balance = 100.0
            return self.balance
            
        try:
            if self.service == "2captcha":
                url = f"https://2captcha.com/res.php?key={self.api_key}&action=getbalance&json=1"
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    res_data = response.json()
                    if res_data.get("status") == 1:
                        self.balance = float(res_data.get("request"))
                        logger.info(f"2Captcha Balance: ${self.balance:.4f}")
                        return self.balance
            # Add other services if necessary
        except Exception as e:
            logger.error(f"Error checking {self.service} balance: {e}")
        return 0.0

    def solve_recaptcha_v2(self, site_key: str, page_url: str, timeout: int = 120) -> str:
        """
        Submits and polls reCAPTCHA v2 solution from 2Captcha.
        :param site_key: The Google sitekey value from the target HTML.
        :param page_url: The URL where the CAPTCHA is encountered.
        :param timeout: Maximum wait time in seconds.
        :return: Decoded captcha token response string.
        """
        if self.mock_mode:
            logger.info("[Mock Mode] Simulating reCAPTCHA v2 solving pipeline...")
            time.sleep(3.0)
            mock_token = "MOCK_TOKEN_" + os.urandom(16).hex()
            logger.info(f"[Mock Mode] Return solved token: {mock_token[:20]}...")
            return mock_token

        # Submit task
        submit_url = "https://2captcha.com/in.php"
        payload = {
            "key": self.api_key,
            "method": "userrecaptcha",
            "googlekey": site_key,
            "pageurl": page_url,
            "json": 1
        }
        
        try:
            logger.info("Submitting reCAPTCHA v2 request to 2Captcha...")
            resp = requests.post(submit_url, data=payload, timeout=10)
            if resp.status_code != 200:
                raise Exception(f"Failed to connect to 2Captcha. Status code: {resp.status_code}")
                
            result = resp.json()
            if result.get("status") != 1:
                raise Exception(f"2Captcha submission failed: {result.get('request')}")
                
            task_id = result.get("request")
            logger.info(f"CAPTCHA submitted successfully. Task ID: {task_id}. Waiting for solution...")
            
            # Poll for solution
            poll_url = f"https://2captcha.com/res.php?key={self.api_key}&action=get&id={task_id}&json=1"
            start_time = time.time()
            
            # reCAPTCHA usually takes at least 15-20 seconds to solve. Wait 15s initially.
            time.sleep(15)
            
            while time.time() - start_time < timeout:
                logger.info("Polling 2Captcha for solution...")
                poll_resp = requests.get(poll_url, timeout=10)
                if poll_resp.status_code == 200:
                    poll_data = poll_resp.json()
                    status = poll_data.get("status")
                    req_val = poll_data.get("request")
                    
                    if status == 1:
                        logger.info("CAPTCHA solved successfully!")
                        # Refresh balance
                        self.check_balance()
                        return req_val
                    elif req_val == "CAPCHA_NOT_READY":
                        logger.info("CAPTCHA not ready yet. Retrying in 5 seconds...")
                        time.sleep(5)
                    else:
                        raise Exception(f"2Captcha solver error: {req_val}")
                else:
                    logger.warning(f"Connection issue while polling. Code: {poll_resp.status_code}. Retrying in 5 seconds...")
                    time.sleep(5)
                    
            raise TimeoutError("CAPTCHA solving request timed out.")
            
        except Exception as e:
            logger.error(f"CAPTCHA solving error: {e}")
            raise

    def solve_image_captcha(self, image_bytes: bytes, timeout: int = 60) -> str:
        """
        Solves a traditional image CAPTCHA by sending it to 2Captcha.
        :param image_bytes: The raw bytes of the CAPTCHA image.
        :param timeout: Maximum wait time in seconds.
        :return: String code text from the image.
        """
        if self.mock_mode:
            logger.info("[Mock Mode] Simulating image CAPTCHA solving pipeline...")
            time.sleep(2.0)
            mock_text = "MOCK123"
            logger.info(f"[Mock Mode] Return solved text: {mock_text}")
            return mock_text

        # Base64 encode image
        b64_image = base64.b64encode(image_bytes).decode("utf-8")
        
        submit_url = "https://2captcha.com/in.php"
        payload = {
            "key": self.api_key,
            "method": "base64",
            "body": b64_image,
            "json": 1
        }
        
        try:
            logger.info("Submitting Image CAPTCHA to 2Captcha...")
            resp = requests.post(submit_url, data=payload, timeout=10)
            if resp.status_code != 200:
                raise Exception(f"Failed to submit to 2Captcha. Status code: {resp.status_code}")
                
            result = resp.json()
            if result.get("status") != 1:
                raise Exception(f"Image submission failed: {result.get('request')}")
                
            task_id = result.get("request")
            logger.info(f"Image CAPTCHA submitted. Task ID: {task_id}. Polling for solution...")
            
            poll_url = f"https://2captcha.com/res.php?key={self.api_key}&action=get&id={task_id}&json=1"
            start_time = time.time()
            time.sleep(5) # Image captchas are faster
            
            while time.time() - start_time < timeout:
                poll_resp = requests.get(poll_url, timeout=10)
                if poll_resp.status_code == 200:
                    poll_data = poll_resp.json()
                    status = poll_data.get("status")
                    req_val = poll_data.get("request")
                    
                    if status == 1:
                        logger.info(f"Image CAPTCHA solved: {req_val}")
                        self.check_balance()
                        return req_val
                    elif req_val == "CAPCHA_NOT_READY":
                        logger.info("CAPTCHA not ready yet. Retrying in 3 seconds...")
                        time.sleep(3)
                    else:
                        raise Exception(f"2Captcha solver error: {req_val}")
                else:
                    time.sleep(3)
                    
            raise TimeoutError("Image CAPTCHA solving timed out.")
            
        except Exception as e:
            logger.error(f"Image CAPTCHA solving error: {e}")
            raise

if __name__ == "__main__":
    print("Testing CaptchaSolver in Mock Mode:")
    solver = CaptchaSolver() # No key, will default to mock
    print(f"Mock Solver Balance: ${solver.balance}")
    
    # Simulate a reCAPTCHA v2 solve
    token = solver.solve_recaptcha_v2(
        site_key="6LeOeSkUAAAAAAsj5cuK1yRSLnn37g3yCoK1a41e",
        page_url="https://example.com/login"
    )
    print(f"Mock Solved reCAPTCHA Token: {token}")
    
    # Simulate image captcha solve
    img_text = solver.solve_image_captcha(b"dummy_image_data_here")
    print(f"Mock Solved Image Text: {img_text}")
