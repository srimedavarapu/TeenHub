"""Public, read-only feeds. Never fetch a URL supplied by the student."""

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from math import log, sqrt
from urllib.parse import urlencode, urljoin, urlsplit

import feedparser
import requests
import streamlit as st
from bs4 import BeautifulSoup

SAT = "https://satsuite.collegeboard.org/sat/dates-deadlines"
WOOD = "https://sites.google.com/mcmsnj.net/wamsadmissions/"
LIB = "https://northbrunswicklibrary.org/"
FEEDS = {
    "World news": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Science": "https://www.sciencenews.org/feed",
    "Sports": "https://feeds.bbci.co.uk/sport/rss.xml",
    "ScienceDaily": "https://www.sciencedaily.com/rss/top/science.xml",
}
DATE = r"[A-Z][a-z]+\s+\d{1,2},\s*\d{4}"


def parsed(t):
    return datetime.strptime(t, "%B %d, %Y").date()


def load(url):
    try:
        r = requests.get(url, timeout=(3, 6))
        r.raise_for_status()
        return r.content
    except requests.RequestException:
        return b""


def stamp():
    return datetime.now(UTC).strftime("%b %d, %Y · %H:%M UTC")


@st.cache_data(ttl=900, show_spinner=False, max_entries=128)
def official(url):
    raw = load(url)
    b = BeautifulSoup(raw, "html.parser")
    text = " ".join(b.stripped_strings)
    results = []
    if url == SAT:
        for tr in b.select("table tr"):
            dates = re.findall(DATE, tr.get_text(" ", strip=True))
            if len(dates) >= 3:
                try:
                    results.append(tuple(parsed(t) for t in dates[:3]))
                except ValueError:
                    pass
    elif url == WOOD + "admissions-process":
        for label in (
            "Application deadline",
            "Woodbridge Academy Test Date",
            "SNOW DATE",
        ):
            m = re.search(
                re.escape(label) + r"\s*:\s*(" + DATE + r")", text, re.IGNORECASE
            )
            if m:
                try:
                    results.append((label, parsed(m[1])))
                except ValueError:
                    pass
    elif url == LIB + "volunteer" and "not accepting volunteers" in text.lower():
        results = ["The library says it is not accepting volunteer applications."]
    elif url == LIB + "upcoming-events-for-teens":
        for item in b.select(".summary-item"):
            a = item.select_one(".summary-title a")
            if a and item.time:
                dates = re.findall(DATE, item.time.get_text(strip=True))
                if dates:
                    try:
                        results.append(
                            (
                                parsed(dates[-1]),
                                a.get_text(" ", strip=True),
                                item.time.text.strip(),
                                urljoin(LIB, a["href"]),
                            )
                        )
                    except (ValueError, KeyError):
                        pass
    elif "jfklibrary.org" in url:
        for li in b.select("li,p"):
            line = li.get_text(" ", strip=True)
            m = re.search(DATE, line)
            if m and "deadline for submissions" in line.lower() and len(line) < 140:
                try:
                    results.append(("Essay deadline", parsed(m[0])))
                except ValueError:
                    pass
    return results, stamp() if raw else None


def articles(url):
    raw = load(url)
    items = []
    if raw:
        for entry in feedparser.parse(raw).entries:
            try:
                if urlsplit(entry.link).scheme not in ("http", "https"):
                    continue
                dt = parsedate_to_datetime(entry.published).astimezone(UTC)
                items.append((dt, entry.title.strip(), entry.link))
            except (TypeError, AttributeError, ValueError, OverflowError):
                pass
    return sorted(items, reverse=True)


@st.cache_data(ttl=900, max_entries=64, show_spinner=False)
def news(place=""):
    feeds = (
        FEEDS
        if not place
        else {
            "Local": "https://news.google.com/rss/search?"
            + urlencode(
                {
                    "q": f'"{place.split(",")[0]}" {place.split(",")[-1]} (teen OR students OR youth) (volunteer OR scholarship OR registration OR applications OR camp) when:90d',
                    "hl": "en-US",
                    "gl": "US",
                    "ceid": "US:en",
                }
            )
        }
    )
    with ThreadPoolExecutor(4) as pool:
        data = dict(zip(feeds, pool.map(articles, feeds.values())))
    return data, stamp()


def rank(items, query):
    """TF-IDF cosine similarity. Uses titles only, with publication date as tie-breaker."""
    docs = [
        Counter(re.findall(r"[a-z]{3,}", text.lower()))
        for text in [query] + [x[1] for x in items]
    ]
    df = Counter(w for d in docs[1:] for w in d)

    def vector(d):
        weights = {w: n * (1 + log(len(docs) / (1 + df[w]))) for w, n in d.items()}
        length = sqrt(sum(x * x for x in weights.values())) or 1
        return {k: v / length for k, v in weights.items()}

    q = vector(docs[0])

    def score(pair):
        return sum(q.get(w, 0) * v for w, v in vector(pair[1]).items()), pair[0][0]

    return [
        item
        for item, _ in sorted(
            zip(items, docs[1:]), key=lambda pair: score(pair)[0], reverse=True
        )
    ]
