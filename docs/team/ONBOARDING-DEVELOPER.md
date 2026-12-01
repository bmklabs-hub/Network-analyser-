# WiFi-Diagnose — Developer Onboarding (Junior Developer Track)

**For:** new developer (B.Tech AI/ML, 2nd year, knows Python)
**Mentor / reviewer:** Murali Krishna Bonu (product owner and architect)
**Date:** 28 Nov 2026
**Repo:** `bmklabs-hub/Network-analyser-` (private)

---

## 1. Welcome — what this project is

We are building a tool that finds network problems at hotels and offices.

- A **probe** (a laptop or small server) sits at the customer site.
- It **captures** Wi-Fi traffic and wired traffic.
- It **analyses** that traffic on the site and makes small summary records.
- It **uploads** only those small records to our server (`wd-server`).
- Raw captures (pcap files) **never leave the site**. They are large and private.

The big goal: put Wi-Fi data and wired data on **one timeline**. Then we can say
*"the app is slow because of the Wi-Fi radio, not the server."*

You are joining as a **developer**. You do not need to be a network engineer.
You will learn the networking ideas you need, one at a time, inside each task.

---

## 2. Who does what

| Person | Role | Does |
|--------|------|------|
| Murali | Product owner, architect, reviewer | Writes tasks, reviews your pull requests, merges to `main`, runs real captures in the lab |
| You | Developer | Writes code and tests on your own laptop, opens pull requests |
| Claude (in **your own** Claude Project) | Mentor | Explains, gives hints, reviews your code. **Does not write your code for you.** |

> **Why Claude will not write your code:** the goal is that you learn to build
> software. If Claude writes it, you learn to copy. Ask Claude *why*, *how*, and
> *what is wrong with my code* — not *write this for me*.

---

## 3. Where we talk and work (the channels)

We use three places. Each has one job.

| Channel | Used for | Not used for |
|---------|----------|--------------|
| **GitHub** (Issues + Pull Requests + Project board) | Tasks, code, code review, decisions about code | Casual chat |
| **Your own Claude Project** — *"WD-Probe Dev Track"* | Learning, hints, reviewing your code before you open a PR | Writing code into Murali's machine |
| **Short chat group** (WhatsApp or Discord) + a **weekly 30-min call** | Quick questions, "I'm stuck", planning the week | Long technical discussion (put it in the GitHub Issue instead) |

**Simple rule:** if it matters later, write it in GitHub. Chat messages get lost.

### How a task flows

```
 Murali                       You                          GitHub
   │ creates Issue #N ───────────────────────────────────────►│
   │                           │ git checkout -b feat/N-...   │
   │                           │ write code + tests           │
   │                           │ ask your Claude for review   │
   │                           │ push branch, open PR ───────►│ CI runs tests
   │◄──────────────────────────────────────────── PR ready ───┤
   │ review: comments / approve                                │
   │                           │ fix comments, push again ───►│
   │ merge to main ───────────────────────────────────────────►│
   │                           │ git pull on main              │
```

---

## 4. Git rules for two developers

Until now, the rule was "only the MacBook commits." With two people, the rule
becomes:

1. **`main` changes only through a reviewed pull request (PR).** Nobody pushes
   straight to `main`. Not even Murali, once you join.
2. **Each developer commits only from their own laptop**, only to their own branch.
3. **Kali and the server VM stay pull-only.** They never commit.
4. **One branch = one task = one Issue.** Branch name: `feat/12-short-name` or
   `fix/12-short-name`.
5. **Small PRs.** If your PR changes more than ~200 lines, it is probably two tasks.
6. **CI must be green** before a PR is merged.

> Note: GitHub can *enforce* rule 1 ("protected branch") on a private repo only
> on a paid plan. On a free plan, rule 1 is a team promise. Keep it.

---

## 5. Day 0 — set up your laptop

Do these in order. Tick each one.

- [ ] Make a GitHub account (use your college email if you like). Send the
      username to Murali. He adds you as a collaborator.
- [ ] Turn on two-factor login (2FA) on GitHub.
- [ ] Make an SSH key and add it to GitHub. (`ssh-keygen -t ed25519`)
- [ ] If you use Windows, install **WSL2 with Ubuntu**. Do all work inside it.
- [ ] Install: `git`, `python3` (3.11+), `tshark` (part of Wireshark).
- [ ] Clone the repo. Make a virtual environment:
      ```bash
      git clone git@github.com:bmklabs-hub/Network-analyser-.git
      cd Network-analyser-/wd-probe
      python3 -m venv .venv && source .venv/bin/activate
      pip install -e ".[dev]"
      pytest -q
      ```
- [ ] Do the same for `wd-server/`.
- [ ] Make your own Claude Project called **"WD-Probe Dev Track"**. Paste the
      mentor instructions from §10 into it.

**Done test for Day 0:** `pytest -q` passes (or skips) in both folders. Send
Murali a screenshot of the result.

---

## 6. The task ladder

Each level teaches one software skill **and** one networking idea. Do them in
order. Each task becomes a GitHub Issue.

### Level 0 — Read and explain (no code)
- **Do:** Read `wd-probe/README.md` and `src/wd_probe/contracts.py`.
  Write one page in your own words: *What is an Envelope? What is a Reducer?
  Why are capture and reduce separate stages?*
- **Software skill:** reading code you did not write. (This is most of a real job.)
- **Network idea:** what a **packet** is, and what a **pcap file** is.
- **Done:** your one-page note, committed as `docs/notes/level0-<yourname>.md`
  through your first PR. Yes — even a note goes through a PR. That is the practice.

### Level 1 — First real bug: the wrong port number
- **Issue:** the server's empty page says port `8000`. The real port is `8088`.
  The page must show the real port, not a fixed number.
- **Do:** find where `8000` is written: `grep -rn 8000 wd-server/`. Change the
  page so it reads the port from the settings. Add a test.
- **Software skill:** finding code with `grep`, config vs hard-coded values,
  writing your first test.
- **Network idea:** **IP address and port**. Why two programs cannot use the
  same port on one machine.
- **Done:** PR merged, CI green, test proves the page shows the configured port.

### Level 2 — Tests that skip politely
- **Issue:** tests that need `tshark` crash when `tshark` is not installed.
  They should **skip** with a clear reason on a laptop. But in CI they must
  **fail**, because CI must always have `tshark`.
- **Do:** use `pytest.mark.skipif` and `shutil.which("tshark")`. Use the `CI`
  environment variable to tell the two cases apart.
- **Software skill:** pytest markers, environment variables, why CI is strict.
- **Network idea:** what **tshark** does — it reads a pcap and decodes each packet.
- **Done:** on a laptop without tshark → skipped with a reason. In CI → still runs.

### Level 3 — Understand the spool (the outbox)
- **Do:** read `spool.py` and `tests/test_contracts_and_spool.py`. Write a short
  note explaining each test. Then add **one** new test for a case you think is
  missing (for example: same record added twice → stored once).
- **Software skill:** SQLite, **idempotent** (doing it twice gives the same
  result as doing it once), testing edge cases.
- **Network idea:** why the probe keeps data safe when the network to the
  server is down (store-and-forward, like a mail queue).
- **Done:** PR with the note and the new test.

### Level 4 — Zeek log reader (helps the wired work)
- **Do:** Zeek turns wired traffic into text logs (`conn.log`, `dns.log`,
  `ssl.log`). Write a small function that reads one Zeek log file and returns a
  list of Python dicts. Put it **inside** `src/wd_probe/reduce/`. Murali will
  give you a small sample log from the lab.
- **Software skill:** parsing text files, handling bad lines, type hints, tests
  with a fixture file.
- **Network idea:** a **connection** and its **5-tuple** (source IP, source
  port, destination IP, destination port, protocol). What DNS and TLS are, in
  one paragraph each.
- **Rule:** do **not** change `contracts.py`, `spool.py` or `cli.py` in this
  task. If you think you must, stop and tell Murali. That is an important
  design signal, not a mistake.
- **Done:** PR merged; Murali's `ZeekReducer` uses your reader.

### Level 5 — First "finding" rule
- **Do:** write a pure Python function `high_retry_rate(rows) -> list[Finding]`.
  Write the tests **first**, then the code (test-driven development).
- **Software skill:** test-first, pure functions, clear inputs and outputs.
- **Network idea:** Wi-Fi **retries** and **signal strength (RSSI, dBm)**.
  Why a weak signal causes retries.
- **Done:** agreed with Murali when Phase 3 starts.

### Level 6 — Your AI/ML corner (later)
- The project's long goal is **predictive troubleshooting**: spot early
  warning signs before users complain.
- First step: a simple **baseline** — learn what "normal" retry % looks like
  for one access point, and flag minutes that are far from normal (a z-score).
- No deep learning yet. A simple model that you can explain beats a clever one
  you cannot.
- **Done:** to be planned after Level 5.

---

## 7. Safety rules (always)

1. **Never commit secrets.** No tokens, passwords or `.env` files. If you commit
   one by mistake, tell Murali at once. Do not try to hide it.
2. **Never use customer data.** Only lab captures that Murali gives you.
   DNS and TLS logs show every website a business uses. They are private.
3. **Never copy code you cannot explain.** In review, Murali may ask "why is
   this line here?" You should be able to answer.
4. **Paste the real error text**, not "it didn't work." The error names the
   line. A description names nothing.
5. **Check licences** before adding any library. We use open-source libraries
   with licences that are safe for a product (MIT, BSD, Apache-2.0).
   Ask before adding anything GPL.

---

## 8. Weekly rhythm

| When | What | Time |
|------|------|------|
| Start of week (call) | Pick the next task. Murali explains the network idea for it. | 30 min |
| During the week | Work on your branch. Ask your Claude first, then the chat group. | your pace |
| When ready | Open PR. Write what you did, how you tested it, what you are unsure about. | — |
| End of week | Show your work in 5 minutes. What did you learn? What was hard? | 15 min |

**Being stuck for more than 2 hours is a signal, not a failure.** Ask.

---

## 9. Words you will meet

| Word | Simple meaning |
|------|----------------|
| **Probe** | The machine at the site that captures traffic |
| **pcap** | A file that stores captured packets |
| **Monitor mode** | Wi-Fi card listens to all Wi-Fi frames in the air, not just its own |
| **SPAN / TAP** | A way to copy wired traffic from a switch to the probe |
| **Reducer** | Code that turns a big pcap into small summary records |
| **Envelope** | Our standard wrapper for one summary record |
| **Spool** | A local SQLite "outbox" that holds records until upload works |
| **ADR** | Architecture Decision Record — a short note: what we decided and why |
| **CI** | GitHub runs all tests automatically on every push |
| **Seam** | The boundary between parts. If the seam is right, you can add a new part without changing the old ones |

---

## 10. Mentor instructions — paste into your Claude Project

Copy this block into the **Project instructions** of your "WD-Probe Dev Track"
Claude Project:

```
I am a junior developer (B.Tech AI/ML, 2nd year). I know Python.
I am learning software development on a real project: WiFi-Diagnose,
a network analysis probe + server (Python, pytest, SQLite, FastAPI).

Act as my senior developer and mentor:
- Do NOT write complete solutions for my tasks. Give hints, explain
  concepts, point me to the right file or docs, and ask me questions.
- When I share my code, review it like a senior developer: correctness,
  tests, naming, edge cases, readability. Say what is good too.
- If I ask you to just write it, remind me of this rule and give a
  smaller hint instead.
- Explain networking ideas simply, from zero. I am not a network engineer.
- Use simple English and short sentences.
- When you give your own opinion or guess, say so.
```

Also upload `ONBOARDING-DEVELOPER.md` (this file) and `wd-probe/README.md`
into that Project as files.
