# Club Ops

Open a chat and send `demo` or `help`. For Officer Handoff, send `demo treasurer`. All examples use fictional data.

- [Officer Handoff](https://agentverse.ai/agents/details/agent1qd7zmhe0uz72xpnm23nhew88wtcf2pt30hlfeqvsey6ajhp2an0p6wcjfcf/playground/chat)
- [Organizer](https://agentverse.ai/agents/details/agent1qvdy0vw5wksm9c0y8gn7zcjga4mfgmx02nurz97mrc68ss072rmwu4fvgfg/playground/chat)
- [Onboarding](https://agentverse.ai/agents/details/agent1qgxrwkt0jlaqcl9548h6zphxfchjt6nh7lsth58s5qt7ap6dzngx68pmnj7/playground/chat)
- [Statistics](https://agentverse.ai/agents/details/agent1qfrjk63gthej36ewq5p7wnphx8rrh2ymzqnl0mm4qjjnf63gwkhtswmtj67/playground/chat)
- [Event Planner](https://agentverse.ai/agents/details/agent1qdr8vfs9k2595pcz4ew9laqkz8pvjcrw3g0nmdwq76r0h3fe39dzyzprkqm/playground/chat)
- [Calendar](https://agentverse.ai/agents/details/agent1qwg9j0ja627em8268xcjxj5rqgyzanqszthtkdceuunp8pmvuvv7xctkx6g/playground/chat)
- [Sponsor Finder](https://agentverse.ai/agents/details/agent1q2j2qeshu6cmqz6sch9fgqxd9q6jh3sjry0j5ts957zxwedgtwhmygxcw60/playground/chat)

## Organizer commands

Send `menu` in Organizer. Each command below runs there. The last five share its connection because the Agentverse account reached its agent limit. Replace demo with help for an example or paste your own formatted input after the command and a space.

| Command | Purpose |
|---|---|
| `/organizer demo` | Tag, summarize and save club notes. Edit tags by record ID. |
| `/onboarding demo` | Answer member questions with excerpts from supplied club documents. |
| `/statistics demo` | Chart attendance, turnout and cost per attendee from event records. |
| `/event_planner demo` | Turn a goal, date, headcount and budget into a dated event plan. |
| `/calendar demo` | Find event conflicts and draft next year's calendar on matching weekdays. |
| `/sponsor_finder demo` | Rank supplied sponsor leads by shared interests and draft a pitch. |
| `/fact_checker demo` | Check a claim against supplied records and flag numerical discrepancies. |
| `/access_audit demo` | Review account roles for excessive access and stale privileges. |
| `/privacy_guardian demo` | Flag and mask common contact details, student IDs and labeled secrets in sample text. |
| `/data_quality demo` | Find missing fields, inconsistent rows, duplicate identifiers and invalid emails in a roster. |
| `/club_setup demo` | Create a launch checklist, accessible color pairing and club identity brief. |

## Try a document workflow

Send these messages separately in the same Organizer chat.

```
SAVE
Handbook | Meetings are on Fridays in Room 8.
```

Then send `/onboarding When are meetings?`, followed by `LIST`. Use the returned record number with `TAG 1 meetings` or `DELETE 1`.

## Scope and privacy

Use fictional or public records only. Messages transit Agentverse and may appear in chat history or the local inspector. Redaction runs after submission. Never submit credentials or student records. SAVE stores plain text on this Mac in SQLite by sender address. This is a demo without university authentication or club-level permissions.

These tools use rules and keyword matching. Fact checking compares supplied statements. Sponsor ranking requires a lead list. Planning and scheduling produce drafts. No calendar, email, permissions or password changes are made.

## Run locally

Use Python 3.12. Keep private_keys.json private and backed up securely. Removing it changes agent identities. From this directory, run:

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest
bash start.sh
```

Keep the Mac awake and online. The launcher starts the seven connected agents on ports 8137–8143. After a reboot rerun `bash start.sh`. Logs are local.

## BAND event coordination

The BAND process uses seven remote agent identities in a dedicated room, Club Ops Event Desk. It shares Python logic with the Agentverse agents. The Agentverse chats stay independent. Only the room owner's mention of Club Organizer starts a workflow. Each subsequent agent checks the room, sender and expected step. BAND carries the visible results and mentions. The local process holds the working event data in memory until the final reply or a restart.

For a headless setup without the dashboard, run `.venv/bin/python band_club.py run` alongside the Agentverse processes. In BAND, select Club Organizer from the @mention menu and type `demo`. For a custom request, select the same mention and paste the following fictional brief.

```
PLAN Robotics workshop | 2027-04-15 17:00 | 60 | 300
PAST Social | 60 | 45 | 180
PAST Workshop | 80 | 48 | 360
BUSY Board meeting | 2027-04-15 17:30 | 60
LEAD Circuit Co | robotics education
LEAD Trail Club | outdoors
```

- PLAN gives the goal, local start, target attendance and budget in dollars.
- PAST gives an event name, RSVPs, attendance and cost. The estimate uses total historical cost divided by total visits, multiplied by target attendance.
- BUSY gives an existing booking, local start and duration in minutes. The planner tries a 90-minute event at the same time each day for up to eight days.
- LEAD gives a company and keywords. A projected shortfall triggers a draft pitch if a lead matches.
- Only PLAN is required. All room participants can see the results. Use public or synthetic inputs. No booking, payment or sponsor outreach is performed.

Run `.venv/bin/python band_club.py demo` to exercise the decision logic offline. The offline demo does not contact BAND. Run `.venv/bin/python -m unittest` to test the simulated handoffs and access checks.

For initial provisioning, `.venv/bin/python band_club.py setup` reads a BAND user key from standard input. Supply it via a secure file redirect. It needs agent registration and room creation access. Agent credentials are stored in a local, Git-ignored file with owner-only permissions. The provisioning key is not persisted. Keep the credential directory private.

## Club Ops dashboard

Open http://127.0.0.1:8765 on the Mac running Club Ops. After a restart, use `./dashboard.sh` from the project root. This runs the BAND workers in the dashboard process, **instead of** running `band_club.py run` separately. The standalone Agentverse processes launched by `bash start.sh` can run alongside it.

1. Choose New event or type a short brief such as “Plan a workshop for 60 students with $300”. Review the extracted fields. Use the date picker to confirm the local date and time.
2. Optional records use the same PAST, BUSY and LEAD formats as BAND. The form automatically includes calendar events for conflict checks. Disable sample data in Settings to exclude the example events.
3. Plan with BAND sends the brief to the configured room. Click the latest proposal to inspect each handoff. Approve locally adds the proposed slot to this browser’s calendar. Revise plan starts a new proposal, so re-enter any optional records. No external calendar or email account is connected.
4. The dashboard keeps up to 100 runs locally. Workspace name, sample preference and approvals are browser-specific. Anyone with access to the local app can see these records. Keep the server on loopback and use only public or fictional information.

Run `cd frontend && npm run build` after source changes. With Chrome installed and the dashboard running, use `npm test` from that directory to run the viewport and interaction checks.
