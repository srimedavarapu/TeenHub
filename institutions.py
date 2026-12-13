"""Read a bounded set of public institution pages selected by location."""

import csv
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
import streamlit as st
from bs4 import BeautifulSoup

import local

TYPES = {
    "M": "Magnet & selective schools",
    "S": "Summer programs",
    "R": "Research",
    "V": "Volunteering",
}
TAGS = {
    "Medicine": "RMVS",
    "Research": "R",
    "Magnet schools": "M",
    "Volunteering": "V",
    "Summer programs": "S",
    "Computer science": "RS",
    "Writing & debate": "VS",
    "Model UN": "MS",
}
BASE = Path(__file__).parent


def catalog():
    with (BASE / "institutions.csv").open(encoding="utf-8", newline="") as fp:
        return list(csv.DictReader(fp))


def nearby(city, state, radius):
    places = local.towns()
    origin = places[state][city]
    result = []
    for record in catalog():
        target = places[record["state"]][record["town"]]
        miles = local.distance(origin, target)
        if record["county"]:
            if record["state"] != state or record["county"] != origin[2]:
                continue
        elif miles > radius:
            continue
        result.append({**record, "miles": miles})
    return sorted(result, key=lambda x: x["miles"])


def fit(record, grade, age, city, state):
    lo, hi = map(int, record["grades"].split("-"))
    ages = list(map(int, record["ages"].split("-")))
    if (
        record["town"] == "Piscataway"
        and record["kind"] == "Library"
        and (city != "Piscataway" or state != "NJ")
    ):
        return "Local residents only"
    if grade > hi or (age and len(ages) > 1 and age > ages[1]):
        return "Outside listed range"
    if grade < lo or (age and age < ages[0]):
        return "Plan ahead"
    return "Check requirements"


def fetch(url):
    """Use publisher URLs from the server-owned catalog. No profile goes to providers."""
    try:
        r = requests.get(url, timeout=(3, 7))
        r.raise_for_status()
        if urlsplit(r.url).hostname.removeprefix("www.") != urlsplit(
            url
        ).hostname.removeprefix("www."):
            return b""
        return r.content
    except requests.RequestException:
        return b""


def extract(record, raw, guide=b""):
    if not raw:
        return {"error": "Source unavailable"}
    doc = BeautifulSoup(raw, "html.parser")
    links = [
        (a.get_text(" ", strip=True), urljoin(record["url"], a["href"]))
        for a in doc.select("a[href]")
    ]
    for n in doc.select("script,style,nav,footer"):
        n.decompose()
    text = local.clean((doc.find("main") or doc).get_text(" ", strip=True))
    if record["marker"].casefold() not in text.casefold():
        return {"error": "Page changed or could not be confirmed"}
    notices = []
    for pattern in record["notices"].split("~"):
        if pattern and (m := re.search(pattern, text, re.IGNORECASE)):
            notices.append(m[0].strip())
    # A general university Apply button may lead to undergraduate admission.
    # Accept only the action label selected for this program.
    action = next(
        (
            url
            for label, url in links
            if record["action"]
            and re.search(record["action"], label, re.IGNORECASE)
            and (
                not record["guide"]
                or record["guide"] == url
                or record["provider"] == "George Mason University"
            )
            and local.link(url)
            and url.startswith("https://")
        ),
        None,
    )
    if record["provider"] == "Woodbridge Academy Magnet School" and guide:
        portal = BeautifulSoup(guide, "html.parser")
        a = portal.select_one('a[href^="https://mcmsnj.enrollwise.com/"]')
        if a:
            action = a["href"]
    if record["provider"] == "New Jersey Institute of Technology":
        waves = re.findall(
            r"Completed applications received (?:by|between) .{1,12}?\d+(?:st|nd|rd|th)(?: - [A-Za-z.]+ \d+(?:st|nd|rd|th))?",
            text,
            re.IGNORECASE,
        )
        if waves:
            notices.append("Last listed wave • " + waves[-1])
    if record["provider"] == "Robert Wood Johnson University Hospital":
        m = re.search(r"Age: \d+ to \d+ years old \([^)]+\)", text)
        if m:
            notices.insert(0, m[0])
    return {"notices": notices, "action": action, "guide": bool(guide), "error": None}


@st.cache_data(ttl=900, max_entries=96, show_spinner=False)
def published(records):
    urls = list(
        dict.fromkeys(r[key] for r in records for key in ["url", "guide"] if r[key])
    )
    with ThreadPoolExecutor(6) as pool:
        pages = dict(zip(urls, pool.map(fetch, urls)))
    return {
        r["url"]: extract(r, pages[r["url"]], pages.get(r["guide"])) for r in records
    }, datetime.now(UTC).strftime("%b %d, %Y · %H:%M UTC")


def check_status(r, data, today):
    if data["error"]:
        return data["error"]
    details = " ".join(data["notices"])
    if re.search(
        r"not accepting|applications are closed|volunteering is now closed",
        details,
        re.IGNORECASE,
    ):
        return "Closed notice"
    if "GoCPS Application" in details:
        details = re.sub(r"([A-Za-z]+ \d+)(?:th|st|nd|rd),", r"\1,", details)
        match = re.search(r"([A-Za-z]+ \d+, 20\d\d) - GoCPS Application", details)
        if match:
            try:
                if datetime.strptime(match[1], "%B %d, %Y").date() < today:
                    return "Posted deadline passed"
            except ValueError:
                pass
    if "Freshman Round" in details:
        match = re.search(
            r"Calendar (20\d\d)-20\d\d Freshman Round .+?, ([A-Za-z]+ \d+) Application submission deadline",
            details,
        )
        if match:
            try:
                if (
                    datetime.strptime(match[2] + ", " + match[1], "%B %d, %Y").date()
                    < today
                ):
                    return "Posted deadline passed"
            except ValueError:
                pass
    for part in data["notices"]:
        if re.search(
            r"^(?:application deadline|applications for the class|the \d{4} assip|deadline :|applications for the \d{4} research training|must submit an application)",
            part,
            re.IGNORECASE,
        ):
            dates = re.findall(r"[A-Za-z]+ \d{1,2}(?:st|nd|rd|th)?, 20\d\d", part)
            if dates:
                try:
                    due = datetime.strptime(
                        re.sub(r"(?<=\d)(st|nd|rd|th),", ",", dates[-1]), "%B %d, %Y"
                    ).date()
                except ValueError:
                    continue
                if due < today:
                    return "Posted deadline passed"
    return "Source checked"


def assignment(r):
    what = {
        "District": "List the residency rules, application materials and key dates. Prepare two questions for a school counselor.",
        "Library": "Find out how to join, what shifts are available and whether your school will count the hours.",
        "Hospital": "Check the minimum age and grade, supervision and time commitment. Write a question for the coordinator without sharing private health information.",
        "University": "Compare the program dates with your calendar. Identify the prerequisites, cost or aid options and one skill you want to learn.",
    }
    return what[r["kind"]]


def card(r, data, today, category, task):
    with st.container(border=True):
        st.caption(f"{r['kind']}  ·  {r['town']}, {r['state']}  ·  {r['miles']:.1f} mi")
        st.markdown("**" + r["program"] + "**")
        st.write(r["provider"])
        status = check_status(r, data, today)
        if status != "Source checked":
            st.warning(status)
        if category != "Check requirements":
            st.caption(category)
        if data["error"]:
            st.caption(
                "Availability and deadlines could not be checked. Use the official page to confirm."
            )
        else:
            for notice in data["notices"]:
                st.html(
                    '<div style="padding:9px 12px;background:#edf4ff;color:#173e74;border-radius:8px;font-size:14px">'
                    + escape(notice)
                    + "</div>"
                )
            if not data["notices"] or not any(
                re.search(
                    r"\d{4}|deadline|closed|applications due|open on|not accepting",
                    n,
                    re.IGNORECASE,
                )
                for n in data["notices"]
            ):
                st.caption("No application deadline confirmed.")
        st.markdown("**Eligibility to check**")
        st.write(r["eligibility"])
        with st.expander("How to apply & save assignment"):
            st.write(r["steps"])
            if r["guide"] and r["guide"] != data.get("action"):
                st.link_button("Application guide ↗", r["guide"])
            task(
                r["provider"] + " · " + r["program"],
                assignment(r),
                r["url"],
                "inst_" + r["url"],
            )
        if (
            data.get("action")
            and status == "Source checked"
            and category == "Check requirements"
        ):
            st.link_button("Application or portal ↗", data["action"], type="primary")
        st.link_button("Official page ↗", r["url"])


def show(city, state, grade, age, radius, interests, today, task):
    st.subheader("From local institutions")
    st.caption(
        f"{city}, {state} · Grade {grade} · {radius} miles, plus participating county schools. Distances use town centers. School districts may have narrower boundaries."
    )
    records = nearby(city, state, radius)
    a, b = st.columns(2)
    kind = a.selectbox(
        "Institution",
        ["All institutions", "District", "Library", "Hospital", "University"],
    )
    program = b.selectbox("Opportunity", ["All opportunities", *TYPES.values()])
    filtered = [
        r
        for r in records
        if (kind == "All institutions" or r["kind"] == kind)
        and (
            program == "All opportunities"
            or any(TYPES[c] == program for c in r["themes"])
        )
    ]
    if not filtered:
        st.info(
            "No tracked program matches these filters here. Try a wider radius or another category. Explore also searches nearby public event listings."
        )
        with st.expander("See current coverage"):
            st.table(
                [
                    {
                        "State": r["state"],
                        "Institution": r["provider"],
                        "Program": r["program"],
                    }
                    for r in catalog()
                ]
            )
        return
    tags = set("".join(TAGS.get(t, "") for t in interests))
    filtered.sort(key=lambda r: (not bool(tags.intersection(r["themes"])), r["miles"]))
    # Exclude distance from the cache key so town profile data stays local.
    with st.spinner("Reading program pages from local institutions…"):
        data, stamp = published(
            [{k: v for k, v in r.items() if k != "miles"} for r in filtered]
        )
    groups = {"Check requirements": [], "Plan ahead": [], "Other requirements": []}
    for r in filtered:
        eligibility = fit(r, grade, age, city, state)
        status = check_status(r, data[r["url"]], today)
        group = (
            eligibility
            if eligibility in groups and status == "Source checked"
            else "Other requirements"
        )
        groups[group].append((r, eligibility))
    n = sum(not row["error"] for row in data.values())
    st.caption(
        f"{n} of {len(filtered)} program pages checked · {stamp}. Matches to your interests appear first. Published notices come from the linked pages. Eligibility summaries and steps are reviewed guidance. Always confirm the current cycle."
    )
    if not groups["Check requirements"]:
        st.info(
            "No current profile matches to check in this selection. Expand the groups below to see why."
        )
    for group, items in groups.items():
        if not items:
            continue
        if group == "Check requirements":
            st.markdown("#### Worth checking")
            cols = st.columns(2)
            for i, (r, eligibility) in enumerate(items):
                with cols[i % 2]:
                    card(r, data[r["url"]], today, eligibility, task)
        else:
            title = (
                "Plan ahead"
                if group == "Plan ahead"
                else "Closed, restricted or unverified"
            )
            with st.expander(f"{title} · {len(items)}"):
                for r, eligibility in items:
                    card(r, data[r["url"]], today, eligibility, task)
