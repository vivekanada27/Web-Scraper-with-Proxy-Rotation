# Web Scraper with Proxy Rotation & CAPTCHA Solver

A robust, enterprise-grade web scraping framework designed in Python. This system incorporates advanced evasion mechanics, proxy rotation, header rotation, request timing randomization, automated CAPTCHA solving integration, and reliable error recovery with exponential backoff.

## 🚀 Key Features

- **Proxy Management System:** Sources, validates, measures latency, calculates success rates, and rotates proxies dynamically. Auto-blacklists proxies that fail repeatedly.
- **Stealth Optimization:** Generates modern browser-like header footprints, rotates user-agents, and enforces randomized, human-like request delays.
- **CAPTCHA Solving Integration:** Automatically detects reCAPTCHA v2 and image-based CAPTCHAs. Integrates with the 2Captcha API for background solving. Includes a sandboxed Mock Mode for testing without incurring costs.
- **Resilience Engineering:** Custom retry loops reacting dynamically to HTTP errors (e.g., 403 blocks, 429 rate limits, 503 server issues) using exponential backoff with random jitter.
- **Structured Data Export:** Cleans and validates scraped items before exporting them to JSON and CSV formats.

---

## 🛠️ Architecture Design

```mermaid
graph TD
    A[main.py] --> B[StealthScraper]
    B --> C[ProxyManager]
    B --> D[Stealth Module]
    B --> E[CaptchaSolver]
    B --> F[BeautifulSoup Parser]
    F --> G[Exporter]
    G --> H[(JSON / CSV)]
```

- **`proxy_manager.py`:** Manages the proxy list, validates proxies in parallel using thread pools, and selects the best active proxy.
- **`stealth.py`:** Generates modern HTTP headers and enforces delay timing.
- **`captcha_solver.py`:** Wraps the 2Captcha API with submissions, polling loops, timeout limits, and balance checking.
- **`scraper.py`:** Orchestrates request session lifecycle, cookie isolation, retries, and CAPTCHA interception.
- **`exporter.py`:** Standardizes data schemas, sanitizes text fields, and writes to files.

---

## 📦 Getting Started

### 1. Installation
Clone or navigate to the repository directory and install the dependencies:

```bash
# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration
To use real proxies or 2Captcha solving, create a `.env` file in the root directory:

```env
# 2Captcha API Key (Leave blank to use Mock/Sandbox Mode for testing)
TWOCAPTCHA_API_KEY=your_actual_2captcha_api_key_here
```

### 3. Execution
Run the runner file to execute both a **CAPTCHA solving simulation** and a **live books scraping demo** (targeting a safe scraping sandbox):

```bash
python main.py
```

Check the `output/` directory for generated `books.json` and `books.csv`.

---

## 📤 How to Upload this Project to GitHub

### Option A: Uploading via the GitHub Website (No CLI Needed)
If you prefer using the browser:
1. Open your browser and go to [GitHub](https://github.com).
2. Log in and click the green **New** button to create a new repository.
3. Name your repository (e.g., `web-scraper-proxy-rotation`) and click **Create repository** (do **not** initialize with a README, `.gitignore`, or license).
4. On the setup page, click the link that says "**uploading an existing file**".
5. Drag and drop all the files from this `task 3` folder (e.g., `main.py`, `scraper.py`, `README.md`, etc.) into the upload area.
6. Click **Commit changes** to publish them.

### Option B: Uploading via Git Command Line (Recommended)
Open a terminal in this folder and run:

```bash
# Initialize git repository
git init

# Add all files
git add .

# Create first commit
git commit -m "Initial commit: Web scraper with proxy rotation, stealth, and captcha solving"

# Rename branch to main
git branch -M main

# Link to your remote GitHub repo
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Push files
git push -u origin main
```

---

## ⚖️ Legal & Ethical Scraping Guidelines

When building or running scraping tools, always adhere to the following principles:
- **Robots.txt:** Always check and respect target websites' `robots.txt` instructions.
- **Rate-Limiting:** Do not overload target servers. Implement sensible delay periods between requests.
- **Terms of Service:** Understand the terms of service of the site you are accessing.
- **User Agent Identification:** Use contact information in User-Agents where appropriate if scraping public websites at scale, allowing operators to contact you if issues arise.
- **Intellectual Property:** Only scrape public, non-copyrighted data or data permitted for extraction.
