import argparse
import time
import random
import re
import pandas as pd
from urllib.parse import quote
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import selenium

SELENIUM_VERSION = selenium.__version__
IS_SELENIUM_4 = SELENIUM_VERSION.startswith('4.')

# =============================================
# [SAME FILTER & EXTRACTION FUNCTIONS - UNCHANGED]
# =============================================
def is_real_address(text: str) -> bool:
    if not text or len(text) < 40 or len(text) > 300:
        return False

    text_lower = text.lower().strip()
    junk_patterns = [
        r'ip address[:\s]', r'read more', r'headquarters address', r'fonts?', r'studio in fonts',
        r'add to cart', r'type designer', r'by lettertype', r'privately held', r'employees at',
        r'founded:', r'specialties', r'linkedin|facebook|twitter', r'type:', r'locations primary',
        r'^\d+:\w+:', r'^[a-f0-9:]+$', r'@\w+\.\w+', r'^http|^www\.', r'^\d{10,}', r'^[A-Z]{3}\s+\d+',
        r'placeholder',
    ]

    for pattern in junk_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return False

    has_street_number = bool(re.search(r'\b\d{1,5}\b', text))
    has_street = any(word in text_lower for word in [
        'street', 'st', 'road', 'rd', 'avenue', 'ave', 'drive', 'dr', 'lane', 'ln', 
        'boulevard', 'blvd', 'way', 'place', 'pl', 'court', 'ct', 'plaza', 'square',
        'paseo', 'calle', 'rue', 'avenida', 'strasse', 'str'
    ])

    has_postal = bool(re.search(r'\b\d{5}(-\d{4})?\b|\b[A-Z]\d[A-Z]\s?\d[A-Z]\d\b|\b\d{4,6}\b', text))
    has_location = bool(re.search(r'\b[A-Z][a-z]+,\s*[A-Z]{2}\b', text))
    countries = ['usa', 'united states', 'uk', 'united kingdom', 'spain', 'mexico', 'germany', 
                'france', 'italy', 'japan', 'australia', 'canada', 'china', 'india', 'brazil']
    has_country = any(c in text_lower for c in countries)

    if not (has_street_number and has_street):
        return False
    if not (has_postal or has_location or has_country):
        return False
    return True

def extract_real_address(text: str) -> str | None:
    if not text:
        return None

    candidates = []
    ADDRESS_PATTERNS = [
        r'(\d{1,5}\s+[A-Za-z\s,]+(?:Street|St|Road|Rd|Avenue|Ave|Drive|Dr|Lane|Ln|Boulevard|Blvd|Way|Place|Pl|Court|Ct|Plaza|Square|Paseo|Calle|Rue|Avenida|Strasse)\.?(?:,?\s*[A-Za-z\s,]+)?(?:,\s*[A-Z]{2})?\s*\d{4,6}?)',
        r'(?:Address|Location|HQ|Headquarters|Office|Campus)[:\s]+(.{30,200}?)',
        r'(\d{1,5}[,\s]+[A-Za-z\s]+(?:St|Rd|Ave|Dr|Ln|Blvd|Way|Plaza|Square)[^,\n]*?,\s*[A-Za-z\s]+(?:,\s*[A-Z]{2})?\s*\d{4,6}?)',
    ]

    for pattern in ADDRESS_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
        candidates.extend(matches)

    lines = [re.sub(r'\s+', ' ', line.strip()) for line in text.split('\n') if line.strip()]
    for line in lines:
        if len(line) < 30 or not re.search(r'\d', line):
            continue
        line = re.split(r'(?:Read more|\.\.\.|employees\.|Type:|Founded:)', line, maxsplit=1)[0].strip()
        if len(line) >= 40:
            candidates.append(line)

    seen = set()
    for candidate in candidates:
        cleaned = re.sub(r'\s+', ' ', candidate.strip())
        if cleaned in seen or len(cleaned) < 40:
            continue
        seen.add(cleaned)
        if is_real_address(cleaned):
            return cleaned[:200]
    return None

# =============================================
# [SAME DRIVER - UNCHANGED]
# =============================================
def create_perfect_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("--log-level=3")

    try:
        if IS_SELENIUM_4:
            from selenium.webdriver.chrome.service import Service
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
        else:
            driver = webdriver.Chrome(executable_path=ChromeDriverManager().install(), options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver
    except:
        return None

# =============================================
# IMPROVED: SHOW SOURCE LOCATION
# =============================================
def find_official_name(company: str, driver) -> tuple[str, str]:
    """Return (official_name, source)"""
    print(f"  📋 [STEP 1] Finding official name for: {company}")
    
    legal_name_queries = [
        ('Legal/DBA search', f'"{company}" legal name OR official name OR registered name'),
        ('Corporate name', f'"{company}" corporate name OR DBA OR doing business as'),
        ('Registry search', f'"{company}" legal entity name site:opencorporates.com OR site:companieshouse.gov.uk'),
    ]
    
    for source, query in legal_name_queries:
        try:
            print(f"     🔍 {source}: {query[:60]}...")
            driver.get(f"https://www.google.com/search?q={quote(query)}")
            time.sleep(3)
            
            try:
                WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Accept') or contains(.,'I agree')]"))
                ).click()
            except:
                pass
            
            time.sleep(8)
            driver.execute_script("window.scrollTo(0, 800);")
            time.sleep(3)
            
            full_text = driver.find_element(By.TAG_NAME, "body").text
            
            name_patterns = [
                r'(?:Legal name|Official name|Registered as|DBA|Doing business as)[:\s]*([A-Z][A-Za-z\s&.,]+?)(?=\n|$)',
                r'Company name[:\s]*([A-Z][A-Za-z\s&.,]{20,})',
                r'([A-Z][A-Za-z\s&.,]+?)(?:Inc|LLC|Corp|Limited|GmbH|SA|AG)(?=\s*[A-Z]|\.|$)',
            ]
            
            for pattern in name_patterns:
                matches = re.findall(pattern, full_text, re.IGNORECASE)
                for match in matches:
                    candidate = re.sub(r'\s+', ' ', match.strip())
                    if len(candidate) > 15 and len(candidate) < 100 and company.lower() in candidate.lower():
                        print(f"  ✅ [OFFICIAL NAME] {candidate} ← {source}")
                        return candidate, f"Legal search ({source})"
            
        except Exception as e:
            print(f"     ⚠️ {source} failed")
            continue
    
    print(f"  ℹ️ [NO LEGAL NAME] Using original: {company}")
    return company, "Original name"

def get_company_address(company: str):
    print(f"🔍 [MAIN] 2-STEP search: {company}")
    driver = None
    source_info = ""

    try:
        driver = create_perfect_driver()
        if not driver:
            return None, "Driver failed"

        # STEP 1: Find official legal name
        official_name, name_source = find_official_name(company, driver)
        source_info = f"Name: {name_source}"
        print(f"  🏢 [USING] '{official_name}'")

        # STEP 2: Address search with source tracking
        address_queries = [
            ('HQ Address', f'"{official_name}" headquarters address'),
            ('Corporate Office', f'"{official_name}" corporate office address'),
            ('HQ Location', f'"{official_name}" HQ location exact'),
            ('Registered Office', f'"{official_name}" registered office address'),
            ('Head Office', f'"{official_name}" head office address'),
        ]

        for query_source, query in address_queries:
            print(f"  📍 [STEP 2.{len(source_info)}] {query_source}: {query[:50]}...")
            driver.get(f"https://www.google.com/search?q={quote(query)}")
            time.sleep(3)

            try:
                WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(.,'Accept') or contains(.,'I agree')]"))
                ).click()
            except:
                pass

            print(f"     ⏳ Scanning...")
            time.sleep(20)
            driver.execute_script("window.scrollTo(0, 1200);")
            time.sleep(4)

            full_text = driver.find_element(By.TAG_NAME, "body").text
            address = extract_real_address(full_text)

            if address:
                print(f"  🎯 [ADDRESS FOUND!] {address}")
                print(f"  📍 [SOURCE TRACE] {query_source} → '{official_name}' → {name_source}")
                return address, f"{query_source} | {name_source}"
        
        # Wikipedia fallback
        print(f"  🌐 [FALLBACK] Wikipedia: {official_name}")
        try:
            wiki_query = official_name.replace(' ', '_')
            driver.get(f"https://en.wikipedia.org/wiki/{quote(wiki_query)}")
            time.sleep(10)
            wiki_text = driver.find_element(By.TAG_NAME, "body").text
            wiki_addr = extract_real_address(wiki_text)
            if wiki_addr:
                print(f"  🎯 [WIKI HIT!] {wiki_addr}")
                return wiki_addr, f"Wikipedia | {name_source}"
        except:
            pass

        # Final fallback
        print(f"  🔄 [FINAL] Original name fallback")
        driver.get(f"https://www.google.com/search?q={quote(f'\"{company}\" headquarters address')}")
        time.sleep(20)
        full_text = driver.find_element(By.TAG_NAME, "body").text
        fallback_addr = extract_real_address(full_text)
        if fallback_addr:
            print(f"  ✅ [FALLBACK HIT!] {fallback_addr}")
            return fallback_addr, f"Fallback | Original name"

        return None, "No address found"

    except Exception as e:
        print(f" ⚠️ [ERROR] {e}")
        return None, f"Error: {str(e)}"
    finally:
        if driver:
            driver.quit()

def main():
    parser = argparse.ArgumentParser(description='🧠 2-STEP PINPOINT Address Extractor')
    parser.add_argument('--company', type=str)
    parser.add_argument('--csv', type=str)
    parser.add_argument('--output', default='pinpoint_addresses.csv')
    args = parser.parse_args()

    if args.company:
        companies = [args.company.strip()]
    elif args.csv:
        df = pd.read_csv(args.csv)
        companies = df.iloc[:, 0].dropna().astype(str).str.strip().tolist()
    else:
        print("❌ Use --company or --csv")
        return

    print(f"🧠 2-STEP PINPOINT w/ SOURCE TRACKING - {len(companies)} companies")
    print("=" * 80)

    results = []
    for i, company in enumerate(companies, 1):
        print(f"\n{'='*80}")
        print(f"[{i}/{len(companies)}] 🏢 {company}")
        print(f"{'='*80}")
        
        address, source = get_company_address(company)
        
        status = "✅ VALID" if address else "❌ NOT FOUND"
        print(f"\n📊 [RESULT] {status}")
        print(f"🏢 Company: {company}")
        print(f"📍 Address: {address or 'None'}")
        print(f"🔗 Source: {source}")
        print("-" * 80)

        result = {
            'company': company,
            'address': address or 'Not found',
            'source': source,
            'is_valid': bool(address)
        }
        results.append(result)

        pd.DataFrame(results).to_csv(args.output, index=False)

        if i < len(companies):
            wait = random.randint(30, 45)
            print(f"⏳ Next in {wait}s...")
            time.sleep(wait)

    found = sum(1 for r in results if r['is_valid'])
    print(f"\n🎉 SUMMARY: {found}/{len(results)} VALID ({found/len(results)*100:.1f}%)")
    print("📄 Results saved to:", args.output)

if __name__ == "__main__":
    main()