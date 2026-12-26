

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

SOURCES = [
    "https://www.telesport.co.il/",
    "https://www.livegames.co.il/"
]

def check_source(url):
    try:
        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )
        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        return {
            "source": url,
            "status": "available",
            "title": soup.title.get_text(
                strip=True
            ) if soup.title else "No title",
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except requests.RequestException as error:
        return {
            "source": url,
            "status": "error",
            "message": str(error)
        }


def check_all_sources():
    return [
        check_source(url)
        for url in SOURCES
    ]


if __name__ == "__main__":
    for result in check_all_sources():
        print(result)

