# Club Ops

A university club dashboard for event planning, officer transitions and member onboarding. Seven agents coordinate in a BAND room, with separate Fetch.ai uAgents available through Agentverse.

## Local setup

Use Python 3.12, Node.js 24 and npm. From the repository root, run

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest
.venv/bin/python band_club.py demo
./dashboard.sh
```

Open [the local dashboard](http://127.0.0.1:8765). The first launch installs and builds the frontend. The offline demo and local tools work without BAND credentials. Live event planning requires BAND setup.

See the [Club Ops guide](CLUB_OPS.md) for provisioning, chat links, sample inputs and the separate Agentverse launcher. A fresh checkout has no agent keys or saved club data. Use only public or fictional records for this prototype.
