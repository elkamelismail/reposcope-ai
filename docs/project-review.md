# Project cleanup review - 2026-12-01

## Scope

Reviewed the tracked source tree and newly added documentation: collection/validation/loading,
AI tools and UI, entry-point scripts, DAG, Docker/build configuration, Terraform, dbt
models/tests, unit tests, dependency declarations, Git exclusions, diagrams and existing docs.
Generated binary diagrams were visually checked during their creation; their editable
sources and links were checked here. Local raw data, environment files and Terraform state
were treated as operational artifacts rather than files to delete or publish.

## Findings and changes

| Finding | Change |
| --- | --- |
| Main README accumulated operational detail and repeated three architecture presentations | Replaced it with objective, pipeline, dated results, quick start, limitations and a documentation index |
| README described two Docker images while Dockerfile/build configuration has three | Corrected the overview and file map to ingestion, transformation and analyst |
| Some dbt descriptions repeated table names without explaining row meaning | Added concrete model grains and coverage descriptions; SQL and data tests are unchanged |
| Evaluator made real cloud calls on module import | Added an explicit main entry point and moved execution behind the main guard |
| Builder silently ignored unknown CLI options | Added argument parsing and a documented --analyst-only option |
| UI contained corrupted emoji/separator/spinner characters | Replaced them with a portable Unicode escape and readable ASCII text |
| Tool limit counted successful evidence records rather than all attempted calls | Count every attempted call, including rejected ones; add a regression test |
| Analyst bootstrap was inferred only from the existence of image references | Added agent.enabled to make optional deployment/teardown explicit |
| Readers could not tell why every file exists | Added a file-by-file responsibility map and configuration comments |
| README execution screenshots had not yet been provided | Added a capture guide with exact panels, filenames and SQL; no fabricated screenshots or broken image placeholders |

## Documentation ownership

The README is the short project narrative. runbook.md owns setup/deployment commands;
data_model.md owns grains/semantics; airflow.md owns scheduler operations; demo.md owns
presentation steps; verification.md records dated observed checks; architecture.md and
resource-inventory.md explain resources; screenshots/README.md defines visual evidence.
The two diagram levels are intentional: a presentation overview and a full resource map.

## Validation and remaining work

Unit tests, syntax/configuration checks, documentation link checks and private-file exclusions
are rechecked for this revision. The bounded-call regression brings the Python suite to
21 tests. Prior cloud/dbt proof remains dated in verification.md; it is not represented as
a new cloud run just because documentation changed. The analyst runtime changes were rebuilt
and deployed; cloud smoke execution reposcope-analyst-check-phnrj succeeded and the
post-deployment Terraform plan reported no changes.

Visual evidence is pending the user's screenshots. Capture the first four screenshots in
the guide, then add SCD2 history, raw landing files and Artifact Registry if available.
GitHub Actions remains a configured source-check workflow, not a claimed successful remote
run until these commits are pushed and the workflow executes.

Validation completed locally: all 95 source paths were mapped, 22 Python files parsed,
11 YAML/JSON files parsed, all local Markdown links resolved, 21 unit tests passed,
dbt parse succeeded, pip check found no dependency conflicts, the offline chat/evidence
interaction passed, and all three live AI evaluation cases passed. Screenshot fixtures
were not used as release proof. No source folders or operational history were deleted.
