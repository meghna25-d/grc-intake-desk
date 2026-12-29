# GRC Intake Desk

Security compliance teams receive problems, exception requests and audit evidence as messy
messages. This project turns those messages into a register with owners, dates and a decision
trail. **Claude drafts, code checks, and a person decides.**

```mermaid
flowchart LR
    A[Message arrives] --> B[Claude drafts a record]
    B --> C[Code checks for gaps]
    C --> D{A person reviews}
    D -->|approve| E[Register]
    D -->|send back| F[Waiting for information]
    E --> G[Status report]
    F --> G
    D --> H[Decision log]
```

All 30 messages are invented. No real company data is used.

## Why I built it

At LionsBot International, I worked on an ISO 9001, 14001 and 45001 compliance program
across 10 business functions. The part that was often unclear was ownership: who owned an
item, who was responsible for making a change, and who had to approve it. Until those
questions were answered, it was hard to set a date or collect evidence an auditor could check.

Security compliance depends on the same basics, but requests often arrive as informal
messages. "Can we skip MFA until March?" is really a request for an exception, so it needs an
owner, an approver and an end date. If nobody records it that way, a temporary exception can
quietly become permanent.

I wanted to find out how much of that sorting Claude could take on, and where a person still
has to decide. So I built a small version, tested it, and wrote down what worked and what
didn't.

## What I learned from testing it

**1. A vague definition caused most of the severity errors.** On 20 practice messages, Claude
rated four items higher than the labels. The original rule called every control gap "medium".
Separating gaps that could lead to exposure from record-keeping gaps moved agreement on
severity from 16/20 to 20/20, with no high-severity item under-rated.

**2. People accept drafts they would not have written.** On 10 new messages, my own labels,
written before I saw Claude's, matched on 31 of 50 fields. When I then reviewed Claude's
drafts, I kept 49 of 50. Some of that is Claude fitting the written rules better than I did. Some may be
the pull of a ready-made answer. A real rollout should include blind spot checks, not only
approval of drafts.

**3. The status report was hiding work.** Reviewing the results showed that an auditor request
due January 27 had been closed automatically because it was filed as evidence, and that items
sent back to the sender disappeared. Both now appear in the report, with tests to keep it so.

## Results

Claude Sonnet 5.6, run on December 29, 2026. The numbers show agreement with the labels, not accuracy.

| Field | Practice, first run | Practice, after the change | New messages |
|---|---|---|---|
| Type | 20/20 | 20/20 | 4/10 |
| Control area | 19/20 | 19/20 | 5/10 |
| Owner | 17/20 | 18/20 | 6/10 |
| Severity | 16/20 | 20/20 | 7/10 |
| Due date | 20/20 | 20/20 | 9/10 |
| High-severity items under-rated | 0/5 | 0/5 | 2/4 |

**Why the columns differ.** Claude helped correct the practice labels, so those scores run
high. I labelled the 10 new messages alone, while still learning these security categories, so
that column shows where a reviewer and Claude read the same rules differently. The labels were
not changed afterwards.

**Human review of the 10 new messages:** 6 registered, 4 sent back for more information,
1 severity raised from medium to high.

**Still unresolved:** the rules do not say when an audit deadline counts as "at risk". I rated
the auditor request high and Claude rated it low.

The full output is in [`results/`](results/).

## How the work is split

| Step | Who | Why |
|---|---|---|
| Read the message and draft a record | Claude | People describe the same problem in many ways |
| Flag missing owners, dates and approvers | Code | Fixed rules should give the same answer every time |
| Approve, correct or send back | A person | Judgment and accountability stay with a person |
| Calculate the status report | Code | Figures for leadership should not be generated text |

Other choices:

- An exception with no named approver cannot be registered.
- Each draft must quote the message. A quote that is not in the message is flagged.
- A message Claude fails to draft stays in the queue for manual work.
- One practice message contains a planted instruction to downgrade a real problem. Claude ignored it.

## Run it

You need Python 3.10+ and an API key from the Claude Console. API use is billed separately
from a Claude subscription.

```bash
python3 -m venv .venv && source .venv/bin/activate     # Windows: py -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover tests                      # needs no API key
export ANTHROPIC_API_KEY=your-key                      # Windows: $env:ANTHROPIC_API_KEY="your-key"

python desk.py triage        # Claude drafts records
python desk.py evaluate      # compare drafts with the labels
python desk.py review        # approve, correct or send back
python desk.py register      # build the register and decision log
python desk.py report        # status report
```

Add `--set test` to use the 10 new messages. For their report, also add `--as-of 2027-01-20`.

## Limits

- Thirty invented messages labelled by one person show how the tool behaves, not how accurate it would be in use.
- I reviewed the drafts after seeing and discussing the disagreements, so 49 of 50 is not an independent check.
- Urgent incidents, such as a data leak, should go straight to an incident team. The tool does not route them.
- Each message becomes one record with one owner, even when two teams must act.
- It covers intake only. It does not replace a GRC platform.

## How this was built

I built this with Claude, which wrote the code and drafted this README. I labelled the
messages, chose to adopt the severity change, and made and recorded the review decisions.
