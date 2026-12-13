# Teen Hub • AI training project

Use Python 3.12. After extracting the ZIP, run these commands in the project folder.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

## Demo walkthrough

1. Begin with North Brunswick, NJ and grade 8. Select Medicine and Magnet schools. Inspect the live application deadline and test date. Switch between applicant states. Save the suggested project.
2. Change the grade to 10 and choose Writing & debate. Check the JFK contest page. Change town to compare coverage. The app does not infer a student's district or eligibility.
3. Open My work, type a response, review the rubric, mark it complete and download a copy. Open Daily SAT to score original questions. Compare Latest with For my interests under Headlines.
4. Use Planner for browser-local weekly tasks, volunteering, fitness, skin care and goal tracking.

## How recommendations work

The profile filters curated opportunities by interests, location and grade. For personalized article and library-event order, the Python code tokenizes titles and computes TF-IDF vectors for each candidate and an interest query. Cosine similarity ranks matches. Publication date breaks news ties. This is a content-based information retrieval example. No generative model, third-party AI service or key is required. Ranking uses titles only and does not verify articles or predict student outcomes.

For evaluation, label the first five stories in each ordering as relevant or irrelevant to a chosen profile. Compare precision at five across profiles. Record when a feed has no matching stories. Review stale dates and changed page formats separately from recommendation relevance.

## Data and limits

Dates and feeds are pulled on demand with a 15-minute cache. Refresh sources requests a new fetch. Extractors support selected official sites, not every school. Source pages can change. Confirm eligibility, times, fees, transportation and availability directly with the provider. Article links lead to independently edited sites and are not screened for age. The optional town news search sends the town and state to Google News. Do not enter a street address or sensitive records.

Profiles, daily answers and My work are held in Streamlit session memory. Download work before leaving. The separate Planner keeps its own data in local storage for this browser and address. Others sharing the browser profile can see it. The source archive excludes student data. Planner colors accept only six-digit hex values for --accent, --canvas and --banner. See ocean.css.

SAT practice is original and unofficial. Ten daily sets of verbal content repeat. Math values are seeded by date. Practice feedback is not an SAT score estimate. Dates use US Eastern time.

## Live local opportunity search

Choose a state first, then type a town name and select it from the list. Set grade, optional age, radius and interests. Click **Find my opportunities** and choose an interest at the top of Explore. The profile remains unchanged until submitted. Switch between North Brunswick, NJ in grade 8 and Austin, TX in grade 10 with Research selected to demonstrate county and grade matching.

* The town index uses the US postal file and US populated places from cities500, adapted from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Names and coordinates were merged by state and town, using the more populous populated place for duplicate names. The directory is a snapshot. Verify the county for towns crossing boundaries or with duplicate names. Distances are approximate great-circle distances from the town center.
* For medicine, research and computer science, the Society for Science directory is searched by state and division. County and statewide territories are matched locally. Directory dates may differ from host requirements. Woodbridge Academy guidance is for Middlesex County, NJ. The North Brunswick library calendar is specific to that town.
* Eventbrite searches receive town, state and topic keywords. The app can query a nearby population center for more candidates. Age and exact grade are not sent to Eventbrite. Event details are filtered locally and cached for ten minutes. Dates use the local event date and ticket cutoff times are displayed in US Eastern time. The official directory is cached for 15 minutes. Use Refresh sources for a new lookup.
* Only a limited set of public listings can be checked per request. Youth wording and clear age or grade ranges affect matching. This is a text filter, not proof of eligibility or an endorsement. Check prices, permission, residency, event status and application instructions with an adult. Direct registration links appear when available. Generic organizer links can require additional steps. No application is submitted automatically.
* Run `python -m unittest test_local` from the project folder for offline eligibility, territory, distance, expiry and ticket availability checks. Network access is required for live results.

## Direct institution listings

Select Institutions after submitting your profile. Try North Brunswick, NJ, grade 8, age 13, 40 miles. Filter by University and Summer programs, then compare the NJIT tracks with Rutgers programs under Plan ahead. Change to grade 10 and age 16 to see how the list changes. Try the Hospital filter for teen volunteering and District for admissions. Open a card’s application instructions to add an assignment to My work.

This tab checks a curated registry of public institutional pages. It does not search every institution in a town. Each listing needs a recognizable program marker. The app reads published notices and application links when available and labels inaccessible or changed pages. A successful page check does not establish that applications are open. Read term dates, fees, residency rules and all organizer requirements. Pages can describe multiple application cycles. Grade and age summaries are manually maintained, and a student's age today may differ from their age at the program start. Program locations use approximate town centers. A county match does not demonstrate school eligibility.

The app requests public pages without sending profile fields to the institution. Application links open externally. Review them with a parent before sharing information. Teen Hub never submits forms. Results are cached for 15 minutes. Use Refresh sources to fetch again.

### Adding approved providers

The project maintainer can edit institutions.csv, then restart the app. Each row describes one unique primary URL. Only use public institution HTTPS URLs reviewed by the maintainer. Do not accept registry uploads from visitors. Use town and state values in towns.json.gz. Set county only for county-wide admissions, otherwise use an empty field. Themes use M for selective schools, S for summer, R for research and V for service. Use numeric grades such as 8-8, ages such as 15-18 or a minimum such as 14, and 0 for unknown age. Marker is stable text on the page. Notices are tilde-separated regular expressions for brief published excerpts. Action matches the label of a program-specific application link. Guide is an optional related page. Review eligibility, steps and actual link destinations each cycle. Run python -m unittest discover from the project folder.
