"""Club Ops tools. All examples are fictional. No outbound actions."""

import re
import sqlite3
from datetime import date, timedelta

DOCS = """Handbook | New members join through the campus portal. No dues are required.
Welcome guide | Weekly meetings are Thursdays at 6 pm in the Innovation Lab.
Event recap | The robotics workshop had 48 attendees and cost $360.
Finance guide | Submit receipts to the treasurer within seven days."""
# Description and runnable example form each agent's public help.
TOOLS = {
    "organizer": (
        "Tag, summarize and save club notes. Edit tags by record ID.",
        "Handbook | New members join through the campus portal. No dues are required.\nFinance | Submit workshop receipts by Friday.",
    ),
    "onboarding": (
        "Answer member questions with excerpts from supplied club documents.",
        "When and where are meetings?\n" + DOCS,
    ),
    "statistics": (
        "Chart attendance, turnout and cost per attendee from event records.",
        "Social | 60 | 45 | 180\nWorkshop | 80 | 48 | 360",
    ),
    "event_planner": (
        "Turn a goal, date, headcount and budget into a dated event plan.",
        "Recruit new members | 2027-04-15 | 60 | 450",
    ),
    "calendar": (
        "Find event conflicts and draft next year's calendar on matching weekdays.",
        "Workshop | 2027-04-15 16:00 | 90\nSocial | 2027-04-15 17:00 | 60",
    ),
    "sponsor_finder": (
        "Rank supplied sponsor leads by shared interests and draft a pitch.",
        "Robotics workshop | robotics education | 500\nCircuit Co | robotics education\nTrail Club | outdoors",
    ),
    "fact_checker": (
        "Check a claim against supplied records and flag numerical discrepancies.",
        "The robotics workshop had 60 attendees.\n" + DOCS,
    ),
    "access_audit": (
        "Review account roles for excessive access and stale privileges.",
        "Past chair | former | owner | Drive\nVolunteer | member | admin | Calendar\nTreasurer | officer | editor | Budget",
    ),
    "privacy_guardian": (
        "Flag and mask common contact details, student IDs and labeled secrets in sample text.",
        "Contact demo@example.org. Student ID: 12345678. Password: fictional-only",
    ),
    "data_quality": (
        "Find missing fields, inconsistent rows, duplicate identifiers and invalid emails in a roster.",
        "ID | Role | Email\n01 | President | chair@example.org\n01 | | invalid",
    ),
    "club_setup": (
        "Create a launch checklist, accessible color pairing and club identity brief.",
        "Campus Makers | Build low-cost robots | #135B55 | ⚙",
    ),
}
FORMATS = {
    "organizer": "Source | Note (one per line). Add SAVE on its own first line to keep non-sensitive notes locally. Commands: LIST, TAG id tags, DELETE id.",
    "onboarding": "Question, then one Source | Note per line. With no notes, searches your saved organizer notes.",
    "fact_checker": "Claim, then one Source | Note per line. With no notes, searches your saved organizer notes.",
    "statistics": "Event | RSVPs | Attendees | Cost in dollars",
    "event_planner": "Goal | YYYY-MM-DD | Expected attendees | Budget in dollars",
    "calendar": "Event | YYYY-MM-DD HH:MM | Duration in minutes (same local time zone)",
    "sponsor_finder": "Event | Interest keywords | Ask in dollars, then one Company | Interest keywords per line.",
    "access_audit": "Account alias | former/member/officer | viewer/editor/admin/owner/none | Resource",
    "privacy_guardian": "Paste synthetic text only. Never send actual secrets.",
    "data_quality": "Pipe-separated header then rows. Use a unique ID in column one.",
    "club_setup": "Club name | Mission | #RRGGBB | Icon",
}


def words(s):
    return {
        w.rstrip("s")
        for w in re.findall(r"[a-z0-9]+", s.lower())
        if w
        not in "the a an to and for are do does when where how i is in at of was had what can our".split()
    }


def fields(line, n):
    parts = [p.strip() for p in line.split("|")]
    if len(parts) != n or not all(parts):
        raise ValueError
    return parts


def number(s):
    if not re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", s):
        raise ValueError
    return float(s)


def count(s):
    if not re.fullmatch(r"\d{1,7}", s):
        raise ValueError
    return int(s)


def tags(note):
    groups = {
        "Finance": "dues budget receipts cost reimbursement",
        "Events": "workshop meeting social event",
        "Membership": "join member onboarding recruit",
        "Sponsors": "sponsor partnership donation",
    }
    return (
        ", ".join(k for k, v in groups.items() if words(note) & words(v)) or "General"
    )


def records(kind, lines, user, db):
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT, source TEXT, note TEXT, tags TEXT)"
        )

        def saved():
            return conn.execute(
                "SELECT id,source,note,tags FROM notes WHERE user=? ORDER BY id DESC LIMIT 100",
                (user,),
            ).fetchall()

        if kind == "organizer":
            cmd = lines[0].split(maxsplit=2)
            action = cmd[0].upper()
            if action in ("TAG", "DELETE") and "|" not in lines[0]:
                if action == "TAG" and len(cmd) == 3:
                    result = conn.execute(
                        "UPDATE notes SET tags=? WHERE user=? AND id=?",
                        (cmd[2], user, int(cmd[1])),
                    )
                elif action == "DELETE" and len(cmd) == 2:
                    result = conn.execute(
                        "DELETE FROM notes WHERE user=? AND id=?", (user, int(cmd[1]))
                    )
                else:
                    raise ValueError
                return "Updated." if result.rowcount else "Record not found."
            if lines[0].upper() == "LIST":
                return (
                    "\n".join(f"#{i} [{t}] {s}: {n}" for i, s, n, t in saved())
                    or "No saved records for this sender."
                )
            save = lines[0].upper() == "SAVE"
            out = []
            for line in lines[int(save) :]:
                s, n = fields(line, 2)
                t = tags(n)
                label = "Preview"
                if save:
                    i = conn.execute(
                        "INSERT INTO notes(user,source,note,tags) VALUES(?,?,?,?)",
                        (user, s, n, t),
                    ).lastrowid
                    label = f"Saved #{i}"
                out.append(f'{label} · {s} [{t}] — {n.split(". ")[0][:180]}')
            return "\n".join(out) or FORMATS[kind]
        docs = (
            [fields(l, 2) for l in lines[1:]]
            if len(lines) > 1
            else [(s, n) for _, s, n, _ in saved()]
        )
        query = lines[0]
        ranked = sorted(
            docs, key=lambda d: len(words(query) & words(d[1])), reverse=True
        )
        hits = [(s, n) for s, n in ranked if words(query) & words(n)]
        if not hits:
            return "No matching evidence. Add source notes or ask an officer."
        if kind == "onboarding":
            return "\n".join(f"{n} [{s}]" for s, n in hits[:3])
        norm = lambda s: s.strip().lower().rstrip(".")
        nums = lambda s: re.findall(r"\d+(?:\.\d+)?", s)
        for s, n in hits:
            if any(norm(query) == norm(part) for part in re.split(r"(?<=[.!?])\s+", n)):
                return f"Exact statement found in {s}: {n}"
        s, n = hits[0]
        verdict = (
            "Possible number mismatch"
            if nums(query) and nums(n) and set(nums(query)) - set(nums(n))
            else "Unverified"
        )
        return f"{verdict}. Review the source: {n} [{s}]"


def run(k, lines, user, db):
    if k in ("organizer", "onboarding", "fact_checker"):
        return records(k, lines, user, db)
    if k == "statistics":
        data = []
        for l in lines:
            name, r, a, c = fields(l, 4)
            data.append((name, count(r), count(a), number(c)))
        peak = max(a for _, _, a, _ in data) or 1
        out = []
        for name, r, a, c in data:
            rate = f"{a/r:.0%}" if r else "no RSVPs"
            out.append(f'{name} {"█"*round(16*a/peak)} {a} ({rate})')
        total = sum(x[2] for x in data)
        cost = sum(x[3] for x in data)
        return "\n".join(
            out
            + [
                f"{total} visits · ${cost:,.2f} total",
                f"${cost/total:.2f} per visit" if total else "No visits recorded",
            ]
        )
    if k == "event_planner":
        goal, when, n, b = fields(lines[0], 4)
        d = date.fromisoformat(when)
        n, b = count(n), number(b)
        if not n:
            raise ValueError
        focus = (
            "Collect opt-in signups and track first-meeting attendance"
            if words(goal) & words("recruit join members")
            else "Survey attendees on the goal and record results"
        )
        return f"{goal} · {d} · {n} seats · ${b/n:.2f} per person\n" + "\n".join(
            f"{d-timedelta(days=days)} · {owner} — {task}"
            for days, owner, task in [
                (
                    28,
                    "President",
                    "Check campus approvals and reserve an accessible room",
                ),
                (
                    21,
                    "Treasurer",
                    f"Cap spending at ${b*.9:.2f} and hold ${b*.1:.2f} in reserve",
                ),
                (14, "Outreach", "Open RSVPs and invite partners"),
                (2, "Events", "Confirm access, equipment and volunteers"),
                (0, "Hosts", focus),
                (-2, "Secretary", "Log attendance, expenses and lessons for next year"),
            ]
        )
    if k == "calendar":
        from datetime import datetime

        events = []
        for l in lines:
            name, t, m = fields(l, 3)
            start = datetime.strptime(t, "%Y-%m-%d %H:%M")
            if not 0 < count(m) <= 1440:
                raise ValueError
            events.append((start, start + timedelta(minutes=count(m)), name))
        events.sort()
        out = [
            f"Overlap: {a} and {b}"
            for i, (_, end, a) in enumerate(events)
            for start, _, b in events[i + 1 :]
            if start < end
        ]
        return "\n".join(
            (out or ["No overlaps"])
            + ["Proposed repeats in 52 weeks (verify campus dates):"]
            + [
                f"{a+timedelta(weeks=52):%a %Y-%m-%d %H:%M} · {n} ({(b-a).seconds//60 or 1440} min)"
                for a, b, n in events
            ]
        )
    if k == "sponsor_finder":
        event, keywords, ask = fields(lines[0], 3)
        amount = number(ask)
        leads = []
        for l in lines[1:]:
            name, topics = fields(l, 2)
            match = words(keywords) & words(topics)
            if match:
                leads.append((len(match), name, ", ".join(sorted(match))))
        if not leads:
            return "No shared interests found. Add leads or broaden the keywords."
        leads.sort(reverse=True)
        _, name, topic = leads[0]
        return (
            "\n".join(f"{i}. {n} — {t}" for i, (_, n, t) in enumerate(leads, 1))
            + f"\nDraft only: Hello {name}, our club is organizing {event}. Given your interest in {topic}, would you consider a ${amount:,.2f} sponsorship or equivalent in-kind support? We can share a budget and discuss recognition."
        )
    if k == "access_audit":
        out = []
        for l in lines:
            alias, status, role, resource = fields(l, 4)
            ceiling = {"former": 0, "member": 1, "officer": 2}[status.lower()]
            level = ["none", "viewer", "editor", "admin", "owner"].index(role.lower())
            if level > ceiling:
                out.append(
                    f"{resource} · {alias}: "
                    + (
                        "Transfer ownership before removing access"
                        if level == 4
                        else (
                            "Revoke stale access"
                            if not ceiling
                            else "Review elevated permissions"
                        )
                    )
                )
        return (
            "Suggested review only (former: none, member: viewer, officer: editor)\n"
            + ("\n".join(out) or "No exceptions found.")
        )
    if k == "privacy_guardian":
        text = "\n".join(lines)
        out = []
        for label, pattern in [
            ("secret", r"(?i)\b(?:password|api[ _-]?key|token|secret)\s*[:=].*"),
            ("student ID", r"(?i)student\s*id\s*[:#=]?\s*[\w-]+"),
            ("email", r"[\w.+-]+@[\w.-]+\.[\w-]+"),
            ("phone", r"(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}"),
        ]:
            text, n = re.subn(pattern, f"[{label} removed]", text)
            if n:
                out.append(f"{n} {label}")
        return "Pattern scan only · " + (", ".join(out) or "no matches") + "\n" + text
    if k == "data_quality":
        rows = [[v.strip() for v in l.split("|")] for l in lines]
        header = rows[0]
        if len(rows) < 2 or len(header) < 2:
            raise ValueError
        seen = set()
        issues = []
        for i, row in enumerate(rows[1:], 2):
            if len(row) != len(header):
                issues.append(f"Row {i}: wrong column count")
            if row[0] and row[0] in seen:
                issues.append(f"Row {i}: duplicate ID")
            seen.add(row[0])
            for h, v in zip(header, row + [""] * len(header)):
                if not v:
                    issues.append(f"Row {i}: missing {h}")
                elif "email" in h.lower() and not re.fullmatch(
                    r"[^@\s]+@[^@\s]+\.[^@\s]+", v
                ):
                    issues.append(f"Row {i}: invalid email")
        return f"{len(rows)-1} records · {len(issues)} findings\n" + "\n".join(issues)
    if k == "club_setup":
        name, mission, color, icon = fields(lines[0], 4)
        if not re.fullmatch("#[0-9a-fA-F]{6}", color):
            raise ValueError
        rgb = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        lum = sum(
            w * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
            for w, v in zip([0.2126, 0.7152, 0.0722], rgb)
        )
        return f'{icon} {name} · {mission}\n{color} with {"black" if lum>.179 else "white"} text\n1. Confirm campus recognition and advisor.\n2. Assign officers and grant individual access with MFA. Never share passwords.\n3. Import the handbook and verify membership instructions.\n4. Schedule kickoff and collect opt-in RSVPs.'


def respond(k, text, user="local", db="notes.sqlite3"):
    text = text.strip()
    desc, demo = TOOLS[k]
    helptext = f"{desc}\n{FORMATS[k]}\nTry demo or send:\n{demo}"
    if text.lower() in ("", "help", "hi", "hello", "start"):
        return helptext
    example = text.lower() == "demo"
    if example:
        text = demo
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(text) > 12000 or len(lines) > 100:
        return "Limit input to 100 lines and 12,000 characters."
    try:
        answer = run(k, lines, user, db)
    except (ValueError, KeyError, OverflowError):
        return "Check input format. " + helptext
    return ("Fictional demo · " if example else "") + answer[:6000]


def dispatch(key, text, sender, db="notes.sqlite3"):
    if key == "organizer":
        command, _, body = text.strip().partition(" ")
        command = command.lower().lstrip("/")
        if (
            command in TOOLS
            and "|" not in text.split("\n")[0].split(" ", 1)[0]
            and (not body.startswith("|"))
        ):
            return respond(command, body or "help", sender, db)
        if text.lower().strip() in ("help", "menu", "hi", "hello", "start", ""):
            return (
                "Club Ops · Send a command below. Replace demo with help for input formats.\n"
                + "\n".join(f"/{k} demo — {v[0]}" for k, v in TOOLS.items())
                + "\n\n"
                + respond(key, "help", sender, db)
            )
    return respond(key, text, sender, db)
