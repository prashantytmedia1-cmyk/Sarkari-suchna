import json, re
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

# Add or remove official websites here
SITES = {
    "UPSC": "https://upsc.gov.in/",
    "SSC": "https://ssc.gov.in/",
    "NTA": "https://nta.ac.in/",
    "IBPS": "https://www.ibps.in/",
    "UPPSC": "https://uppsc.up.nic.in/",
    "Railway (RRB Chandigarh)": "https://www.rrbcdg.gov.in/",
}
# First match wins
TYPES = [
    ("Results", r"result|merit list|cut.?off|score ?card"),
    ("Admit cards", r"admit card|call letter|hall ticket"),
    ("Job forms", r"recruitment|vacanc|apply online|advertisement|advt"),
    ("Exam updates", r"exam|answer key|syllabus|interview"),
]

def parse(html, base, source, today):
    found = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        title = " ".join(a.get_text(" ").split())
        url = urljoin(base, a["href"].strip())
        if len(title) < 15 or not url.startswith(("http://", "https://")):
            continue
        for kind, pattern in TYPES:
            if re.search(pattern, title, re.I):
                found.append({"title": title[:200], "url": url, "source": source, "type": kind, "seen": today})
                break
    return found

def main():
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    try:
        with open("data.json", encoding="utf-8") as f:
            old = json.load(f)["items"]
    except (OSError, ValueError, KeyError):
        old = []
    items = {(i["url"], i["title"]): i for i in old}
    sites = []
    for name, url in SITES.items():
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (notice reader)"})
            r.raise_for_status()
            found = parse(r.content, r.url, name, now.strftime("%d %b %Y"))
        except requests.RequestException as e:
            print(name, "failed:", e)
            found = []
        print(name, len(found))
        sites.append({"name": name, "url": url, "ok": bool(found)})
        for i in found:
            items.setdefault((i["url"], i["title"]), i)
    newest = sorted(items.values(), key=lambda i: datetime.strptime(i["seen"], "%d %b %Y"), reverse=True)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated": now.strftime("%d %b %Y, %I:%M %p IST"), "sites": sites, "items": newest[:500]}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
