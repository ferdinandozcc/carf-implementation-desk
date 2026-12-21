# CARF implementation desk, the long version

The [README](README.md) is the short one. This file keeps the step-by-step account, the debugging cases and the assumptions.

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
