import re
from base64 import b64encode
from datetime import datetime, timedelta
from html import escape
from io import BytesIO
from pathlib import Path
from urllib.parse import quote_plus
from zipfile import ZIP_DEFLATED, ZipFile
from zoneinfo import ZoneInfo

import streamlit as st

import institutions
import local
import practice
from pathways import JFK, LOCAL, PATHS
from sources import LIB, WOOD, news, official, rank

ROOT = Path(__file__).resolve().parent
st.set_page_config(
    page_title="Teen Hub • Student explorer", page_icon="⚡", layout="wide"
)
st.html("""<style>
header[data-testid=stHeader]{background:transparent;height:2.35rem}
[data-testid=stToolbarActions],.stAppDeployButton,[data-testid=stMainMenuButton]{display:none}
[data-testid=stExpandSidebarButton]{width:auto;height:36px;padding:5px 10px;color:#254cbf;background:white}
[data-testid=stExpandSidebarButton]::after{content:'Student profile';font-weight:600;white-space:nowrap;font-size:14px}
[data-testid=stSidebarHeader]{height:26px;padding:5px 12px}
[data-testid=stSidebarUserContent]{padding-top:.35rem!important}
[data-baseweb=tag]{background:#e4edff!important;color:#2045a7!important;border-radius:7px!important;font-size:14px!important}
[data-baseweb=tag] span[title]{max-width:148px!important}
[data-testid=stMultiSelect] [data-baseweb=select]>div>div:first-child{max-height:260px!important}
button[kind=pillsActive],button[kind=pillsActive]:hover{background:#e7efff!important;color:#2149c6!important;border-color:#315ddd!important}
[data-testid=stSidebar]{background:#f5f8fe}
.stSidebar .stVerticalBlock{gap:.85rem}
.banner img{position:absolute;right:0;top:0;height:100%;max-width:39%}
@media(max-width:700px){.banner img{right:-6%;max-width:32%}}
.stMainBlockContainer{max-width:1230px;padding:2.5rem 3.5% 4rem}
[data-testid=stSidebar]{min-width:280px;max-width:315px}
[data-testid=stSidebarUserContent]{padding:2.6rem 1.35rem}
[data-testid=stSidebar] [data-testid=stForm]{border:0;padding:0}
[data-testid=stVerticalBlockBorderWrapper],[data-testid=stLayoutWrapper] [data-testid=stVerticalBlock][data-border=true]{border-radius:16px}
.stButton button,.stFormSubmitButton button,.stLinkButton a{border-radius:10px}
button[kind=primary],button[kind=primaryFormSubmit]{background:#2954c7;color:white;border-color:#2954c7}
[data-baseweb=tab-list]{gap:1.35rem;overflow-x:auto}
[data-baseweb=tab] p{font-weight:600;font-size:15px}
[data-baseweb=tab-highlight]{background:#315ddd}
[role=tab][aria-selected=true]{color:#315ddd}
h2,h3{letter-spacing:-.65px}
.brand{font-size:27px;font-weight:800;letter-spacing:-1.2px;margin-bottom:18px}
.brand span{background:#102a55;color:#d5ff69;border-radius:12px;padding:3px 8px;margin-right:6px}
.banner{background:linear-gradient(115deg,#10264b,#173973);border-radius:21px;position:relative;overflow:hidden;padding:26px 30px;color:white}
.banner svg{position:absolute;right:0;top:0;height:100%;max-width:39%}
.banner div{width:65%;font-size:16px;color:#d9e6ff}
.banner b{display:block;color:white;font-size:clamp(28px,3vw,43px);line-height:1.15;letter-spacing:-1.5px;margin:10px 0}
.banner span{font-size:12px;letter-spacing:1.6px;font-weight:bold;color:#cdfe82;text-transform:uppercase}
.kicker{color:#3860ca;font-size:12px;font-weight:750;letter-spacing:1.3px;text-transform:uppercase}
@media(max-width:700px){.banner{padding:18px}.banner div{font-size:14px;width:74%}.banner svg{right:-7%;max-width:35%}.banner span{font-size:10px}.stMainBlockContainer{padding-top:3.3rem}}
</style>""")
D = datetime.now(ZoneInfo("America/New_York")).date()
S = st.session_state
S.setdefault(
    "profile",
    (
        "North Brunswick",
        "NJ",
        8,
        [
            "Medicine",
            "Magnet schools",
            "Research",
            "Model UN",
            "Volunteering",
            "Swimming",
        ],
    ),
)
S.setdefault("work", {})
town, state, grade, interests = S.profile
states = [
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
]
art = (ROOT / "hub.svg").read_text()
archive = BytesIO()
with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
    for name in [
        "app.py",
        "local.py",
        "institutions.py",
        "institutions.csv",
        "test_local.py",
        "test_institutions.py",
        "towns.json.gz",
        "sources.py",
        "pathways.py",
        "practice.py",
        "planner.js",
        "theme.css",
        "hub.svg",
        "requirements.txt",
        "ocean.css",
        "README.md",
    ]:
        bundle.write(ROOT / name, name)


# The hosted preview has a dedicated directory for the downloadable ZIP.
# Local copies can still use Streamlit's normal download button.
if (ROOT / "downloads" / "Teen-Hub.zip").is_file():
    st.components.v1.declare_component("downloads", path=str(ROOT / "downloads"))


def refresh():
    local.reset()
    institutions.published.clear()
    official.clear()
    news.clear()


with st.sidebar:
    st.html('<div class="brand"><span>ϟ</span> Teen Hub</div>')
    st.markdown("**Student profile**")
    region = st.selectbox("State", states, index=states.index(state), key="pick_state")
    options = sorted(local.towns()[region])
    with st.form("student", border=False):
        city = st.selectbox(
            "Town or city",
            options,
            index=options.index(town) if state == region and town in options else None,
            placeholder="Type to find your town",
            key="town_" + region,
        )
        l, r = st.columns(2)
        year = l.selectbox("Grade", range(6, 13), index=grade - 6)
        age = r.selectbox(
            "Age (optional)",
            [None] + list(range(10, 20)),
            index=0 if not S.get("age") else S.age - 9,
            format_func=lambda a: "Skip" if a is None else str(a),
            help="Used only to filter age limits. We do not infer age from grade.",
        )
        radius = st.select_slider(
            "Search radius in miles", [10, 25, 40, 60, 100], value=S.get("radius", 40)
        )
        choices = st.pills(
            "What interests you?",
            list(PATHS),
            selection_mode="multi",
            default=interests,
        )
        if st.form_submit_button(
            "Find my opportunities", type="primary", width="stretch"
        ):
            if not choices or not city:
                st.error("Select a town and at least one interest.")
            else:
                S.profile = (city, region, year, choices)
                S.age = age
                S.radius = radius
                S.pop("topic", None)
                S.pop("local_search", None)
                town, state, grade, interests = S.profile
    st.caption(
        "Search by town center. No home address needed. If a community is missing, choose the nearest listed town."
    )
    st.caption(
        "Places adapted from [GeoNames](https://www.geonames.org/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
    )
    st.divider()
    st.button(
        "Refresh sources", icon=":material/refresh:", on_click=refresh, width="stretch"
    )
    st.download_button(
        "Download project ZIP",
        archive.getvalue(),
        "Teen-Hub.zip",
        mime="application/zip",
        width="stretch",
    )
    with st.expander("How recommendations work"):
        st.write(
            "Grade and town filter program guides. TF-IDF compares the words in your interests with article and event titles. Higher similarity moves an item up the list. It cannot determine eligibility."
        )
        st.caption(
            "Sources refresh on request or after 10–15 minutes. Session work clears when you leave. Planner uses this browser’s storage."
        )

place = f"{town}, {state}"
county = local.towns()[state][town][2]
middlesex = state == "NJ" and county == "Middlesex"
islocal = town.lower().removesuffix(" township") == "north brunswick" and state == "NJ"
query = " ".join(i + " " + PATHS[i][0] for i in interests)
st.html(
    f'<div class="banner"><div><span>Grade {grade} &nbsp; / &nbsp; {escape(place)}</span><b>Explore your next step</b>Find programs, build skills and practice a little each day.</div><img alt="" src="data:image/svg+xml;base64,{b64encode(art.encode()).decode()}"/></div>'
)
tabs = st.tabs(
    ["Explore", "Institutions", "My work", "Daily SAT", "Headlines", "Planner"],
    key="page",
    on_change="rerun",
)


def label(t):
    st.html('<div class="kicker">' + escape(t) + "</div>")


def task(title, body, source, uid):
    st.write(body)
    extra = (
        "Write 3–5 sentences and name one source."
        if grade < 8
        else "Use one reliable source and explain your reasoning in 100–150 words."
        if grade < 10
        else "Compare two sources in 200–250 words and explain one limitation."
    )
    st.caption(f"Grade {grade} • {extra}")
    key = (title, body, place, grade)
    if key in S.work:
        st.success("Saved in My work.")
    elif st.button("Add to my work", key=uid, icon=":material/add:", type="primary"):
        S.work[key] = {
            "prompt": body + " " + extra,
            "url": source,
            "text": "",
            "done": False,
        }
        st.rerun()


def deadline(name, url):
    dates, checked = official(url)
    st.markdown("**" + name + "**")
    if not dates:
        st.warning(
            "No date could be confirmed. Check the official page before applying."
        )
    for title, d in dates:
        status = "Passed" if d < D else "Today" if d == D else "Upcoming"
        st.write(f"**{d:%b %d, %Y}** · {title} · {status}")
    st.caption("Source checked " + checked if checked else "Source unavailable")
    st.link_button("Check official dates ↗", url)
    return dict(dates)


def opportunities(topic):
    distance = S.get("radius", 40)
    st.subheader(place)
    st.caption(
        f"Grade {grade} · {topic} · Within {distance} miles of town center. County programs may meet farther away."
    )
    if topic in ["Medicine", "Research", "Computer science"]:
        with st.spinner("Checking science fair eligibility…"):
            rows, ok = local.fair_search(state, grade <= 8)
        matches = local.matching_fairs(rows, county)
        for fair in matches[:3]:
            st.divider()
            st.markdown("**" + fair["title"] + "**")
            band = (
                "6–8 · Junior Innovators Challenge pathway"
                if grade <= 8
                else "9–12 · ISEF pathway"
            )
            st.caption("Society for Science · Grades " + band)
            st.write(
                "Territory match · "
                + (
                    county + " County"
                    if county
                    and not any(
                        a.lower().startswith(("state of", "statewide", "entire state"))
                        for a in fair["areas"]
                    )
                    else state + " statewide"
                )
            )
            due = fair["deadline"]
            st.write("Fair dates · " + fair["period"])
            if due:
                st.write(
                    f"Directory entry deadline · {due:%b %d, %Y}"
                    + (" · Passed" if due < D else "")
                )
            else:
                st.caption("Entry deadline not listed. Check the organizer.")
            st.caption(
                "Check school participation, project rules and any earlier school deadline with a teacher."
            )
            if "bergen scichallenge" in fair["title"].lower():
                final, mentoring, form = local.bergen()
                if final:
                    st.info(
                        f"Organizer registration · {final:%b %d, %Y} or until full."
                        + (f" Mentorship · {mentoring:%b %d, %Y}." if mentoring else "")
                        + (
                            " The directory gives a different entry date. Confirm with the organizer."
                            if due and due != final
                            else ""
                        )
                    )
                if form and final and final >= D:
                    st.link_button("Open registration form ↗", form, type="primary")
                st.link_button(
                    "Organizer requirements",
                    local.BERGEN + "registration-2027-info/registration-details",
                )
            elif fair["url"] != local.FAIR:
                st.link_button("Fair website and entry instructions ↗", fair["url"])
            with st.expander("Plan my science fair entry"):
                task(
                    fair["title"],
                    "Confirm your school can enter. Record the deadline and prepare a research question, two sources and a list of approvals to discuss with a teacher.",
                    fair["url"],
                    "fair" + fair["title"],
                )
        if not ok:
            st.caption("The science fair directory could not be reached.")
        elif not matches:
            st.caption(
                "No county match confirmed. Check whether your school is covered under another region."
            )
        st.markdown(
            "[Check Society for Science territory and dates](" + local.FAIR + ")"
        )
    st.divider()
    st.markdown("**Nearby programs and events**")
    with st.spinner("Checking nearby listings and ticket availability…"):
        results, when, responded = local.search(
            town, state, grade, S.get("age"), topic, distance, D
        )
    st.caption(
        "Eventbrite · Checked "
        + when
        + " · Distances are approximate. A ticket cutoff is not an application deadline."
    )
    if not responded:
        st.warning(
            "Local listings are unavailable right now. Try Refresh sources or use the searches below."
        )
    elif not results:
        st.info(
            "No nearby matches found for this topic. Increase the search radius or choose another interest."
        )
    else:
        st.caption(
            "Check age, cost and supervision with a parent before registering. Your school decides whether service hours qualify."
        )
        for i, item in enumerate(results[:5]):
            st.html("<strong>" + escape(item["title"]) + "</strong>")
            st.caption(
                f"{item['where']} · {item['miles']:.1f} mi · Event {item['start']:%b %d, %Y}"
            )
            st.write("Eligibility · " + item["eligibility"])
            if not item["youth"]:
                st.caption("General listing. Confirm that students can participate.")
            if item["until"]:
                st.write(f"Ticket sales end · {item['until']:%b %d, %Y · %I:%M %p %Z}")
            else:
                st.caption("Registration cutoff unconfirmed. Check the listing.")
            if not item["verified"]:
                st.caption(
                    "Listing details could not be rechecked. Availability unknown."
                )
            st.link_button(
                "View tickets and register ↗"
                if item["available"]
                else "Check listing and eligibility ↗",
                item["url"],
            )
            with st.expander("Details and assignment"):
                st.text(item["summary"] or "See the organizer page for details.")
                task(
                    item["title"],
                    "Check the organizer’s student requirements, registration dates and cost. Explain how this activity supports your interest in "
                    + topic.lower()
                    + " and prepare two questions.",
                    item["url"],
                    "near" + str(i),
                )
            if i < min(4, len(results) - 1):
                st.divider()
    st.caption(
        "Event searches use a town and topic. Age and grade filtering happens inside Teen Hub. Results cover participating providers only."
    )


def explore():
    st.caption(
        "Pick an interest below, or open Institutions for listings directly from schools, libraries, hospitals and universities."
    )
    topic = (
        st.pills(
            "Selected interests",
            interests,
            default=interests[0],
            key="topic",
            selection_mode="single",
            label_visibility="collapsed",
        )
        or interests[0]
    )
    _, steps, prep, link, assignment = PATHS[topic]
    left, right = st.columns([1.28, 1], gap="medium")
    with left:
        with st.container(border=True):
            wood = middlesex and topic in ["Magnet schools", "Medicine"] and grade <= 8
            label("Local program" if wood else "Your pathway")
            st.subheader("Woodbridge Academy Magnet School" if wood else topic)
            if wood:
                st.write("Allied Health and Biomedical Sciences · Middlesex County, NJ")
                st.write(
                    "Apply in grade 8 as a county resident. Complete a full year of Algebra I by June. Check the summer geometry requirement if you take Algebra I in grade 8."
                )
                if grade == 8:
                    dates = deadline("Admissions calendar", WOOD + "admissions-process")
                    cutoff = dates.get("Application deadline")
                    exam = dates.get("Woodbridge Academy Test Date")
                    applied = st.toggle("I already applied", key="applied")
                    if applied:
                        st.info(
                            "Check your invitation for test instructions. No walk-ins. Prepare science, reading, math and writing."
                            if exam and exam >= D
                            else "Check the applicant portal and your email for the next step."
                        )
                        assignment = "Try one official sample question. Explain your approach, correct any mistakes and write a question for an interview."
                    elif cutoff and cutoff < D:
                        st.warning(
                            "The posted deadline has passed. Ask admissions about alternatives or the next eligible route. An exam date does not reopen applications."
                        )
                        assignment = "Compare Woodbridge with a science pathway at your home high school. List two questions for your counselor about next steps."
                else:
                    st.info(
                        "This is a future option. Check your math sequence with a counselor before eighth grade."
                    )
                st.markdown(
                    "**Application steps**\n\n1. Review eligibility with a parent and counselor.\n2. Gather grades and your eighth-grade schedule. Use the district portal during the application window.\n3. Follow test instructions. Qualifying applicants may be invited to interview."
                )
                st.markdown(
                    f"[Eligibility]({WOOD}home) · [District portal](https://mcmsnj.enrollwise.com/en) · [Exam samples]({WOOD}wams-admission-exam-sample-questions)"
                )
                link = WOOD + "admissions-process"
                if topic == "Medicine":
                    assignment = PATHS["Medicine"][4]
                    link = LOCAL["Medicine"][1]
                    st.link_button("Explore the biomedical curriculum", link)
            else:
                if topic == "Writing & debate" and grade >= 9:
                    deadline("JFK Profile in Courage Essay Contest", JFK)
                if topic == "Research" and grade <= 8:
                    st.markdown(
                        "**Thermo Fisher Junior Innovators Challenge** · Grades 6–8. Start with a Society-affiliated US fair. Top 10% competitors are eligible for nomination. [Check the nomination process](https://www.societyforscience.org/jic/)."
                    )
                if topic == "Volunteering" and islocal:
                    status, _checked = official(LIB + "volunteer")
                    st.info(
                        status[0]
                        if status
                        else "Volunteer availability is unconfirmed. Check with the library."
                    )
                    st.markdown("[Library status](" + LIB + "volunteer)")
                if topic == "Model UN" and grade < 9:
                    st.info(
                        "Prepare now. Ask the high school adviser when incoming freshmen can join."
                    )
                st.markdown("**How to get started**")
                st.write(steps)
                if islocal and topic in LOCAL:
                    st.link_button(*LOCAL[topic])
                if grade >= 9 and topic == "Magnet schools":
                    st.caption(
                        "Ask about transfer rules. Freshman application dates may not apply."
                    )
                st.caption(
                    "Confirm age, availability and deadlines with the organizer unless a dated notice appears above."
                )
            st.markdown(f"**Prepare** · [{prep}]({PATHS[topic][3]})")
        with st.container(border=True):
            label("Your next assignment")
            task(topic, assignment, link, "project")
    with right:
        with st.container(border=True):
            label("Live local matches")
            opportunities(topic)
        if islocal:
            with st.container(border=True):
                label("Library calendar")
                st.subheader(place)
                items, when = official(LIB + "upcoming-events-for-teens")
                upcoming = [x for x in items if x[0] >= D]
                st.caption(
                    "North Brunswick Public Library · Event dates, not application deadlines."
                )
                ranked = rank(sorted(upcoming), topic + " " + PATHS[topic][0])
                for _, title, dates, url in ranked[:4]:
                    st.markdown(f"[{title}]({url})")
                    st.caption(dates)
                if not upcoming:
                    st.info("No upcoming events could be confirmed.")
                st.caption(
                    "Checked "
                    + (when or "offline")
                    + " · Open an event to verify ages, seats and registration."
                )
                st.link_button("All teen events", LIB + "upcoming-events-for-teens")
                if ranked:
                    with st.expander("Choose an event to investigate"):
                        event = st.selectbox(
                            "Library event", ranked, format_func=lambda x: x[1]
                        )
                        st.link_button("Event details and registration", event[3])
                        task(
                            event[1],
                            "Check the age limits, registration process and schedule. Explain how this event connects to "
                            + topic.lower()
                            + " and write two questions for the presenter.",
                            event[3],
                            "event",
                        )
        with st.expander("More ways to search"):
            localquery = quote_plus(
                f"{place} {topic} student grade {grade} application registration deadline official school district"
            )
            st.link_button(
                "Search local programs ↗",
                "https://www.google.com/search?q=" + localquery,
            )
            if st.checkbox(
                "Find recent local announcements",
                key="local_search",
                help="Sends only the town and state with general youth program keywords to Google News.",
            ):
                articles, when = news(place)
                hits = [
                    x
                    for x in articles["Local"]
                    if re.search(
                        r"volunteer|scholarship|opportunit|registration|apply|applications|workshop|camp\b|sign.up|program",
                        x[1],
                        re.IGNORECASE,
                    )
                ]
                st.caption(
                    "News leads only. Confirm location, grade and dates on official sites."
                )
                for dt, title, url in rank(hits, query + " " + topic)[:4]:
                    st.link_button(title, url)
                    st.caption(dt.strftime("%b %d, %Y"))
                if not hits:
                    st.info(
                        "No matching announcements found. Try the local program search."
                    )
        with st.expander("Compare activities"):
            st.table(
                [
                    {"Interest": x, "First step": PATHS[x][1].split(". ")[0]}
                    for x in interests
                ]
            )


def mywork():
    st.subheader("My work")
    if not S.work:
        st.info(
            "Select a topic in Explore or an article in Headlines, then choose Add to my work."
        )
        return
    st.caption("Session only. Download your work before refreshing or leaving.")
    report = []
    for i, ((title, body, location, g), item) in enumerate(S.work.items()):
        with st.container(border=True):
            st.markdown("**" + title + "**")
            st.caption(f"{location} · Grade {g}")
            st.write(item["prompt"])
            st.link_button("Open resource", item["url"])
            item["text"] = st.text_area(
                "My response", value=item["text"], key=f"response{i}", height=145
            )
            st.caption(
                f"{len(item['text'].split())} words · Did you answer the question, cite evidence and explain your reasoning?"
            )
            item["done"] = st.checkbox("Completed", value=item["done"], key=f"done{i}")
            report.append(
                f"{title} · {location} · Grade {g}\n{item['prompt']}\n{item['url']}\n{item['text']}\nStatus: {'Complete' if item['done'] else 'In progress'}"
            )
    st.download_button("Download my work", "\n\n".join(report), "My-work.txt")


def headlines():
    st.subheader("Today’s reading")
    c1, c2 = st.columns(2)
    section = c1.selectbox("Section", ["World news", "Science", "Sports"], index=1)
    order = c2.radio("Order", ["Latest", "For my interests"], horizontal=True)
    feeds, when = news()
    items = feeds[section] + (feeds["ScienceDaily"] if section == "Science" else [])
    items = sorted(
        [
            x
            for x in items
            if D - timedelta(days=30) <= x[0].date() <= D + timedelta(days=1)
        ],
        reverse=True,
    )
    st.caption(
        f"Feeds checked {when} · Articles open on external sites. Some news may cover difficult topics."
    )
    if not items:
        st.warning(
            "No recent stories could be loaded. Refresh sources or visit the publisher."
        )
        st.link_button(
            "Publisher feed",
            {
                "Sports": "https://www.bbc.com/sport",
                "Science": "https://www.sciencenews.org/",
                "World news": "https://www.bbc.com/news",
            }[section],
        )
        return
    if order != "Latest":
        items = rank(items, query)
    if section == "Science" and (not feeds["ScienceDaily"] or not feeds["Science"]):
        st.caption("One science feed was unavailable.")
    for i, (dt, title, url) in enumerate(items[:7]):
        with st.container(border=True):
            st.caption(dt.strftime("%b %d · %H:%M UTC") + " · " + url.split("/")[2])
            st.markdown("**" + title + "**")
            st.link_button("Read article ↗", url)
            with st.expander("Try a reading assignment"):
                prompt = {
                    "Science": "State the research question and one piece of evidence. What can the evidence not prove?",
                    "World news": "Separate two reported facts from one opinion. Whose perspective is missing?",
                    "Sports": "Find a statistic or tactical choice. Explain how it affected the result and what else could explain it.",
                }[section]
                task(title, prompt, url, f"article{i}")


if tabs[0].open:
    explore()
if tabs[1].open:
    institutions.show(
        town, state, grade, S.get("age"), S.get("radius", 40), interests, D, task
    )
if tabs[2].open:
    mywork()
if tabs[3].open:
    practice.show(D, grade)
if tabs[4].open:
    headlines()
if tabs[5].open:
    st.caption(
        "Your browser-local planner includes separate Fitness and Skin Care sections. Its tasks and logs stay separate from My work."
    )
    planner = st.components.v2.component(
        "teen_planner",
        html='<div id="planner"></div>',
        css=(ROOT / "theme.css").read_text(),
        js=(ROOT / "planner.js").read_text(),
    )
    planner(
        data={
            "art": art,
            "grade": grade,
            "zip": b64encode(archive.getvalue()).decode(),
        },
        key="teen",
    )
