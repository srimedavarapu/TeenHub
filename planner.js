export default function ({ parentElement, data }) {
  const root = parentElement.querySelector("#planner");
  const icons = {
    Today: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    Week: "M3 5h18v16H3zM7 3v5m10-5v5M3 11h18",
    Goals:
      "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 12h.1",
    check: "M4 12l5 5L20 6",
    plus: "M12 4v16M4 12h16",
    close: "M5 5l14 14M19 5 5 19",
    left: "M15 5l-7 7 7 7",
    right: "M9 5l7 7-7 7",
    progress: "M12 2a10 10 0 1 0 10 10H12zM16 2v6h6a9 9 0 0 0-6-6",
    timer:
      "M21 14a9 9 0 1 1-18 0 9 9 0 1 1 18 0M10 2h4m-2 3V2m7 6 2-2m-9 8 3-4",
    reset: "M4 5v6h6M4 11a8 8 0 1 1 1 6",
    play: "M6 3l14 9-14 9z",
    pause: "M8 4v16m8-16v16",
    star: "M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z",
  };
  const ic = (k, n = 18) =>
    `<svg width="${n}" height="${n}" fill="${k === "star" ? "#ffe178" : "none"}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`;
  const esc = (x) =>
    String(x)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll('"', "&quot;");
  const pad = (n) => String(n).padStart(2, "0");
  const iso = (d) =>
    [d.getFullYear(), pad(d.getMonth() + 1), pad(d.getDate())].join("-");
  const date = (d) => new Date(d + "T12:00:00");
  const shift = (d, n) => {
    let a = date(d);
    a.setDate(a.getDate() + n);
    return iso(a);
  };
  const fmt = (d, o = { weekday: "long", month: "long", day: "numeric" }) =>
    date(d).toLocaleDateString("en-US", o);
  const today = () => iso(new Date());
  let selected = today(),
    page = "Today",
    persistent = true;
  const key = "teen-success-v1";
  const cats = ["School", "Health", "Creative", "Personal", "Service"];
  const starter = [
    ["Review the circulatory system", "School", "09:00", 0, "a", true],
    ["Morning stretch", "Health", "10:30", 0, "b", true],
    ["Finish algebra worksheet", "School", "14:00", 0, "a"],
    ["Swim team practice", "Health", "16:30", 0, "b"],
    ["Draft a Model UN speech", "Personal", "20:00", 0, ""],
    ["Check magnet application dates", "School", "15:00", 1, "a"],
    ["Stretch after school", "Health", "17:00", 2, "b"],
    ["Pack goggles for practice", "Health", "16:00", 1, "b"],
  ];
  let s = {
    name: "Alex",
    tasks: starter.map(([title, cat, time, offset, goal, done], i) => ({
      title,
      cat,
      time,
      day: shift(selected, offset),
      goal,
      done: !!done,
      id: "t" + i,
      sample: true,
    })),
    goals: [
      { id: "a", title: "Prepare for magnet school", sample: true },
      { id: "b", title: "Train for swim season", sample: true },
    ],
    seconds: 1500,
    end: 0,
  };
  try {
    const saved = localStorage.getItem(key);
    if (saved) {
      const old = JSON.parse(saved);
      if (!old.hub) {
        old.tasks = old.tasks.map((t) =>
          t.sample ? s.tasks.find((x) => x.id === t.id) || t : t,
        );
        old.goals = old.goals.map((g) =>
          g.sample ? s.goals.find((x) => x.id === g.id) || g : g,
        );
      }
      s = old;
    }
  } catch {
    persistent = false;
  }
  function save() {
    try {
      localStorage.setItem(key, JSON.stringify(s));
    } catch {
      persistent = false;
    }
  }
  const byDay = (d) =>
    s.tasks
      .filter((t) => t.day === d)
      .sort((a, b) => (a.time || "z").localeCompare(b.time || "z"));
  const count = (list) => list.filter((t) => t.done).length;
  const percent = (list) =>
    list.length ? Math.round((100 * count(list)) / list.length) : 0;
  const time = (t) =>
    t
      ? new Date("2000-01-01T" + t).toLocaleTimeString("en-US", {
          hour: "numeric",
          minute: "2-digit",
        })
      : "Anytime";
  const btn = (action, label, cls = "", value = "", aria = "") =>
    `<button type="button" class="${cls}" data-do="${action}" data-value="${value}" ${aria ? 'aria-label="' + esc(aria) + '"' : ""}>${label}</button>`;
  const newTask = (day, goal = "") =>
    btn("new", ic("plus") + "Add task", "primary", day + "|" + goal);
  function tasks(list) {
    return (
      list
        .map(
          (t) =>
            `<div class="task ${t.done ? "done" : ""}">${btn("toggle", t.done ? ic("check", 15) : "", "check", t.id, (t.done ? "Reopen " : "Complete ") + t.title)}${btn("edit", esc(t.title), "name", t.id)}<span class="tag ${t.cat}">${t.cat}</span><span class="time">${time(t.time)}</span></div>`,
        )
        .join("") || '<p class="empty">Nothing scheduled yet.</p>'
    );
  }
  function goal(g, full) {
    const list = s.tasks
      .filter((t) => t.goal === g.id)
      .sort((a, b) => a.day.localeCompare(b.day));
    return `<div class="goal"><div class="row">${btn("goal", esc(g.title), "grow", g.id)}<small>${count(list)} / ${list.length} tasks</small></div><div class="track"><div style="width:${percent(list)}%"></div></div>
 ${full ? `<div class="space">${list.map((t) => `<small>${fmt(t.day)}</small>${tasks([t])}`).join("")}<div class="row space">${btn("goal", "Edit goal", "link", g.id)}${newTask(today(), g.id)}</div></div>` : ""}</div>`;
  }
  function sidebar(list) {
    return `<aside><section class="card"><h2>${ic("progress", 22)}Daily progress</h2><div class="group progress"><div class="ring" style="--pct:${percent(list)}%"><b>${percent(list)}%</b></div><div><h3>${count(list)} of ${list.length} tasks done</h3><small>${!list.length ? "Add your first task." : count(list) === list.length ? "All done for the day!" : count(list) ? "Keep it up!" : "Pick one to start."}</small></div></div></section>
 <section class="card timer"><h2>${ic("timer", 22)}Focus timer</h2><div class="row space"><div class="clock"></div><div class="group">${btn("reset", ic("reset", 21), "arrow", "", "Reset timer")}${btn("timer", s.end ? ic("pause") + "Pause" : ic("play") + (s.seconds < 1500 && s.seconds ? "Resume" : "Start"), "dark")}</div></div></section>
 <section class="card"><div class="row"><h2>${ic("Goals", 22)}My goals</h2>${btn("nav", "View all " + ic("right", 15), "link", "Goals")}</div>${
   s.goals
     .slice(0, 3)
     .map((g) => goal(g, false))
     .join("") || btn("goal", "Add goal", "soft space")
 }</section></aside>`;
  }
  Object.assign(icons, {
    Medicine:
      "M4 3v6a5 5 0 0 0 10 0V3M4 3h2m6 0h2M9 14v2a5 5 0 0 0 10 0v-3m3-3a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    Research: "M8 3h8M10 3v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8",
    "Model UN":
      "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20",
    Magnet: "M2 9l10-6 10 6-10 5zM6 12v6q6 4 12 0v-6m4-3v9",
    Volunteer: "M12 21 3 12C-3 4 7 0 12 7c5-7 15-3 9 5z",
    Fitness:
      "M4 7l-2 2 5 5 2-2M6 4l-2 2 6 6 2-2zM18 20l2-2-6-6-2 2zM20 17l2-2-5-5-2 2M9 9l6 6",
    "Skin Care": "M12 2S4 11 4 15a8 8 0 0 0 16 0c0-4-8-13-8-13M8 15q0 3 3 3",
    bolt: "M14 2 4 14h7l-1 8 10-13h-7z",
    settings:
      "M3 6h4m4 0h10M3 18h10m4 0h4M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  });
  const tabs = [
    "Today",
    "Week",
    "Goals",
    "Medicine",
    "Magnet",
    "Research",
    "Model UN",
    "Volunteer",
    "Fitness",
    "Skin Care",
  ];
  const labels = {
    Today: "Dashboard",
    Week: "Weekly plan",
    Goals: "My goals",
    Medicine: "Future doctor",
    Magnet: "Magnet prep",
    Research: "Research",
    Volunteer: "Volunteering",
  };
  const desc = {
    Medicine:
      "Explore medicine through swimming, science and community service.",
    Magnet: "Compare high schools and plan your applications with a parent.",
    Research: "Turn a question into a short, well-sourced project.",
    "Model UN":
      "Practice research, public speaking and negotiation before high school.",
    Volunteer: "Log service hours and track what your school has approved.",
    Fitness: "Keep a swim and exercise journal. Rest days count, too.",
    "Skin Care": "Build a simple routine for school days and pool days.",
  };
  s.hub ??= { logs: [], skin: {}, target: 0, theme: {} };
  const h = s.hub;
  const logs = (kind) =>
    h.logs
      .filter((x) => x.kind === kind)
      .sort((a, b) => (b.date || "").localeCompare(a.date || ""));
  const sum = (arr, key) =>
    Math.round(arr.reduce((n, r) => n + Number(r[key] || 0), 0) * 100) / 100;
  const recent = (arr, n = 0) =>
    arr.filter(
      (r) => r.date >= shift(today(), -6 - n) && r.date <= shift(today(), -n),
    );
  const approved = () =>
    sum(
      logs("Volunteer").filter((r) => r.status === "Confirmed"),
      "hours",
    );
  const swim = (n) =>
    recent(logs("Fitness"), n).filter((r) => r.type === "Swimming");
  const checks = () =>
    Object.values(h.skin[today()] || {}).filter(Boolean).length;
  const cssVars = { accent: "#3257cc", banner: "#142852", canvas: "#f4f6fb" };
  const metrics = () =>
    '<div class="metrics">' +
    [
      ["Volunteer", approved() + " h", "Confirmed service"],
      ["Fitness", sum(swim(0), "minutes") + " min", "Swim · last 7 days"],
      ["Magnet", logs("Magnet").length, "Schools to compare"],
      ["Skin Care", checks() + " / 3", "Routines today"],
    ]
      .map(([k, n, label]) =>
        btn(
          "nav",
          '<span class="symbol">' +
            ic(k, 21) +
            "</span><span><strong>" +
            n +
            "</strong><small>" +
            label +
            "</small></span>",
          "metric",
          k,
        ),
      )
      .join("") +
    "</div>";
  const card = (title, body) =>
    '<section class="card"><h2>' + title + "</h2>" + body + "</section>";
  const para = (t) => '<p class="note">' + t + "</p>";
  const table = (heads, rows) =>
    '<div class="scroll"><table><thead><tr>' +
    heads.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>";
  const commonDate = ["date", "Date", "date"];
  const schema = {
    Magnet: [
      ["title", "School or program"],
      ["date", "Application deadline", "due"],
      ["requirements", "Eligibility and required materials"],
      ["science", "Science courses and research opportunities"],
      ["clubs", "Swim team and Model UN"],
      ["travel", "One-way commute in minutes", "number"],
      ["source", "Official admissions page or counselor notes"],
      [
        "status",
        "Application stage",
        ["Exploring", "Preparing", "Submitted", "Decision received"],
      ],
    ],
    Research: [
      ["title", "Research question"],
      commonDate,
      ["source", "Source title or URL"],
      ["note", "What did you learn in your own words?"],
      ["next", "What is still unclear?"],
    ],
    "Model UN": [
      ["title", "Country and committee"],
      commonDate,
      ["issue", "Issue and source"],
      ["position", "Country position"],
      ["next", "Proposal and potential allies"],
    ],
    Volunteer: [
      ["title", "Organization or activity"],
      commonDate,
      ["hours", "Hours served", "hours"],
      ["status", "School credit", ["Pending", "Confirmed", "Not eligible"]],
      ["note", "What did you contribute?"],
    ],
    Fitness: [
      ["title", "Session name"],
      commonDate,
      [
        "type",
        "Activity",
        ["Swimming", "Strength", "Walking", "Running", "Mobility", "Other"],
      ],
      ["minutes", "Active minutes", "minutes"],
      ["distance", "Swim distance in meters, optional", "number"],
      ["note", "How did it feel?"],
    ],
    Medicine: [
      ["title", "Career or experience"],
      commonDate,
      ["note", "What interested you?"],
      ["next", "Question for a mentor"],
    ],
  };
  const nouns = {
    Magnet: "school",
    Research: "research note",
    "Model UN": "position brief",
    Volunteer: "service entry",
    Fitness: "workout",
    Medicine: "reflection",
  };
  function record(id) {
    const r = h.logs.find((x) => x.id === id);
    const html = schema[page]
      .map(([name, label, type]) => {
        const val = r?.[name] ?? (type === "date" ? today() : "");
        if (name === "title") return field(label, val);
        const control = Array.isArray(type)
          ? '<select name="' +
            name +
            '">' +
            options(
              type.map((v) => [v, v]),
              val,
            ) +
            "</select>"
          : type
            ? '<input name="' +
              name +
              '" value="' +
              esc(val) +
              '" ' +
              (type === "date"
                ? 'type="date" required max="' + today() + '"'
                : type === "due"
                  ? 'type="date"'
                  : type === "hours"
                    ? 'type="number" min="0.01" max="24" step="0.01" required'
                    : type === "minutes"
                      ? 'type="number" min="1" max="1440" required'
                      : 'type="number" min="0"') +
              ">"
            : '<textarea maxlength="1400" name="' +
              name +
              '">' +
              esc(val) +
              "</textarea>";
        return (
          '<label data-field="' + name + '">' + label + control + "</label>"
        );
      })
      .join("");
    modal(
      (r ? "Edit " : "Add ") + nouns[page],
      html,
      "Save",
      (f) => {
        if (page === "Fitness" && f.type !== "Swimming") f.distance = "";
        if (r) Object.assign(r, f);
        else h.logs.push({ ...f, id: crypto.randomUUID(), kind: page });
      },
      r ? btn("deleteLog", "Delete", "danger", id) : "",
    );
    const dialog = root.querySelector("dialog");
    dialog.scrollTop = 0;
    if (page === "Fitness") {
      const field = dialog.querySelector("[name=type]");
      field.onchange = () =>
        (dialog.querySelector("[data-field=distance]").hidden =
          field.value !== "Swimming");
      field.onchange();
    }
  }
  const pretty = (r, key) =>
    key === "date" && r.date
      ? fmt(r.date, { year: "numeric", month: "short", day: "numeric" })
      : esc(r[key] || "—");
  function journal() {
    const rows = logs(page);
    const title = {
      Magnet: "School comparison",
      Research: "Project notebook",
      "Model UN": "Position briefs",
      Volunteer: "Service log",
      Fitness: "Training log",
      Medicine: "Career journal",
    }[page];
    const head =
      '<div class="row"><h2>' +
      title +
      "</h2>" +
      btn("record", ic("plus") + "Add " + nouns[page], "primary") +
      "</div>";
    let content = para(
      page === "Magnet"
        ? "Add two or more programs to compare them side by side. Confirm deadlines and eligibility with each school."
        : "Your saved entries will appear here.",
    );
    if (rows.length)
      content =
        page === "Magnet"
          ? table(
              [
                "Compare",
                ...rows.map((x) => btn("record", esc(x.title), "link", x.id)),
              ],
              schema.Magnet.slice(1).map(([key, l]) => [
                l,
                ...rows.map((r) => pretty(r, key)),
              ]),
            )
          : rows
              .map(
                (r) =>
                  "<details><summary>" +
                  esc(r.title) +
                  " · " +
                  pretty(r, "date") +
                  (r.hours
                    ? " · " + r.hours + " h · " + esc(r.status)
                    : r.minutes
                      ? " · " + r.minutes + " min"
                      : "") +
                  "</summary>" +
                  schema[page]
                    .slice(2)
                    .filter(([key]) => r[key])
                    .map(
                      ([key, l]) =>
                        '<p class="note"><b>' +
                        l +
                        "</b><br>" +
                        pretty(r, key) +
                        "</p>",
                    )
                    .join("") +
                  btn("record", "Edit entry", "link space", r.id) +
                  "</details>",
              )
              .join("");
    return (
      '<section class="card">' +
      head +
      content +
      (rows.length ? btn("csv", "Export CSV", "link space") : "") +
      "</section>"
    );
  }
  const ideas = {
    Medicine: [
      "Ask a pediatrician how they explain a diagnosis to a kid",
      "Make a diagram showing how the heart and lungs work together",
      "Compare two careers with the school counselor",
    ],
    Magnet: [
      "Check district application dates and residency rules",
      "Ask about math prerequisites and entrance exams",
      "Compare open houses with swim practice times",
      "Request any required recommendations early",
    ],
    Research: [
      "Choose a question about swimming and health",
      "Compare two reliable sources and note their dates",
      "Make a one-page poster and ask a science teacher for feedback",
    ],
    "Model UN": [
      "Ask the high school adviser about beginner conferences",
      "Read a country profile and a UN report on clean water",
      "Practice a 60-second opening speech",
      "Write a resolution clause with a classmate",
    ],
    Volunteer: [
      "Ask the school which service hours qualify",
      "Ask the swim coach about supervised meet setup",
      "Check the library’s minimum age for reading buddies",
    ],
    Fitness: [
      "Pack swim gear and a water bottle",
      "Plan a recovery day with the coach",
    ],
  };
  const prompts = [];
  function suggestions() {
    prompts.length = 0;
    return card(
      "Add to your plan",
      ideas[page]
        .map((t) => {
          prompts.push(t);
          const existing = s.tasks.find((x) => x.title === t);
          return (
            '<div class="row line"><span>' +
            t +
            "</span>" +
            (existing
              ? btn(
                  "edit",
                  existing.done
                    ? "Done"
                    : fmt(existing.day, { month: "short", day: "numeric" }),
                  "link",
                  existing.id,
                )
              : btn(
                  "suggest",
                  ic("plus"),
                  "arrow",
                  prompts.length - 1,
                  "Schedule " + t,
                )) +
            "</div>"
          );
        })
        .join(""),
    );
  }
  function skin() {
    const day = h.skin[today()] || {};
    const routines = [
      [
        "Morning",
        "Wash gently, moisturize and use broad-spectrum, water-resistant SPF 30+ on exposed skin before going outside.",
      ],
      [
        "After swimming",
        "Rinse chlorine off with fresh water. Pat dry and moisturize. Reapply sunscreen before going back outside.",
      ],
      [
        "Evening",
        "Use a gentle cleanser, then a fragrance-free moisturizer. Avoid scrubs and picking at spots.",
      ],
    ];
    const totals = (n) =>
      routines.map(
        (_, i) =>
          recent(
            Object.keys(h.skin).map((date) => ({ date })),
            n,
          ).filter((x) => h.skin[x.date][i]).length,
      );
    return (
      card(
        "Today’s routine",
        para(
          "Check off what applies today. Skip the pool step on non-swim days.",
        ) +
          routines
            .map(
              ([title, text], i) =>
                '<div class="line group ' +
                (day[i] ? "done" : "") +
                '">' +
                btn("skin", day[i] ? ic("check", 16) : "", "check", i, title) +
                "<div><h3>" +
                title +
                "</h3>" +
                para(text) +
                "</div></div>",
            )
            .join(""),
      ) +
      card(
        "Routine check-ins",
        table(
          ["Routine", "Last 7 days", "Previous 7 days"],
          routines.map(([t], i) => [t, totals(0)[i], totals(7)[i]]),
        ) +
          para(
            "These are check-ins, not a skin health score. If irritation persists or acne is painful, ask a parent and pediatrician for help.",
          ),
      )
    );
  }
  function hubPage() {
    if (page === "Skin Care") return skin();
    let first = "",
      info = "";
    if (page === "Fitness") {
      const a = (n) => [
        sum(swim(n), "minutes"),
        sum(swim(n), "distance"),
        sum(recent(logs(page), n), "minutes"),
        recent(logs(page), n).length,
      ];
      first = card(
        "Training comparison",
        table(
          ["Activity", "Last 7 days", "Previous 7 days"],
          [
            "Swim minutes",
            "Swim meters logged",
            "All active minutes",
            "Sessions",
          ].map((t, i) => [t, a(0)[i], a(7)[i]]),
        ),
      );
      info =
        "Use the totals to notice patterns. More is not always better. Swim with supervision, learn lifting technique with a qualified coach and tell an adult if something hurts.";
    }
    if (page === "Volunteer") {
      const done = approved(),
        pending = sum(
          logs(page).filter((x) => x.status === "Pending"),
          "hours",
        );
      first = card(
        "School credit",
        '<div class="row space"><h3>' +
          done +
          " h confirmed" +
          (h.target ? " of " + h.target + " h" : "") +
          "</h3>" +
          btn("target", h.target ? "Edit target" : "Set target", "soft") +
          "</div>" +
          (h.target
            ? '<div class="track"><div style="width:' +
              Math.min(100, (100 * done) / h.target) +
              '%"></div></div>'
            : "") +
          para(
            pending +
              " h pending. " +
              (h.target
                ? Math.max(0, Math.round((h.target - done) * 100) / 100) +
                  " h left to confirm."
                : "Enter the requirement from your school."),
          ),
      );
      info =
        "At 13, check minimum ages and supervision with a parent. Keep signed forms separately. Mark hours confirmed only after the school accepts them.";
    }
    if (page === "Medicine") {
      first = card(
        "Three ways to work in medicine",
        table(
          ["Career", "What you might do", "Try this in 8th grade"],
          [
            [
              "Pediatrician",
              "Help children stay healthy",
              "Explain how vaccines work in plain language.",
            ],
            [
              "Sports medicine physician",
              "Help athletes recover and return to sport",
              "Ask a coach how swimmers protect their shoulders.",
            ],
            [
              "Dermatologist",
              "Care for skin, hair and nails",
              "Compare sunscreen labels for outdoor swimming.",
            ],
          ],
        ),
      );
      info =
        "A possible US path starts with high school science, math and writing. College prerequisites, medical school and residency come later. For now, follow your curiosity and practice listening.";
    }
    if (page === "Magnet")
      info =
        "Compare the daily experience as well as admissions. Ask about lab time, transportation after practice and whether freshmen can join Model UN. Click a school name to update its details.";
    if (page === "Research")
      info =
        "Starter question: How does swimming affect the skin barrier? Find two articles through MedlinePlus and the American Academy of Dermatology. Compare their advice, cite each source and flag what you still wonder about.";
    if (page === "Model UN")
      info =
        "Try a World Health Assembly simulation on clean drinking water. Pick a country, summarize its priorities, and propose one practical action. Explain who would help and how you would measure success.";
    return (
      '<div class="grid inner"><div>' +
      first +
      journal() +
      (page === "Medicine"
        ? card(
            "Which activity fits this week?",
            table(
              ["Activity", "Skill to practice", "A small first step"],
              [
                [
                  "Research",
                  "Evaluate evidence",
                  "Spend 20 minutes checking who wrote a health article and when.",
                ],
                [
                  "Model UN",
                  "Explain a policy",
                  "Record a one-minute speech on access to clean water and listen back.",
                ],
                [
                  "Volunteering",
                  "Listen and help",
                  "With a parent, ask a local library about one supervised shift.",
                ],
                [
                  "Swimming",
                  "Teamwork",
                  "Ask the coach how to welcome new swimmers.",
                ],
              ],
            ),
          )
        : "") +
      "</div><div>" +
      card(
        page === "Medicine" ? "The road to medicine" : "Getting started",
        para(info) +
          ({
            Research:
              '<p class="space"><a href="https://medlineplus.gov/" target="_blank" rel="noopener noreferrer">MedlinePlus</a> · <a href="https://www.aad.org/public" target="_blank" rel="noopener noreferrer">American Academy of Dermatology</a></p>',
            Medicine:
              '<p class="space"><a href="https://students-residents.aamc.org/" target="_blank" rel="noopener noreferrer">Explore medicine with the AAMC</a></p>',
            "Model UN":
              '<p class="space"><a href="https://www.un.org/en/mun" target="_blank" rel="noopener noreferrer">UN guide to Model UN</a></p>',
          }[page] || ""),
      ) +
      suggestions() +
      "</div></div>"
    );
  }

  function render() {
    const list = byDay(selected),
      isToday = selected === today();
    const week = Array.from({ length: 7 }, (_, i) =>
      shift(selected, i - ((date(selected).getDay() + 6) % 7)),
    );
    const range =
      fmt(week[0], { month: "short", day: "numeric" }) +
      " – " +
      fmt(week[6], { month: "short", day: "numeric", year: "numeric" });
    const weekHeader = `<div class="row"><h2>${range}</h2><div class="group">${btn("prev", ic("left"), "arrow", "", "Previous week")}${btn("next", ic("right"), "arrow", "", "Next week")}</div></div>`;
    const heading =
      page === "Goals"
        ? "My goals"
        : page === "Week"
          ? "My week"
          : isToday
            ? "Hey, " + esc(s.name) + "!"
            : fmt(selected, { weekday: "long" });
    const sub =
      page === "Goals"
        ? "Break a goal into tasks and track each step."
        : page === "Week"
          ? count(week.flatMap(byDay)) +
            " of " +
            week.flatMap(byDay).length +
            " tasks done this week."
          : !list.length
            ? "What would you like to do?"
            : list.length === count(list)
              ? "You finished every task. Enjoy the break!"
              : `You have ${list.length - count(list)} task${list.length - count(list) === 1 ? "" : "s"} left ${isToday ? "today" : "for this day"}.`;
    let main;
    if (page === "Today")
      main = `<div class="grid"><div><section class="card">${weekHeader}<div class="days">${week.map((d) => btn("day", fmt(d, { weekday: "short" }) + "<b>" + date(d).getDate() + '</b><i style="opacity:' + (byDay(d).length ? 1 : 0) + '"></i>', d === selected ? "selected" : "", d, fmt(d))).join("")}</div></section><section class="card"><div class="row"><h2>${isToday ? "Today’s tasks" : "Tasks"}</h2>${newTask(selected)}</div>${tasks(list)}</section></div>${sidebar(list)}</div>`;
    else if (page === "Week")
      main =
        `<section class="card">${weekHeader}</section>` +
        week
          .map(
            (d) =>
              `<section class="card"><div class="row">${btn("day", fmt(d), "link", d)}${newTask(d)}</div>${tasks(byDay(d))}</section>`,
          )
          .join("");
    else
      main =
        `<section class="card"><div class="row"><h2>Goals and tasks</h2>${btn("goal", ic("plus") + "Add goal", "primary")}</div></section>` +
        s.goals
          .map((g) => '<section class="card">' + goal(g, true) + "</section>")
          .join("");
    if (desc[page]) main = hubPage();
    for (const [name, val] of Object.entries(cssVars))
      root.style.setProperty("--" + name, h.theme[name] || val);
    root.innerHTML = `<div class="shell"><header><div class="brand group"><span class="logo">${ic("bolt", 26)}</span>Teen Hub</div>
 <nav>${tabs.map((n, i) => ([0, 3, 8].includes(i) ? '<div class="cap">' + { 0: "Planner", 3: "My future", 8: "Wellness" }[i] + "</div>" : "") + btn("nav", ic(n, 20) + (labels[n] || n), page === n ? "on" : "", n)).join("")}</nav><select id="sections" aria-label="All sections">${options(
   tabs.map((n) => [n, labels[n] || n]),
   page,
 )}</select>
 ${btn("profile", ic("settings", 20) + "Personalize", "prefs")}</header>
 <main class="wrap"><div class="row top"><h2>${labels[page] || page}</h2><div class="group"><small>Grade ${data.grade}</small>${btn("profile", esc(s.name.slice(0, 1).toUpperCase()), "avatar", "", "Planner settings")}</div></div>
 <section class="hero"><div><div class="date">${ic("Week", 17)}${fmt(page === "Today" ? selected : today(), { weekday: "long", month: "long", day: "numeric", year: "numeric" })}</div><h1>${desc[page] ? labels[page] || page : heading}</h1><p>${desc[page] || sub}</p></div>${data.art}</section>${page === "Today" ? metrics() : ""}${main}
 <footer class="row"><span>${persistent ? "Saved in this browser" : "Storage unavailable. Changes will be lost on reload."}</span>${[...s.tasks, ...s.goals].some((t) => t.sample) ? btn("clear", "Clear sample entries", "link") : ""}<a href="data:application/zip;base64,${data.zip}" download="Teen-Hub.zip">Download source</a></footer></main></div><dialog></dialog>`;
    tick();
  }
  function tick() {
    const clock = root.querySelector(".clock");
    const left = s.end
      ? Math.max(0, Math.ceil((s.end - Date.now()) / 1000))
      : s.seconds;
    if (s.end && !left) {
      s.end = 0;
      s.seconds = 0;
      save();
      if (clock) {
        root.querySelector("[data-do=timer]").innerHTML = ic("play") + "Start";
      }
    }
    if (clock)
      clock.textContent = left
        ? pad(Math.floor(left / 60)) + ":" + pad(left % 60)
        : "Done!";
  }
  function modal(title, body, label, callback, extra = "") {
    const box = root.querySelector("dialog");
    box.innerHTML = `<div class="row"><h2>${title}</h2>${btn("close", ic("close"), "arrow", "", "Close")}</div><form><div class="space">${body}</div><div class="row space">${extra || btn("close", "Cancel")}<button class="primary">${label}</button></div></form>`;
    box.querySelector("form").onsubmit = (e) => {
      e.preventDefault();
      const form = Object.fromEntries(new FormData(e.target));
      if (form.title !== undefined && !form.title.trim()) return;
      callback(form);
      box.close();
      save();
      render();
    };
    if (!box.open) box.showModal();
  }
  const field = (label, value, max = 90) =>
    `<label>${label}<input name="title" required pattern=".*\\S.*" maxlength="${max}" value="${esc(value)}"></label>`;
  const options = (items, value) =>
    items
      .map(
        ([v, n]) =>
          `<option value="${v}" ${value === v ? "selected" : ""}>${esc(n)}</option>`,
      )
      .join("");
  function edit(isGoal, id, day, goalId) {
    const list = isGoal ? s.goals : s.tasks;
    const item = list.find((t) => t.id === id);
    const noun = isGoal ? "goal" : "task";
    const body =
      field(
        isGoal ? "What do you want to achieve?" : "Task name",
        item?.title || "",
      ) +
      (isGoal
        ? ""
        : `
 <label>Category<select name="cat">${options(
   cats.map((x) => [x, x]),
   item?.cat,
 )}</select></label>
 <div class="group"><label class="grow">Date<input type="date" required min="1900-01-01" max="2200-12-31" name="day" value="${item?.day || day}"></label><label class="grow">Time (optional)<input type="time" name="time" value="${item?.time || ""}"></label></div>
 <label>Link to a goal<select name="goal">${options([["", "No goal"], ...s.goals.map((g) => [g.id, g.title])], item?.goal ?? goalId)}</select></label>`);
    modal(
      (item ? "Edit " : "Add ") + noun,
      body,
      item ? "Save changes" : "Add " + noun,
      (f) => {
        f.title = f.title.trim();
        if (item) Object.assign(item, f, { sample: false });
        else list.push({ ...f, id: crypto.randomUUID(), done: false });
        if (!isGoal && page !== "Goals") selected = f.day;
      },
      item
        ? btn(isGoal ? "removeGoal" : "removeTask", "Delete", "danger", id)
        : "",
    );
  }
  root.onchange = (e) => {
    if (e.target.id === "sections")
      root.querySelector('nav [data-value="' + e.target.value + '"]').click();
  };
  root.onclick = (e) => {
    const b = e.target.closest("[data-do]");
    if (!b) return;
    const { do: k, value: v } = b.dataset;
    if (k === "close") return root.querySelector("dialog").close();
    if (k === "record") return record(v);
    if (k === "deleteLog")
      return modal(
        "Delete entry?",
        "This will remove it from your journal and comparisons.",
        "Delete",
        () => (h.logs = h.logs.filter((x) => x.id !== v)),
      );
    if (k === "skin") {
      const day = (h.skin[today()] ??= {});
      day[v] = !day[v];
    }
    if (k === "target")
      return modal(
        "Volunteer hours",
        '<label>School requirement in hours<input type="number" required min="0" step="0.01" name="hours" value="' +
          h.target +
          '"></label>',
        "Save",
        (f) => (h.target = Number(f.hours)),
      );
    if (k === "suggest") {
      edit(false, "", today(), "");
      const form = root.querySelector("dialog form");
      form.elements.title.value = prompts[+v];
      form.elements.cat.value =
        page === "Fitness"
          ? "Health"
          : page === "Volunteer"
            ? "Service"
            : "School";
      return;
    }
    if (k === "csv") {
      const columns = schema[page];
      const quote = (x) =>
        '"' +
        (/^[=+@\-\s]/.test(x) ? "'" : "") +
        String(x).replaceAll('"', '""') +
        '"';
      const text = [
        columns.map((x) => x[1]),
        ...logs(page).map((r) => columns.map(([key]) => r[key] || "")),
      ]
        .map((row) => row.map(quote).join(","))
        .join("\r\n");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([text], { type: "text/csv;charset=utf-8" }),
      );
      a.download = page + ".csv";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 3000);
      return;
    }
    if (k === "profile") {
      modal(
        "Personalize Teen Hub",
        field("Nickname", s.name, 22) +
          '<label>Theme colors from a CSS file<input name="css" type="file" accept=".css"></label><small>Only six-digit hex colors for --accent, --banner and --canvas are imported. Other CSS is ignored.</small><p class="space"><a download="ocean.css" href="data:text/css;charset=utf-8,' +
          encodeURIComponent(
            ":root { --accent: #036c74; --banner: #073a48; --canvas: #eff8f6; }",
          ) +
          '">Download sample CSS</a></p><p id="result"></p><div class="space">Saved on this browser profile only. Avoid private health information and full names.</div>',
        "Save",
        (f) => {
          s.name = f.title.trim();
          h.theme = theme;
        },
        btn("default", "Reset colors", "link"),
      );
      let theme = { ...h.theme };
      const box = root.querySelector("dialog"),
        input = box.querySelector("[name=css]"),
        result = box.querySelector("#result");
      box.querySelector("[data-do=default]").onclick = () => {
        theme = {};
        input.value = "";
        result.textContent = "Default colors selected. Save to apply.";
      };
      input.onchange = async () => {
        const file = input.files[0];
        if (!file) return;
        if (file.size > 50000) {
          result.textContent = "Choose a CSS file smaller than 50 KB.";
          return;
        }
        const css = await file.text();
        const pairs = [
          ...css.matchAll(
            /--(accent|banner|canvas)\s*:\s*(#[a-f0-9]{6})\s*(?=[;}]|$)/gi,
          ),
        ];
        if (pairs.length) {
          theme = Object.fromEntries(
            pairs.map((m) => [m[1].toLowerCase(), m[2]]),
          );
          result.textContent = "Colors ready. Save to apply.";
        } else
          result.textContent = "No supported colors found. Try the sample CSS.";
      };
      return;
    }
    if (k === "default") return;
    if (k === "clear")
      return modal(
        "Clear sample entries?",
        "Tasks and goals you created or edited will stay.",
        "Clear examples",
        () => {
          s.tasks = s.tasks.filter((t) => !t.sample);
          s.goals = s.goals.filter((g) => !g.sample);
          s.tasks.forEach((t) => {
            if (!s.goals.some((g) => g.id === t.goal)) t.goal = "";
          });
        },
      );
    if (k === "new") return edit(false, "", ...v.split("|"));
    if (k === "goal" || k === "edit") return edit(k === "goal", v);
    if (k.startsWith("remove"))
      return modal(
        "Delete " + (k === "removeGoal" ? "goal" : "task") + "?",
        k === "removeGoal"
          ? "Linked tasks will stay in your schedule."
          : "This task will leave your schedule.",
        "Delete",
        () => {
          if (k === "removeGoal") {
            s.goals = s.goals.filter((g) => g.id !== v);
            s.tasks.forEach((t) => {
              if (t.goal === v) t.goal = "";
            });
          } else s.tasks = s.tasks.filter((t) => t.id !== v);
        },
      );
    if (k === "nav") {
      page = v;
      if (v === "Today") selected = today();
    }
    if (k === "toggle") {
      const item = s.tasks.find((t) => t.id === v);
      item.done = !item.done;
    }
    if (k === "prev" || k === "next")
      selected = shift(selected, k === "prev" ? -7 : 7);
    if (k === "day") {
      selected = v;
      page = "Today";
    }
    if (k === "reset") {
      s.end = 0;
      s.seconds = 1500;
    }
    if (k === "timer") {
      if (s.end) {
        s.seconds = Math.max(0, Math.ceil((s.end - Date.now()) / 1000));
        s.end = 0;
      } else s.end = Date.now() + (s.seconds || 1500) * 1000;
    }
    save();
    render();
    if (k === "day" || k === "nav") root.scrollIntoView();
  };
  save();
  render();
  const timer = setInterval(tick, 500);
  return () => clearInterval(timer);
}
