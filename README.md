# Website migration handoff: offline review sample

This is a small, fictional sample for a site owner, content lead, or migration coordinator who needs to collect decisions and checks before a human handoff review. It is not a website crawler or redirect tester. Its inputs are declarations supplied by the person preparing the handoff. No customer data or actual migration is included.

## Files and requirements

- `migration_handoff.py`: Python standard-library checker; no network connection or third-party packages.
- `migration-example.json`: fictional three-page inventory with deliberately unfinished work.
- `test_migration_handoff.py` and `run_migration_tests.py`: offline test suite and runner.
- `test_self_redirect.py`: separate regression tests; keep it alongside the checker and `test_migration_handoff.py`.
- `test_json_constants.py`: regression tests for strict JSON numeric constants; keep it alongside the checker.
- Python 3 is required. Run commands from the directory containing the files.

## Try the sample

```text
python3 migration_handoff.py migration-example.json
```

The output is JSON. In our isolated run the fictional input was valid but not ready for review, with seven blockers: the third source had a pending disposition and pending old-URL action; internal links, staging old URLs, and both live checks were not checked; and staging destinations failed. Exit code 1 is expected for this sample. This run is not evidence of a real site's condition.

To run all three included test groups:

```text
python3 run_migration_tests.py
python3 test_self_redirect.py
python3 test_json_constants.py
```

The updated checker passed the original 12 tests, 6 separate self-redirect tests, and 2 strict-JSON tests in isolated execution. The strict-JSON regression checks rejection of `NaN`, `Infinity`, and `-Infinity`, including in an ignored field. The tests cover selected behavior, not every possible input or real-world migration.

## Prepare a handoff

1. Copy the sample and replace its fictional entries. Use a stable `snapshot_ref` that identifies the inventory version. `sources` must be a nonempty array; each row needs a unique, nonblank `id` and `source_url`. Duplicates are compared as exact strings after trimming whitespace, not as normalized URLs.
2. For each row, set `decision` to `keep`, `combine`, `retire`, or `pending`. Every non-pending decision needs `decision_approval_ref`; `keep` and `combine` additionally need `destination`.
3. Set `old_url_action` to `redirect`, `gone`, `retain`, or `pending`. Every non-pending action needs `old_url_approval_ref`; `redirect` additionally needs `old_url_target`. For a redirect, the checker blocks a target that exactly matches its source after trimming surrounding whitespace. Store references to decisions, not sensitive approval contents.
4. Supply all six `checks`: `inventory`, `internal_links`, `destination_staging`, `old_url_staging`, `destination_live`, `old_url_live`. Each is an object with `status`: `pass`, `fail`, `not_checked`, or `excluded`. A `pass` requires a nonblank `evidence_ref`. An `excluded` check requires both `reason` and `approval_ref`. Failures and unchecked items block review. Use exclusion only when the responsible reviewer has approved it.
5. Run `python3 migration_handoff.py your-input.json`. Address `errors` and `blockers`; retain the original inventory, approval records and check evidence in the appropriate private project system. Share the report and underlying evidence with the responsible reviewer. Do not upload private project files to a public repository or paste credentials, personal data or private URLs into public channels.

## Interpreting the result

- `valid` means the tool found no input-format errors in the fields it checks. `ready_for_review` means no detected format errors or blockers; it does not mean approved, launched, complete, accessible, compliant, secure, or independently verified.
- Exit 0 means ready for human review; exit 1 means not ready, including invalid data; exit 2 means incorrect command usage or an unreadable/invalid JSON input.
- The self-redirect check is a case-sensitive string comparison after trimming only; it does not normalize URLs or detect equivalent URL spellings, multi-hop loops, or other redirect problems.
- References are nonblank strings only. The program does not open them, verify identities, approvals or evidence, test URLs, inspect redirect status codes or chains, compare targets against destinations, assess completeness, or detect every contradictory decision. An excluded check may produce a review-ready result without testing it. A human must validate the scope, source coverage, decisions, actual staging/live behavior, and sign-off.
- This is an illustrative offline tool, not a substitute for backup, launch planning, legal/accessibility review, or project-specific quality assurance.

## Feedback

Tried the sample or found the instructions unclear? [Open a public issue](https://github.com/xianguo7547-dev/website-migration-handoff-checker/issues) with the step, what you expected, and what happened. GitHub sign-in is required to post. Please use fictional examples only; do not include credentials, personal information, private URLs, project files, or confidential evidence.
