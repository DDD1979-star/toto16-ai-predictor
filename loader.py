
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

SOURCE_URL = "https://www.telesport.co.il/winner-16"


def load_winner16():

    response = requests.get(
        SOURCE_URL,
        timeout=25,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    page_text = soup.get_text(" ", strip=True)

    # Parse only the current Winner 16 coupon, not navigation,
    # live-score widgets, or other round snippets elsewhere on the page.
    coupon_start = page_text.find("מחזור נוכחי")
    if coupon_start >= 0:
        coupon_text = page_text[coupon_start:]
    else:
        coupon_text = page_text

    # The current coupon heading is shown as "מחזור: 265101".
    round_match = re.search(r"מחזור\s*:\s*(\d+)", coupon_text)
    round_number = round_match.group(1) if round_match else None

    # Keep only the coupon body after its round number.
    if round_match:
        coupon_text = coupon_text[round_match.end():]

    # Telesport may append footer/navigation text after the coupon.
    for marker in ("לוחות לוח תוצאות", "18+ על פי החוק"):
        marker_pos = coupon_text.find(marker)
        if marker_pos >= 0:
            coupon_text = coupon_text[:marker_pos]

    upcoming_pattern = re.compile(
        r"(?<!\d)(1[0-6]|[1-9])\s+"
        r"(\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2})\s*"
        r"(.+?)\s*-\s*(.+?)\?"
    )
    completed_pattern = re.compile(
        r"(?<!\d)(1[0-6]|[1-9])\s+הסתיים\s+"
        r"(.+?)\s+(\d{1,2})\s*-\s*(\d{1,2})\s+"
        r"(.+?)\s+([1X2])"
    )

    found = {}

    for item in upcoming_pattern.finditer(coupon_text):
        number = int(item.group(1))
        found[number] = {
            "number": number,
            "date": item.group(2).strip(),
            "home": re.sub(r"\s+", " ", item.group(3)).strip(),
            "away": re.sub(r"\s+", " ", item.group(4)).strip(),
            "status": "Предстоящий"
        }

    for item in completed_pattern.finditer(coupon_text):
        number = int(item.group(1))
        found[number] = {
            "number": number,
            "date": "הסתיים",
            "home": re.sub(r"\s+", " ", item.group(2)).strip(),
            "away": re.sub(r"\s+", " ", item.group(5)).strip(),
            "score": f"{item.group(3)}-{item.group(4)}",
            "result": item.group(6),
            "status": "Завершён"
        }

    matches = [found[number] for number in sorted(found)]
    missing = [number for number in range(1, 17) if number not in found]

    if missing:
        raise ValueError(
            f"Тур {round_number or 'не определён'}: найдено матчей "
            f"{len(matches)} из 16. Отсутствуют номера: {missing}"
        )

    return {
        "round": round_number,
        "matches": matches,
        "count": len(matches),
        "source": SOURCE_URL,
        "loaded_at": datetime.now(timezone.utc).isoformat()
    }


def check_all_sources():
    results = []

    for name, url in SOURCES.items():
        results.append(check_source(name, url))

    return results
    
def diagnose_winner16():

    response = requests.get(
        SOURCE_URL,
        timeout=25,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    return {
        "status": response.status_code,
        "url": response.url,
        "html_length": len(response.text),
        "title": (
            soup.title.get_text(strip=True)
            if soup.title else "Нет заголовка"
        ),
        "tables": len(soup.find_all("table")),
        "rows": len(soup.find_all("tr")),
        "scripts": len(soup.find_all("script")),
        "text_preview": soup.get_text(
            " ",
            strip=True
        )[:5000]
    }

