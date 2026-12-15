# CARF implementation desk

**Live demo: [ferdinandozcc.github.io/carf-implementation-desk](https://ferdinandozcc.github.io/carf-implementation-desk/)**

<a href="https://ferdinandozcc.github.io/carf-implementation-desk/"><img src="docs/header.gif" alt="A short tour of a client's CARF go-live: the plan, the confirmed mapping, the findings, the go/no-go gates and the client note" width="100%"></a>

I ran more than twenty enterprise API integrations at Pearson, from kickoff through two UAT cycles and a go/no-go to
go-live and hypercare, and cut the time to go-live from about a month to two weeks. This repo is that way of working,
applied to crypto-asset service providers getting ready for their first CARF and DAC8 filing.

It is the desk of an implementation manager with three clients. For each one: the plan and who owns what, the data
requirements and how the data arrives, the mapping of the client's own columns and codes, what can't be reported as it
is and why, UAT cases, go-live gates, a forecast of the ready date against the filing deadline, the RAID log and the
weekly note to the client. Across clients: debugging case files, and what keeps coming back as an ask for the product
team.

Code computes every number. AI proposes the column mapping and drafts the note. A named person confirms the mapping and
approves the note, and the desk refuses both when the evidence doesn't hold.

> The clients, their users and their transactions are fictional. Deadlines come from public sources listed below.
> This is a portfolio piece by Ferdinando Zanardi and is not affiliated with any reporting platform or vendor.

| The client | Regime and first report due | Where they are |
|---|---|---|
| Northbridge Exchange, a centralised exchange | UK CARF, 31 May 2027 (HMRC registration by 31 January 2027) | UAT cycle 1 |
| Valdora Wallet, a custodial wallet provider | DAC8 in Luxembourg, 30 June 2027 | Data mapping |
| Kestrel Brokerage, a crypto broker | DAC8 in Malta, 30 September 2027 | UAT cycle 2, and a new file layout this week |

## Run it in two minutes

```
pip install -e ".[dev]"
python -m desk report                              # every client; writes the page and docs/clients/<id>.md
python -m desk check valdora                       # what can't be reported, with row ids
python -m desk trace kestrel tx_unknown_owner      # follow one finding to its root cause
python -m desk map kestrel                         # the offline planner's mapping: the validator refuses it
python -m desk map kestrel --set owners.tax_residences=tax_country --set owners.address_country=residence_address_country
python -m desk confirm kestrel "Your name, Implementation Manager"
python -m desk gates kestrel                       # go-live gates and the go/no-go
python -m desk note valdora                        # this week's note, checked for invented numbers and dates
python -m evals.run                                # the mapping planner against five known layouts
```

No API key is needed. With `ANTHROPIC_API_KEY` set, `--planner claude` uses Claude for the mapping and the note.

## What happens to one client

1. **Plan and owners.** Milestones from kickoff to first filing and hypercare, with the regulatory ones marked, and who
   owns what on the business side, on the IT side and on ours (`clients/<id>/profile.yaml`).
2. **Data requirements and integration.** Which systems the data comes from, how history and ongoing data arrive (file,
   API, webhooks), and every model field with the client column it comes from, how full it is and what it looks like.
   Open questions for the client are collected from the validator and the findings. The sheet is generated, so it can't
   drift from the data (`desk/requirements.py`, `docs/clients/<id>.md`).
3. **Mapping.** A planner proposes how each column and code maps to the model, with a confidence and a reason. The
   validator then checks what a planner can't be trusted with: that values look like their field, that nothing is
   mapped twice, that every client code has a model value, and that tax residence never comes from a nationality,
   citizenship or passport column. When two columns could both be tax residence, it stops and asks a person. A refused
   mapping stops everything downstream. A confirmed mapping lapses when the client sends a new file layout, which is
   what happened to Kestrel this week (`desk/mapping.py`).
4. **What can't be reported as it is.** A signed self-certification that passes the reasonableness check against the
   KYC address; a TIN for every tax residence, in its country's format for that kind of holder (with the check digit for
   Spain and the Netherlands), or a reason for none; a date of birth for individuals; a classification for every entity,
   and complete controlling persons for passive ones; a classification for every asset; and for every transaction a
   known user, an ISO date inside 2026, a fiat value and currency, a CARF category, and no retail payment coded below
   USD 50,000 (`desk/readiness.py`).
5. **UAT, gates and the ready date.** Nine UAT cases run on every load. Nine go-live gates are computed from the data,
   the UAT sign-offs and whether a person confirmed the mapping (`config/gates.yaml`). The ready date keeps two kinds
   of work apart: fixes at the source run at the client team's own past pace, and documents arrive at the pace the
   client's users answer. The cutoff keeps six weeks before the deadline for the client's review and sign-off
   (`desk/plan.py`).
6. **RAID and the note.** Risks and issues are computed; assumptions and decisions are written down per client. The
   weekly note names the three biggest blockers with example ids, and can't be approved if a number or a date in it
   isn't in the computed facts (`desk/notes.py`).

## Debugging, case by case

`python -m desk trace` follows a finding to its cause before anything is escalated. Three are traced from the files:

- **Kestrel, 83 transactions with no user.** All 35 missing ids are in the closed-accounts file the client also sent,
  and every one of those transactions happened before the account closed. The user export only includes active
  accounts. Fixed at the client's export, nothing to change on the platform.
- **Northbridge, 840 dates in DD/MM/YYYY.** One contiguous block at the end of the file, January and February 2026, from
  the ledger they migrated off in March. 359 of them have a day of 12 or less, so converting them on our side would be
  a guess. The client re-exports that batch in ISO 8601.
- **Kestrel, retail payments below the threshold.** The client uses one code for every merchant payment. CARF reports
  a retail payment only above USD 50,000; below that it is a transfer. The client fixes the code, after checking with
  its tax adviser.

## What the AI does, and what it doesn't

| Job | Who does it | Who checks it | Who decides |
|---|---|---|---|
| Map the client's columns and codes | The offline planner or Claude | `mapping.validate` | A named person, `desk confirm` or the Confirm mapping workflow |
| Find what can't be reported | Code | Tests | The client fixes it at the source |
| Gates, UAT results, ready date | Code | Tests | The implementation manager with the client |
| The weekly note | A template or Claude | `notes.grounding`, numbers and dates | A named person, `desk approve-note` |
| Change the gates or the deadlines | Nobody automated | The guard hook | A person, in a reviewed pull request |

The mapping planner has evals graded by code against five known layouts (`evals/run.py`): the three clients, and two
layouts with Spanish and Italian headers and more users with two tax residences. Two cases need judgement, Kestrel's
two country columns and Northbridge's `CARD_SPEND` code, which is a disposal against fiat and not a retail payment. The
offline planner misses both and passes the other three; CI fails if that changes in either direction.

Claude (Sonnet) ran the same evals three times in a row and passed 4 of 5 (`runs/claude/evals.json`). It found both
traps the offline planner falls into. It missed one code: it read Kestrel's `PAYMENT` as a disposal against fiat, and
in the same proposal asked the client what the code covers. The client uses it for merchant payments, so the person
confirming the mapping corrected it, and the desk now flags the 205 of them that sit below the USD 50,000 threshold.
Its three mapping proposals passed the validator on the first attempt, its three notes passed the grounding check, and
the whole run cost about 1.20 USD (`runs/claude/summary.json`).

A mapping is confirmed by a person, either on the command line or from the Confirm mapping workflow in the Actions tab,
which records the GitHub account that ran it. The coding agent that built this repo can't do it: `CLAUDE.md` lists the
rules, each pointing at the test that enforces it, and a Claude Code hook (`tools/guard.py`) refuses to let the agent
confirm a mapping, approve a note, or edit the gates, the deadlines or the clients' files.

## What failed, what I learned, what replaced it

| What failed | What I learned | What replaced it | Measured result |
|---|---|---|---|
| Column profiles read the first 400 rows | A legacy batch sat at the end of Northbridge's file, and the profile said every date was ISO | Profile the whole column; report DD/MM dates as a blocking finding fixed at the source | 840 of 12,000 transactions found, with their ids |
| The first version treated a self-certification as a date and a country, and flagged anything older than three years as invalid | A valid self-certification carries every residence with a TIN, a date of birth for individuals, and has to be reasonable against the KYC address; it doesn't expire after three years | Check every residence, the date of birth and the KYC address; the three-year rule became a review prompt that never blocks | Northbridge's valid share went from 98.6% to 97.3%, and 12 users now need a new self-certification |
| A card spend paid in crypto was mapped to retail payment | A retail payment under CARF is a payment to a merchant above USD 50,000; a card spend is a disposal against fiat | The code is a judgement case in the evals, and the desk flags retail payments under the threshold | Kestrel's 205 small merchant payments are caught and traced |
| The first forecast counted findings at one pace | Eight findings at three a week made every client "100% on time", and documents depend on users answering, not on the client's team | Source fixes at the client team's pace, documents at the users' response rate, whichever finishes last | Valdora, with 178 users to reach, is at risk: 68% likely to make its cutoff |
| The first gate for slack asked for six weeks on top of a cutoff that already kept six | A gate can double count without anyone noticing | The gate asks only that the likely ready date falls before the cutoff | Northbridge, likely ready about ten weeks before its deadline, no longer warns |

The second, third, fourth and fifth rows came from a review of the first version by a second AI model, read against
the role this was built for and the public CARF rules.

## Assumptions

- Deadlines: UK first report by 31 May 2027 and registration by 31 January 2027 (HMRC guidance and internal manual
  IEIM8000050); Luxembourg by 30 June each year for the previous year (EY on the Luxembourg DAC8 law); Malta by
  30 September 2027 (KPMG, July 2026). EU member states exchange the 2026 data by 30 September 2027 (European
  Commission). `config/jurisdictions.yaml` keeps the source next to each date. National rules change.
- The data model follows what the public OECD CARF rules and XML schema user guide ask for. Field names are this repo's
  own. It doesn't decide which residences are reportable for a filer or aggregate transactions per user, asset and
  category; a reporting platform does both.
- TIN checks are format checks by country and holder type, with check digits for Spain and the Netherlands. A TIN can
  pass and still not exist; a country without a rule is checked by a person, never passed.
- The USD 50,000 retail payment threshold is converted with fixed planning rates (`desk/model.py`).
- Effort points, each client's pace, its users' response rate and the six-week cutoff are planning assumptions, agreed
  with each client at kickoff in a real project (`config/effort.yaml`, `clients/<id>/profile.yaml`).

## How it is built

```
desk/           model, TIN rules, mapping and its validator, readiness, plan, requirements, trace, notes, Claude planner, MCP, page
config/         gates, jurisdictions and their sources, effort, product asks
clients/        three fictional clients: their files, profile (plan, owners, integration, decisions) and mapping proposal
evals/          the mapping planner graded against five known layouts, two of them in Spanish and Italian
tests/          the desk's guarantees and the house rules
tools/guard.py  the Claude Code hook that keeps the coding agent out of decisions
docs/           the live page and the requirements sheets, built by python -m desk report
```

The same answers are available over MCP, read-only, so a client's engineer can ask "what blocks our go-live?" from any
MCP client (`python -m desk.mcp_server`). Python 3.12, pandas and numpy; the Anthropic SDK and MCP are optional.
