"""Original, date-seeded practice. No College Board items reproduced."""

from decimal import Decimal, InvalidOperation
from random import Random

import streamlit as st

from sources import SAT, official

WORDS = """infer|draw a conclusion from evidence|We can infer the pool was busy from the full lockers.
mitigate|reduce the severity of|Shade can mitigate the effects of heat.
empirical|based on observations or experiments|The team collected empirical evidence from public records.
substantiate|support with evidence|Two studies substantiate the claim.
ambiguous|open to more than one interpretation|The ambiguous rule confused both teams.
scrutinize|examine closely|Delegates scrutinize the wording of a proposal.
plausible|seemingly reasonable|The judge offered a plausible explanation.
concede|acknowledge a point|The speaker had to concede that costs had risen.
novel|new or unusual|The team tried a novel approach to the puzzle.
corroborate|confirm with independent evidence|The map helped corroborate her account.
prevalent|widespread|Electric bicycles are prevalent in this city.
tentative|subject to change|The coach posted a tentative schedule.
discrepancy|a difference between things expected to agree|A discrepancy appeared between the two tables.
impartial|unbiased|An impartial judge considers both cases.
allocate|set aside for a purpose|We allocate time for revision.
conventional|following common practice|The design challenges conventional wisdom.
illustrate|clarify with an example|The map helps illustrate the trend.
resilient|able to recover after difficulty|The resilient team regrouped after the loss.
undermine|weaken|Missing data can undermine a conclusion.
coherent|logical and consistent|The paragraphs form a coherent argument.
concise|brief and clear|A concise summary fits in two sentences.
analogous|similar in a relevant way|A pump is analogous to the heart in one respect.
advocate|argue in favor of|Students advocate for later start times.
inhibit|hold back|High fees can inhibit participation.
rigorous|careful and thorough|The review followed a rigorous method.
sustain|maintain over time|The club needs funds to sustain its work.
contradict|conflict with|The results contradict the prediction.
diminish|make smaller|Clouds diminish the glare.
feasible|possible to carry out|A small pilot is feasible this month.
compelling|strongly persuasive|The graph presents compelling evidence.""".splitlines()
READ = [
    (
        "Transitions",
        "The city added bike lanes. ___, cycling increased, but the study did not establish what caused the change.",
        "Subsequently",
        "Instead|Nevertheless|For instance",
        "The text shows a sequence in time without establishing cause.",
    ),
    (
        "Boundaries",
        "Both samples were ___ the authors recommended a larger study.",
        "small, so",
        "small,|small however|small so,",
        "A comma and a coordinating conjunction connect two independent clauses.",
    ),
    (
        "Information and ideas",
        "More swimmers attended morning practice after the bus schedule changed. Attendance at evening practice was unchanged. Which claim is supported?",
        "Morning attendance rose.",
        "The bus caused the change.|Evening attendance fell.|Every swimmer used the bus.",
        "Only morning attendance is reported to have risen.",
    ),
    (
        "Craft and structure",
        "The first paragraph presents a theory. The second describes a case that the theory cannot explain. What is the function of the second paragraph?",
        "It identifies a limitation.",
        "It summarizes the first paragraph.|It proves the theory.|It defines a term.",
        "An unexplained case highlights a limit of the theory.",
    ),
    (
        "Agreement",
        "The collection of field notes ___ in a locked cabinet.",
        "belongs",
        "belong|have belonged|are kept",
        "The singular subject is collection, not notes.",
    ),
    (
        "Synthesis",
        "Notes: A sensor weighs 20 g. Its predecessor weighed 50 g. Which sentence best emphasizes the change in weight?",
        "The new sensor weighs 30 g less.",
        "The sensor is new.|Both sensors measure light.|The old model weighed 50 g.",
        "A comparison needs both measurements or their difference.",
    ),
    (
        "Inference",
        "A study surveyed only volunteers from one robotics club. Which limitation matters most when generalizing to all students?",
        "The sample may be unrepresentative.",
        "The club should have met earlier.|All students enjoy robotics.|No survey can be useful.",
        "A single volunteer group may not reflect the larger population.",
    ),
    (
        "Transitions",
        "The trial cost less than expected. ___, it took twice as long as planned.",
        "However",
        "Similarly|Therefore|For example",
        "A benefit contrasts with a drawback.",
    ),
    (
        "Possessives",
        "Two teams submitted posters. Both ___ designs included diagrams.",
        "teams’",
        "team’s|teams|team",
        "The plural teams takes an apostrophe after the s to show possession.",
    ),
    (
        "Purpose",
        "A writer begins with a vivid account of one flooded street, then presents nationwide statistics on flooding. Why introduce the street?",
        "To make a broad issue concrete",
        "To dispute all statistics|To prove flooding has one cause|To list national trends",
        "One local example helps readers visualize a national issue.",
    ),
]


def problems(d):
    r = Random(d.toordinal())
    a, b, x, y = r.sample(range(3, 20), 4)
    n = d.toordinal()
    first = [
        (
            "Algebra",
            f"If {a}x + {b} = {a * x + b}, what is x?",
            x,
            f"Subtract {b}, then divide {a * x} by {a}.",
        ),
        (
            "Linear functions",
            f"A line passes through (0, {b}) and ({x}, {a * x + b}). What is its slope?",
            a,
            f"Rise divided by run is {a * x} ÷ {x}.",
        ),
        (
            "Systems",
            f"If x + y = {x + y} and x − y = {x - y}, what is x?",
            x,
            f"Add the equations to get 2x = {2 * x}.",
        ),
    ][n % 3]
    second = [
        (
            "Quadratics",
            f"What is the larger solution of (x − {a})(x − {b}) = 0?",
            max(a, b),
            f"Each factor can be zero. Compare {a} and {b}.",
        ),
        (
            "Functions",
            f"If f(t) = t² − {b}, what is f({x})?",
            x * x - b,
            f"Square {x} to get {x * x}, then subtract {b}.",
        ),
        (
            "Exponents",
            f"A population starts at {a} and doubles each hour. How many after 4 hours?",
            a * 16,
            f"Multiply {a} by 2⁴ = 16.",
        ),
    ][(n // 2) % 3]
    third = (
        (
            "Percentages",
            f"A club has {20 * x} members. Membership increases by {5 * a}%. What is the new total?",
            20 * x + a * x,
            f"The increase is {a * x}. Add it to {20 * x}.",
        )
        if n % 2
        else (
            "Rates",
            f"A swimmer covers {50 * x} meters in {x} minutes. At the same rate, how far in {b} minutes?",
            50 * b,
            f"The speed is 50 meters per minute. Multiply by {b}.",
        )
    )
    fourth = (
        (
            "Data analysis",
            f"Four values have mean {x + 10}. Three values are {x}, {x + 5} and {x + 15}. Find the fourth.",
            x + 20,
            f"The sum is {4 * x + 40}. Subtract {3 * x + 20}.",
        )
        if n % 3
        else (
            "Probability",
            f"A bag has {a} red and {20 - a} blue chips. What is the probability of drawing red, as a percentage? Enter only the number.",
            a * 5,
            f"Divide {a} by 20 and multiply by 100.",
        )
    )
    fifth = [
        (
            "Geometry",
            f"A right triangle has legs {3 * b} and {4 * b}. Find the hypotenuse.",
            5 * b,
            f"Use the Pythagorean theorem or scale the 3–4–5 triangle by {b}.",
        ),
        (
            "Circles",
            f"A circle has radius {a}. Its area is kπ. Find k.",
            a * a,
            f"Area is πr². Square {a}.",
        ),
        (
            "Trigonometry",
            f"In a right triangle, sin A = 3/5. The hypotenuse is {5 * x}. How long is the side opposite A?",
            3 * x,
            f"Sine equals opposite over hypotenuse. Multiply {5 * x} by 3/5.",
        ),
    ][n % 3]
    return [first, second, third, fourth, fifth]


def numeric(ans, value):
    try:
        return Decimal(ans.strip()) == value
    except (InvalidOperation, ValueError):
        return False


def show(d, grade):
    st.subheader("Daily SAT practice")
    st.caption(f"{d:%A, %B %d}  ·  15–20 minutes  ·  Original practice, unofficial")
    if grade <= 9:
        st.info(
            "Start with the skills you know. For grades 8–9, ask your counselor about the PSAT 8/9. SAT registration can wait."
        )
    tabs = st.tabs(
        ["5 math questions", "Words & reading", "Study plan & dates"],
        on_change="rerun",
        key="satsection",
    )
    day = d.toordinal()
    if tabs[0].open:
        questions = problems(d)
        with st.form(f"math{day}"):
            answers = []
            for i, (topic, prompt, *_) in enumerate(questions):
                st.markdown(f"**{i + 1} · {topic}**")
                answers.append(
                    st.text_input(
                        prompt,
                        key=f"m{day}-{i}",
                        placeholder="Enter a number",
                        max_chars=24,
                    )
                )
            if st.form_submit_button("Check my math", type="primary"):
                st.session_state["math", day] = answers
        if ("math", day) in st.session_state:
            answers = st.session_state["math", day]
            marks = [numeric(v, q[2]) for v, q in zip(answers, questions)]
            st.subheader(f"{sum(marks)} / 5 correct")
            for i, (_, _, val, how) in enumerate(questions):
                st.write(
                    f"{'✅' if marks[i] else '↻'}  {i + 1}. Answer **{val}** · {how}"
                )
    if tabs[1].open:
        st.markdown("#### Three words in context")
        words = [WORDS[(day * 3 + i) % len(WORDS)].split("|") for i in range(3)]
        for word, definition, example in words:
            with st.expander(word.capitalize()):
                st.write(definition.capitalize() + ". " + example)
        st.write("Use all three in a two-sentence summary of a story from Headlines.")
        st.markdown("#### Quick check")
        topic, prompt, correct, wrong, why = READ[day % len(READ)]
        with st.form("reading" + str(day)):
            meaning = st.radio(
                "Which word means “" + words[day % 3][1] + "”?",
                [w[0] for w in words],
                index=None,
            )
            opts = wrong.split("|") + [correct]
            Random(day).shuffle(opts)
            st.caption(topic)
            pick = st.radio(prompt, opts, index=None)
            if st.form_submit_button("Check reading", type="primary"):
                right = words[day % 3][0]
                st.write(f"{int(meaning == right) + int(pick == correct)} / 2 correct")
                st.write(f"**{right.capitalize()}** · {correct}. {why}")
    if tabs[2].open:
        st.markdown("""**Daily** · Five math questions, three words and a reading or writing question. Redo one missed question without the explanation. Short sets rotate every ten days with fresh math values.

**Weekly** · Alternate algebra, advanced math, data analysis and geometry. In reading, rotate evidence, structure, transitions and grammar. Practice with the [official question bank](https://satsuitequestionbank.collegeboard.org/) and [Khan Academy](https://www.khanacademy.org/test-prep/digital-sat).

**Monthly** · Try a timed module or full [Bluebook practice test](https://bluebook.collegeboard.org/students/practice). Review mistakes by skill. Practice using the [Desmos calculator](https://www.desmos.com/testing/collegeboard/digital-sat/graphing).

**Before registering** · Confirm eligibility, accommodations, fees and device requirements with your counselor. [Official registration steps](https://satsuite.collegeboard.org/sat/registration).""")
        dates, when = official(SAT)
        rows = [
            {"SAT date": a, "Register by": b, "Late / changes": c}
            for a, b, c in dates
            if a >= d
        ]
        if rows:
            st.dataframe(rows, hide_index=True)
        else:
            st.warning("No upcoming dates could be confirmed here.")
        st.caption(
            "College Board · "
            + (when or "Live update unavailable")
            + " · Verify cutoff times and late fees."
        )
        st.link_button("Official dates and deadlines", SAT)
