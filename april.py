import sys
from curl_cffi import requests
from bs4 import BeautifulSoup
import re

def scrape_wikipedia(topic):
    # Sanitize topic
    clean_topic = topic.strip().replace(' ', '_')
    url = f"https://en.wikipedia.org/wiki/{clean_topic}"
    
    print(f"\n[TITAN] Scanning: {url}...")
    
    try:
        # 'chrome120' impersonation mimics a real browser handshake
        resp = requests.get(url, impersonate="chrome120", timeout=10)
        
        if resp.status_code != 200:
            return f"Error: Received status code {resp.status_code}. Site might be blocking this node."

        soup = BeautifulSoup(resp.content, 'html.parser')
        content = soup.find('div', class_='mw-parser-output')
        
        if not content:
            return "Error: Could not find content area (page might be a disambiguation)."

        # Extract first 3 paragraphs
        paras = []
        for p in content.find_all('p', recursive=False):
            text = re.sub(r'\[\d+\]', '', p.text.strip())
            if len(text) > 50:
                paras.append(text)
            if len(paras) >= 3:
                break
        
        return "\n\n".join(paras) if paras else "No readable paragraphs found."

    except Exception as e:
        return f"System Error: {str(e)}"

def run_bot():
    print("--- TITAN TERMINAL // READY ---")
    while True:
        user_input = input("\nTITAN > Enter search term (or 'quit'): ").strip()
        if user_input.lower() == 'quit':
            break
        
        result = scrape_wikipedia(user_input)
        print("-" * 50)
        print(result)
        print("-" * 50)

if __name__ == "__main__":
    run_bot()