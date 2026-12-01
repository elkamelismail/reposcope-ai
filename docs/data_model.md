# Raw warehouse contract

All locations come from config/settings.yaml. Bucket and dataset use Paris (europe-west9).
Terraform creates raw tables for repositories, issues, and milestones.

Each table uses a common envelope defined in terraform/schemas/raw_entity.json:
run_id, repository, entity_id, collected_at, source_updated_at, payload.
The payload stores the original GitHub entity as BigQuery JSON. collected_at is the
UTC run-start timestamp, not the date when a previously saved run is uploaded.

## Grain and replay behavior

One observation per (run_id, repository, entity_id) within each entity table.
BigQuery does not enforce this uniqueness. The cloud loader makes sequential replay of a run idempotent through staging tables
and an insert-only MERGE on those three fields.
The same entity in a different run is a new observation, preserving raw history.
Latest-state curated models will deduplicate by entity ID and source update time.

Only filtered issues enter the raw issues table; original response pages including
pull requests stay in object storage. Only successful, uncapped validated runs may
be promoted to the warehouse. Empty issue or milestone lists are valid.

## Implemented dbt layer

- dim_repository: repository attributes; key is the GitHub repository ID.
- dim_author: issue author; include an unknown member for unavailable accounts.
- dim_date: calendar dates; role-playing joins for creation and closure.
- dim_milestone: milestone attributes; include a no-milestone member.
- fct_issues: one row per issue, latest observed state and closure metrics.
- issues_snapshot: SCD2 for observed state, title, and milestone changes.

A daily repository-backlog fact is deferred: total issue backlog remains unavailable
until a full issue bootstrap or accurate equivalent is added.

Recent-updates ingestion is not sufficient to compute total repository backlog.
Source repository open_issues_count also includes pull requests, so it must not be
presented as an issue-only backlog metric. Snapshot history starts with observation.

## Star schema

```mermaid
erDiagram
    dim_repository ||--o{ fct_issues : repository_id
    dim_author ||--o{ fct_issues : author_id
    dim_milestone ||--o{ fct_issues : milestone_id
    dim_date ||--o{ fct_issues : created_date_key
    dim_date o|--o{ fct_issues : closed_date_key
```

fct_issues has one row per issue in its latest observed state. Author and milestone
foreign keys use -1 sentinel members when missing. Creation date is required; closure
date and hours_to_close are null for open issues. All times use UTC. dim_date includes
each day from the earliest collected issue creation through today (or the latest source
update date if later). Dimensions reflect latest observed attributes, while the separate
issue snapshot preserves the tracked issue history.

Raw observations are immutable; curated models choose the newest source version,
then collection timestamp and run ID as deterministic tie-breakers. State values and
ranges are checked, not silently filtered to conceal bad input. JSON conversion failures
become nulls through SAFE_CAST and required-field tests detect missing core values.

The dbt dependency graph runs staging -> curated -> dimensions/fact and snapshot ->
analytics. build runs models, snapshots, and tests; source freshness is a separate command
that orchestration must run before build.
