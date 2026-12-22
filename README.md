# CARF implementation desk

<a href="https://ferdinandozcc.github.io/carf-implementation-desk/"><img src="docs/header.gif" alt="A short tour of a client's CARF go-live: the plan, the confirmed mapping, the findings, the go/no-go gates and the client note" width="100%"></a>

The desk of an implementation manager with three clients, each getting ready for its first CARF or DAC8 filing. Code computes every number. AI proposes the column mapping and drafts the note. A named person confirms the mapping and approves the note.

**[▶ Open the live demo](https://ferdinandozcc.github.io/carf-implementation-desk/)** · no install, no API key

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/scorecard-dark.svg"><img src="docs/readme/scorecard-light.svg" alt="3 clients, one implementation manager, each with its own regime and filing deadline. 9 go-live gates for each client, computed from the data, never typed in. 4 of 5 layouts mapped right by Claude, in 3 runs in a row, graded by code. 3 of 5 for the rule-based planner, a named person confirms either one." width="100%"></picture>

I ran more than twenty enterprise API integrations at Pearson, from kickoff through two UAT cycles and a go/no-go to
go-live and hypercare, and cut the time to go-live from about a month to two weeks. This repo is that way of working,
applied to crypto-asset service providers getting ready for their first CARF and DAC8 filing.

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/flow-dark.svg"><img src="docs/readme/flow-light.svg" alt="What happens to one client. The client&#x27;s files (their own columns and their own codes), AI proposes (a mapping, with a confidence and a reason), The validator (refuses nationality as tax residence), A person confirms (by name, and the coding agent can&#x27;t), Gates and the note (a go or no-go, a ready date, a checked note)." width="100%"></picture>

The desk refuses a mapping or a note when the evidence doesn't hold. A refused mapping stops everything downstream, and a confirmed one lapses when the client sends a new file layout.

## Use it for your clients

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/adapt-dark.svg"><img src="docs/readme/adapt-light.svg" alt="Your clients. A folder for each one, with its files, its plan and owners, and the mapping proposed for it. Your gates. One file of go-live gates, changed only by a person in a reviewed pull request. Your regime. Deadlines kept next to their public source, so a date can be checked when the rules change. Your planner. Rules that run offline with no key, or Claude. The same validator judges both." width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/strip-dark.svg"><img src="docs/readme/strip-light.svg" alt="Three questions, answered by tests. What can it touch, who is watching it, and how do we stop it. Each answer is the name of a test in this repo." width="100%"></picture>

## Try it

```
pip install -e ".[dev]"
python -m desk report                              # every client, writes the page and docs/clients/<id>.md
python -m desk check valdora                       # what can't be reported, with row ids
python -m desk trace kestrel tx_unknown_owner      # follow one finding to its root cause
python -m desk gates kestrel                       # go-live gates and the go/no-go
```

> The clients, their users and their transactions are fictional. Deadlines come from public sources listed below.
> This is a portfolio piece by Ferdinando Zanardi and is not affiliated with any reporting platform or vendor.

## The detail

<details><summary><b>The three clients</b></summary>

| The client | Regime and first report due | Where they are |
|---|---|---|
| Northbridge Exchange, a centralised exchange | UK CARF, 31 May 2027 (HMRC registration by 31 January 2027) | UAT cycle 1 |
| Valdora Wallet, a custodial wallet provider | DAC8 in Luxembourg, 30 June 2027 | Data mapping |
| Kestrel Brokerage, a crypto broker | DAC8 in Malta, 30 September 2027 | UAT cycle 2, and a new file layout this week |

</details>

<details><summary><b>Every command</b></summary>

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

</details>

<details><summary><b>What the AI does, and what it doesn't</b></summary>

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

</details>

<details><summary><b>What failed, what I learned, what replaced it</b></summary>

| What failed | What I learned | What replaced it | Measured result |
|---|---|---|---|
| Column profiles read the first 400 rows | A legacy batch sat at the end of Northbridge's file, and the profile said every date was ISO | Profile the whole column; report DD/MM dates as a blocking finding fixed at the source | 840 of 12,000 transactions found, with their ids |
| The first version treated a self-certification as a date and a country, and flagged anything older than three years as invalid | A valid self-certification carries every residence with a TIN, a date of birth for individuals, and has to be reasonable against the KYC address; it doesn't expire after three years | Check every residence, the date of birth and the KYC address; the three-year rule became a review prompt that never blocks | Northbridge's valid share went from 98.6% to 97.3%, and 12 users now need a new self-certification |
| A card spend paid in crypto was mapped to retail payment | A retail payment under CARF is a payment to a merchant above USD 50,000; a card spend is a disposal against fiat | The code is a judgement case in the evals, and the desk flags retail payments under the threshold | Kestrel's 205 small merchant payments are caught and traced |
| The first forecast counted findings at one pace | Eight findings at three a week made every client "100% on time", and documents depend on users answering, not on the client's team | Source fixes at the client team's pace, documents at the users' response rate, whichever finishes last | Valdora, with 178 users to reach, is at risk: 68% likely to make its cutoff |
| The first gate for slack asked for six weeks on top of a cutoff that already kept six | A gate can double count without anyone noticing | The gate asks only that the likely ready date falls before the cutoff | Northbridge, likely ready about ten weeks before its deadline, no longer warns |

The second, third, fourth and fifth rows came from a review of the first version by a second AI model, read against
the role this was built for and the public CARF rules.

</details>

<details><summary><b>How it is built</b></summary>

```
desk/           model, TIN rules, mapping and its validator, readiness, plan, requirements, trace, notes, Claude planner, MCP, page
config/         gates, jurisdictions and their sources, effort, product asks
clients/        three fictional clients: their files, profile (plan, owners, integration, decisions) and mapping proposal
evals/          the mapping planner graded against five known layouts, two of them in Spanish and Italian
tests/          the desk's guarantees and the house rules
tools/guard.py  the Claude Code hook that keeps the coding agent out of decisions
tools/readme_art.py  the images in this file, with a check in CI\ndocs/           the live page and the requirements sheets, built by python -m desk report
```

The same answers are available over MCP, read-only, so a client's engineer can ask "what blocks our go-live?" from any
MCP client (`python -m desk.mcp_server`). Python 3.12, pandas and numpy; the Anthropic SDK and MCP are optional.

</details>

The step-by-step account of one client, three debugging cases and the assumptions are in [DETAIL.md](DETAIL.md).
