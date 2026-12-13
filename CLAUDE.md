# CLAUDE.md

Rules for any coding agent working in this repo. Each rule ends with the code or test that enforces it, and
`tests/test_house_rules.py` fails if one of those references disappears.

- Code computes every number. A model may propose a mapping or draft a note; a number in a note must be in the
  computed facts or the note can't be approved. `desk/notes.py::grounding` `tests/test_desk.py::test_a_note_with_an_invented_number_or_date_fails_grounding`
- A person decides. A mapping is used for go-live only after a named person confirms it, and a note is sent only after
  a named person approves it. A coding agent must not run `python -m desk confirm` or `approve-note`.
  `desk/mapping.py::confirm` `desk/notes.py::approve` `tools/guard.py::check`
- The validator, not the planner, decides whether a mapping can be confirmed. Nationality is never tax residence.
  `desk/mapping.py::validate` `tests/test_desk.py::test_the_validator_refuses_nationality_as_tax_residence`
- Gates and deadlines are not edited by what they judge. Go-live gates live in `config/gates.yaml`, deadlines with
  their sources in `config/jurisdictions.yaml`. `desk/plan.py::gates` `tools/guard.py::PROTECTED`
- Nothing is fixed silently. An ambiguous value (a date like 04/05/2026) is reported with its rows and fixed at the
  client's source. `desk/readiness.py::check` `tests/test_desk.py::test_a_legacy_date_batch_at_the_end_of_the_file_is_found`
- The clients and their data are fictional and say so; nothing here uses a real vendor's name, brand or API.
  `desk/fixtures.py::build`

Done means what CI runs: `ruff check .`, `python -m pytest -q`, `python -m evals.run` and `python -m desk report`.
`.github/workflows/ci.yml`

`tools/guard.py` is wired as a Claude Code hook (`.claude/settings.json`). It refuses the commands and edits above
before they run. It is a seatbelt, not a security boundary.
