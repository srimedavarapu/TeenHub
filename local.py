"""Geographic matching, organizer checks and grade-aware local discovery."""

import gzip
import json
import math
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests
import streamlit as st
from bs4 import BeautifulSoup, SoupStrainer

FAIR = "https://findafair.societyforscience.org/"
EVENT = "https://www.eventbrite.com"
# Search one interest at a time. Local filtering rejects unrelated keyword hits.
TOPICS = {
    "Summer programs": (
        "summer-camp",
        "summer-programs",
        r"summer camp|summer program|summer school|summer academy|summer intern|summer workshop",
    ),
    "Medicine": (
        "teen-health",
        "first-aid",
        r"medical|medicine|healthcare|health science|heart screening|anatom|biolog|first aid|cpr|lifesav|nursin|physician|hospital|clinical|biotech|neuroscien",
    ),
    "Research": (
        "science",
        "stem",
        r"scien|research|\bstem\b|astronom|robotic|biology|engineering|ecology|nature walk|citizen science|bird count",
    ),
    "Magnet schools": (
        "school-open-house",
        "school-fair",
        r"school.{0,40}open house|open house.{0,40}(?:academy|school|grade)|school choice|magnet school|admissions|high school fair|school fair|school tour|school expo|entrance exam",
    ),
    "Model UN": (
        "model-un",
        "debate",
        r"debat|model u\.?n|public speaking|diploma[ct]|united nations|mock trial|foreign policy|\bmun\b",
    ),
    "Volunteering": (
        "volunteer",
        "community-service",
        r"volunteer|day of service|community service|clean[ -]?up|food drive|stewardship|service hours|service project",
    ),
    "Swimming": (
        "swimming",
        "swim-team",
        r"swim|aquatics?|lifeguard|water polo|water safety",
    ),
    "Computer science": (
        "robotics",
        "coding-for-kids",
        r"robot|computer|hackathon|coding|python|programming|web design|artificial intelligence|software|game design",
    ),
    "Writing & debate": (
        "creative-writing",
        "teen-writing",
        r"writing|writer|storytelling|poetry|essay|debat|author workshop|journalism",
    ),
    "Fitness": (
        "youth-sports",
        "teen-fitness",
        r"sport|fitness|running|yoga|athlet|basketball|soccer|volleyball|tennis|workout|strength training|martial arts",
    ),
    "Skin care": (
        "skin-care",
        "teen-skincare",
        r"skin ?care|dermatolog|skin health|acne|sun safety|sunscreen|teen beauty",
    ),
}
YOUTH = r"\b(?:teens?|teenagers?|youth|middle school|high school|kids?|families|family|junior|students?|grades?|ages? \d+|all ages|children|young people)\b"
EXCLUDE = r"\b(?:adult[s]? only|nightclub|bar crawl|speed dating|nightlife|cocktails?|wine tasting|beer|psychedelic|burlesque|cannabis|dating|singles|21 and over|18 and over|preschool|toddler|infants?|higher education|youth mental health first aid|industry networking|professional development|for teachers|for parents|for adults|university students|college students)\b|\b(?:18|21)\s*\+"


@st.cache_resource
def towns():
    with gzip.open(Path(__file__).with_name("towns.json.gz"), "rt") as f:
        return json.load(f)


def slug(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")


def distance(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a[:2], *b[:2]))
    h = (
        math.sin((lat1 - lat2) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon1 - lon2) / 2) ** 2
    )
    return 7918 * math.asin(min(1, math.sqrt(h)))


def get(url):
    try:
        r = requests.get(url, timeout=(2.5, 5))
        r.raise_for_status()
        return r.content
    except requests.RequestException:
        return b""


def clean(value):
    return " ".join(str(value or "").split())


def link(url):
    try:
        address = urlsplit(url)
        return (
            address.scheme in ("http", "https")
            and bool(address.hostname)
            and not address.username
        )
    except ValueError:
        return False


def parse_fairs(raw, state):
    doc = BeautifulSoup(raw, "html.parser")
    results = []
    for box in doc.select("div.col-md-6.col-sm-6"):
        headers = box.select("h4")
        if len(headers) < 2 or not headers[0].get_text(strip=True).startswith(
            "US" + state
        ):
            continue
        a = headers[1].select_one("a[href]")
        url = a["href"].strip() if a else ""
        text = box.get_text(" ", strip=True)
        deadline = re.search(r"Entry Deadline\s+(\d+/\d+/\d+)", text)
        try:
            due = (
                datetime.strptime(deadline[1], "%m/%d/%Y").date() if deadline else None
            )
        except ValueError:
            due = None
        period = re.search(r"Competition Dates\s+(.+?)\s+Entry Deadline", text)
        tag = box.find(string=re.compile(r"^\s*Territory\s*$"))
        areas = (
            [
                s.get_text(" ", strip=True)
                for s in tag.find_parent("span").find_next_siblings("span")
            ]
            if tag and tag.find_parent("span")
            else []
        )
        results.append(
            {
                "title": headers[1].get_text(" ", strip=True),
                "url": url if link(url) else FAIR,
                "deadline": due,
                "areas": areas,
                "period": period[1] if period else "Check organizer",
            }
        )
    return results


@st.cache_data(ttl=900, max_entries=110, show_spinner=False)
def fair_search(state, middle):
    try:
        with requests.Session() as session:
            page = session.get(FAIR, timeout=5)
            page.raise_for_status()
            token = BeautifulSoup(page.content, "html.parser").select_one(
                "form [name=__RequestVerificationToken]"
            )
            if not token:
                return [], False
            result = session.post(
                FAIR,
                data={
                    "Country": "United States of America",
                    "State": state,
                    "grpRadio": "chkMSC" if middle else "chkISEF",
                    "btnSearch": "",
                    "__RequestVerificationToken": token["value"],
                },
                timeout=6,
            )
            result.raise_for_status()
            return parse_fairs(result.content, state), True
    except (requests.RequestException, KeyError):
        return [], False


def matching_fairs(rows, county):
    normalized = (
        {
            slug(county + suffix)
            for suffix in ("", " County", " Parish", " Borough", " City")
        }
        if county
        else set()
    )
    return [
        r
        for r in rows
        if any(
            slug(a) in normalized
            or a.lower().startswith(("state of ", "entire state", "statewide"))
            for a in r["areas"]
        )
    ]


def schemas(raw):
    for tag in BeautifulSoup(
        raw,
        "html.parser",
        parse_only=SoupStrainer("script", type="application/ld+json"),
    ).find_all("script"):
        try:
            obj = json.loads(tag.get_text())
        except (ValueError, TypeError):
            continue
        for obj1 in obj if isinstance(obj, list) else [obj]:
            if not isinstance(obj1, dict):
                continue
            if str(obj1.get("@type")).endswith("Event"):
                yield obj1
            for row in obj1.get("itemListElement") or []:
                if (
                    isinstance(row, dict)
                    and isinstance(row.get("item"), dict)
                    and str(row["item"].get("@type")).endswith("Event")
                ):
                    yield row["item"]


def eligible(text, grade, age=None):
    """Return explicit evidence, or None for a conflict. Never derive age from grade."""
    if re.search(EXCLUDE, text, re.IGNORECASE):
        return None
    text = re.sub("[–—]", "-", text.lower())
    evidence = []
    for kind, pattern in [
        (
            "Grades",
            r"\bgrades?\s*:?\s*(k|1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:-|through|to)\s*(1[0-2]|[1-9])(?:st|nd|rd|th)?\b",
        ),
        (
            "Grades",
            r"\b(k|1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:-|through|to)\s*(1[0-2]|[1-9])(?:st|nd|rd|th)?\s+grad(?:es?|ers?)\b",
        ),
        ("Ages", r"\bages?\s*:?\s*(\d{1,2})\s*(?:-|through|to)\s*(\d{1,2})\b"),
        (
            "Ages",
            r"\b(\d{1,2})\s*(?:-|through|to)\s*(\d{1,2})[ -]*(?:years? old|yr olds?|y/o)\b",
        ),
    ]:
        m = re.search(pattern, text)
        if not m:
            continue
        low = 0 if m[1] == "k" else int(m[1])
        high = int(m[2])
        test = grade if kind == "Grades" else age
        if (
            high < low
            or (test and not low <= test <= high)
            or (kind == "Ages" and (high < 10 or low >= 18))
        ):
            return None
        evidence.append(f"{kind} {m[1].upper()}–{high}")
    if not any(x.startswith("Grades") for x in evidence):
        one = re.search(
            r"\b(?:grade\s+(1[0-2]|[1-9])\b|(1[0-2]|[1-9])(?:st|nd|rd|th) grade(?:rs?)?\b)(?!\s*(?:and|or|,|&|-))",
            text,
        )
        if one:
            level = int(one[1] or one[2])
            if level != grade:
                return None
            evidence.append(f"Grade {level}")
        elif "middle school" in text and "high school" not in text:
            if grade > 8:
                return None
            evidence.append("Middle school mentioned")
        elif (
            "high school" in text
            and "middle school" not in text
            and "open house" not in text
            and "rising" not in text
        ):
            if grade < 9:
                return None
            evidence.append("High school mentioned")
    if not any(x.startswith("Ages") for x in evidence):
        minimum = re.search(
            r"\b(?:ages?\s*|minimum age\s*:?\s*)(\d{1,2})\s*(?:\+|and up|or older)",
            text,
        )
        if minimum:
            if int(minimum[1]) >= 18 or age and age < int(minimum[1]):
                return None
            evidence.append("Ages " + minimum[1] + "+")
    if not evidence and re.search(r"\ball ages\b", text):
        evidence.append("All ages")
    return " · ".join(dict.fromkeys(evidence)) or "Grade and age not confirmed"


def event_candidates(raw, origin, radius, topic, grade, age, today):
    pattern = TOPICS[topic][2]
    for event in schemas(raw):
        try:
            url = event["url"].split("?")[0]
            if not re.fullmatch(r"https://www\.eventbrite\.com/e/[\w%-]+", url):
                continue
            loc = event["location"]
            geo = loc["geo"]
            miles = distance(origin, (float(geo["latitude"]), float(geo["longitude"])))
            if not math.isfinite(miles) or miles > radius:
                continue
            start = date.fromisoformat(event["startDate"][:10])
            if start < today:
                continue
            addr = loc["address"]
            where = clean(addr["addressLocality"]) + ", " + clean(addr["addressRegion"])
            name = clean(event["name"])
            summary = clean(event.get("description"))
            text = name + " " + summary
            info = eligible(text, grade, age)
            if not info or not re.search(pattern, text, re.IGNORECASE):
                continue
            youth = bool(re.search(YOUTH, text, re.IGNORECASE))
            score = (
                4 * youth
                + 2 * bool(re.search(pattern, name, re.IGNORECASE))
                + 2 * (info != "Grade and age not confirmed")
                - miles / radius
            )
            yield {
                "title": name,
                "summary": summary[:250],
                "miles": miles,
                "where": where,
                "url": url,
                "start": start,
                "eligibility": info,
                "score": score,
                "youth": youth,
            }
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            continue


def detail(row, raw, grade, age, now):
    row = dict(row, until=None, available=False, verified=False)
    for event in schemas(raw):
        if not str(event.get("@type")).endswith("Event"):
            continue
        if "cancel" in str(event.get("eventStatus", "")).lower():
            return None
        if clean(event.get("name")).lower() != row["title"].lower():
            continue
        if str(event.get("startDate", ""))[:10] != str(row["start"]):
            continue
        text = (
            row["title"] + " " + clean(event.get("description")) + " " + row["summary"]
        )
        info = eligible(text, grade, age)
        if not info:
            return None
        row.update(
            eligibility=info,
            verified=True,
            youth=bool(re.search(YOUTH, text, re.IGNORECASE)),
        )
        offers = event.get("offers") or []
        if isinstance(offers, dict):
            offers = [offers]
        known = [o for o in offers if isinstance(o, dict) and o.get("availability")]
        active = [
            o
            for o in known
            if str(o["availability"]).split("/")[-1]
            in ("InStock", "LimitedAvailability", "OnlineOnly")
        ]
        if (
            known
            and not active
            and all(
                str(o["availability"]).split("/")[-1]
                in ("SoldOut", "OutOfStock", "Discontinued")
                for o in known
            )
        ):
            return None
        row["available"] = bool(active)
        ends = []
        for offer in active:
            try:
                end = datetime.fromisoformat(offer["availabilityEnds"])
                if end.tzinfo:
                    ends.append(end)
            except (KeyError, ValueError, TypeError, AttributeError):
                pass
        if ends and len(ends) == len(active):
            if max(ends) <= now:
                return None
            row["until"] = max(ends).astimezone(ZoneInfo("America/New_York"))
        break
    return row


@st.cache_data(ttl=600, show_spinner=False, max_entries=240)
def search(city, state, grade, age, topic, radius, today):
    origin = towns()[state][city]
    cityslug = slug(city)
    first, second, _ = TOPICS[topic]
    base = f"{EVENT}/d/{state.lower()}--{cityslug}/"
    urls = [base + word + "/" for word in (first, second)]
    with ThreadPoolExecutor(5) as pool:
        pages = list(pool.map(get, urls))

        def collect(pages):
            return {
                x["url"]: x
                for raw in pages
                if raw
                for x in event_candidates(raw, origin, radius, topic, grade, age, today)
            }

        rows = collect(pages)
        if len(rows) < 3:
            centers = [
                (distance(origin, p), name)
                for name, p in towns()[state].items()
                if p[3] > 20000 and name != city and distance(origin, p) <= radius
            ]
            backup = [base + "teen/"]
            if centers:
                hub = min(
                    centers,
                    key=lambda x: x[0] - min(towns()[state][x[1]][3] / 50000, 10),
                )[1]
                backup.append(f"{EVENT}/d/{state.lower()}--{slug(hub)}/{first}/")
            extra = list(pool.map(get, backup))
            pages += extra
            rows.update(collect(extra))
        top = sorted(rows.values(), key=lambda x: (-x["score"], x["start"]))[:6]
        raw_details = pool.map(get, [x["url"] for x in top])
        now = datetime.now(UTC)
        result = []
        seen = set()
        for row, raw in zip(top, raw_details):
            checked = (
                detail(row, raw, grade, age, now)
                if raw
                else dict(row, available=False, verified=False, until=None)
            )
            if not checked or checked["title"].lower() in seen:
                continue
            seen.add(checked["title"].lower())
            result.append(checked)
    result.sort(key=lambda x: (not x["youth"], not x["available"], -x["score"]))
    return (
        result,
        datetime.now(UTC).strftime("%b %d · %H:%M UTC"),
        sum(bool(p) for p in pages),
    )


BERGEN = "https://sites.google.com/bergen.org/bergenscichallenge/"


@st.cache_data(ttl=900, show_spinner=False)
def bergen():
    with ThreadPoolExecutor(2) as pool:
        reg, home = pool.map(
            get,
            [BERGEN + "registration-2027-info/registration-details", BERGEN + "home"],
        )
    doc = BeautifulSoup(reg, "html.parser")
    a = doc.select_one('a[href^="https://docs.google.com/forms/"]')
    text = clean(doc.get_text(" ", strip=True))
    home_text = clean(BeautifulSoup(home, "html.parser").get_text(" ", strip=True))

    def extract(label, t):
        m = re.search(label + r".{0,70}?([A-Za-z]+ \d{1,2}, \d{4})", t, re.IGNORECASE)
        try:
            return datetime.strptime(m[1], "%B %d, %Y").date() if m else None
        except ValueError:
            return None

    return (
        extract("DEADLINE:", text),
        extract("MENTORSHIP -", home_text),
        a["href"]
        if a and "registration" in a.parent.parent.get_text(" ", strip=True).lower()
        else None,
    )


def reset():
    for fn in (search, fair_search, bergen):
        fn.clear()
