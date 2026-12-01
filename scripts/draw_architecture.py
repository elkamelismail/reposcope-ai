"""Draw the presentation architecture as an editable, dependency-free SVG."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
svg = ["""<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1060" viewBox="0 0 1800 1060"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#8b9098"/></marker></defs><rect width="1800" height="1060" fill="white"/><g font-family="Arial,Segoe UI,sans-serif">"""]

def text(x,y,value,size=20,color="#525861",weight="normal",anchor="middle"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

def path(d,color="#a3a8ae",width=2,dashed=False,arrow=False,both=False):
    svg.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="7 6"' if dashed else '')+(' marker-end="url(#arrow)"' if arrow else '')+(' marker-start="url(#arrow)"' if both else '')+'/>')

def rect(x,y,w,h,stroke="#d4d7da",radius=24,fill="white",dash=False):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"'+(' stroke-dasharray="6 5"' if dash else '')+'/>')

def run_icon(x,y):
    svg.append(f'<g transform="translate({x},{y})"><path d="M-30-18L0-35L30-18V18L0 35L-30 18Z" fill="#4285f4"/><path d="M-15-12L0 0L-15 12M0-12L15 0L0 12" stroke="white" stroke-width="5" fill="none"/></g>')

def repo_icon(x,y):
    svg.append(f'<g transform="translate({x},{y})"><circle r="24" fill="#24292f"/><path d="M-7-11V9Q-7 15 0 15M-7 2Q9 2 9-9" fill="none" stroke="white" stroke-width="3"/><circle cx="-7" cy="-11" r="3" fill="white"/><circle cx="9" cy="-9" r="3" fill="white"/><circle cy="15" r="3" fill="white"/></g>')

text(45,58,"Data Flow into RepoScope AI's Data Warehouse",34,"#233b59","bold","start")
text(46,94,"An end-to-end analytics platform for open-source repository activity",19,"#79818b",anchor="start")
# Airflow sits above the integration and warehouse, like the orchestration bracket in the reference.
for angle,color in [(0,"#00b7c8"),(90,"#e84555"),(180,"#44c4a1"),(270,"#3e86d4")]:
    svg.append(f'<path d="M0 0 Q15-42 38-32L17 4Z" transform="translate(935,177) rotate({angle})" fill="{color}"/>')
text(985,171,"Apache Airflow",29,"#24364b","bold","start")
text(985,199,"Cloud Composer  |  Daily at 08:00 Paris",17,"#79818b",anchor="start")
path("M396 288V267Q396 252 411 252H1640Q1655 252 1655 267V288", "#b0b4b8",2.5)
text(1030,238,"ORCHESTRATION",12,"#93999f")
text(185,315,"Source systems",18,"#777e86")
text(525,315,"Data pipelines",18,"#777e86")
text(790,315,"Raw landing",18,"#777e86")
text(1175,315,"Data warehouse",18,"#777e86")
text(1630,315,"Analytics & AI",18,"#777e86")
# Source grouping.
rect(38,358,290,425,"#d5eeef",7,dash=True)
text(183,386,"Batch / daily collection",20,"#4b5967","bold")
for y,title,sub in [(455,"pandas","pandas-dev/pandas"),(575,"Polars","pola-rs/polars"),(695,"Dask","dask/dask")]:
    repo_icon(88,y)
    text(135,y-3,title,23,"#253346","bold","start")
    text(135,y+24,sub,14,"#858b93",anchor="start")
text(182,820,"GitHub REST API",19,"#525861","bold")
text(182,846,"Repositories, issues and milestones",15,"#858b93")
# The ingestion cloud.
path("M440 536C388 536 386 476 416 464C395 423 432 387 467 402C481 356 546 355 566 390C606 377 643 403 637 441C677 458 660 521 624 525C607 552 578 549 558 538C532 555 506 550 489 539Z", "#c4dee8",3)
run_icon(526,443)
text(526,501,"Cloud Run",24,"#3378c8","bold")
for y,end in [(455,448),(575,481),(695,516)]: path(f"M329 {y}L406 {end}",arrow=True)
text(525,592,"Python ingestion job",21,"#4b5967","bold")
text(525,622,"Collect, validate and filter PRs",16,"#858b93")
text(525,647,"Pagination and rate-limit handling",16,"#858b93")
# Storage icon and labels.
svg.append('<g transform="translate(790,469)"><path d="M-46-30H46L35 35Q0 58-35 35Z" fill="#4285f4"/><ellipse cy="-30" rx="46" ry="15" fill="#79a7f8"/><path d="M-26-10V26M0-7V33M26-10V26" stroke="white" stroke-width="5" opacity=".8"/></g>')
text(790,559,"Cloud Storage",23,"#397bc5","bold")
text(790,592,"Raw files per run",17)
text(790,620,"JSON archives + NDJSON",15,"#858b93")
path("M656 480H730",arrow=True)
path("M850 480H930",arrow=True)
text(790,695,"Validated, replay-safe loading",16,"#68727d")
text(790,722,"Staging table + MERGE",15,"#93999f")
# Warehouse container: BigQuery, dbt and explicit model layers.
rect(938,351,475,501,"#d1d4d8",55)
svg.append('<g transform="translate(1010,410)"><circle r="28" fill="#4285f4"/><circle cx="-3" cy="-3" r="13" stroke="white" stroke-width="4" fill="none"/><path d="M7 7L19 19M-10 2V-5M-3 2V-10M4 2V-3" stroke="white" stroke-width="3"/></g>')
text(1054,421,"BigQuery",35,"#4285f4","bold","start")
text(1176,466,"Raw / landing tables",18,"#5e6772")
path("M1175 483V505",arrow=True)
# dbt-like transformation symbol, with clear text branding.
svg.append('<g transform="translate(1095,544)" stroke="#ef795f" stroke-width="9" stroke-linecap="round"><path d="M-17-17L17 17M17-17L-17 17M-25 0H25M0-25V25"/></g>')
text(1138,557,"dbt",42,"#282c31","bold","start")
text(1175,594,"Freshness checks + 99 data tests",16,"#858b93")
path("M1175 610V632",arrow=True)
text(1175,664,"Curated layer",21,"#4b5967","bold")
text(1175,691,"Typed, cleaned, latest-state records",15,"#858b93")
path("M1175 706V725",arrow=True)
text(1175,757,"Star schema + SCD2 history",21,"#4b5967","bold")
text(1175,788,"4 dimensions + issue fact + snapshot",15,"#858b93")
text(1175,816,"5 business-question views",16,"#526172")
# Consumption endpoints and branched arrows.
path("M1413 602L1507 458",arrow=True)
path("M1413 602L1507 728",arrow=True)
svg.append('<g transform="translate(1610,402)"><path d="M0-34Q7-7 34 0Q7 7 0 34Q-7 7-34 0Q-7-7 0-34Z" fill="#7c63cd"/><path d="M35-36Q38-25 49-22Q38-19 35-8Q32-19 21-22Q32-25 35-36Z" fill="#5e9cf0"/></g>')
text(1610,467,"Vertex AI analyst",24,"#6652a3","bold")
text(1610,498,"Global model endpoint",16,"#858b93")
text(1610,525,"5 read-only query tools",16,"#525861")
text(1610,550,"Bounded, parameterized SQL",15,"#858b93")
# Browser / chat screen.
svg.append('<g transform="translate(1610,682)"><rect x="-44" y="-32" width="88" height="61" rx="7" stroke="#eb5966" stroke-width="4" fill="white"/><path d="M-44-16H44M-23-24H-21M-12-24H-10" stroke="#eb5966" stroke-width="3"/><path d="M-24-2H23M-24 10H8" stroke="#f18d95" stroke-width="4"/></g>')
text(1610,755,"Streamlit chat",24,"#d75160","bold")
text(1610,785,"Questions, answers and evidence",16,"#858b93")
text(1610,811,"Private Cloud Run service",16,"#525861")
path("M1610 573V638",arrow=True,both=True)
# Orchestration links, stopping above components.
path("M525 267V285M525 350V367", "#b3b7bd",1.7,True,True)
path("M1175 267V285M1175 346V351", "#b3b7bd",1.7,True,True)
text(525,338,"1. Collect and load",13,"#9299a1")
text(1175,338,"2. Transform after success",13,"#9299a1")
# Bottom infrastructure rail.
path("M396 895V915Q396 928 410 928H1640Q1655 928 1655 915V895", "#b0b4b8",2)
text(1025,969,"Terraform  /  IAM  /  Artifact Registry  /  Cloud Build  /  Cloud Logging",19,"#526172","bold")
text(1025,999,"Storage, warehouse and cloud runtimes: Paris (europe-west9)",16,"#858b93")
text(45,1040,"Observed issue coverage only; this pipeline does not claim a complete repository backlog.",14,"#9299a1",anchor="start")
svg.append('</g></svg>')
(ROOT/'docs/pipeline.svg').write_text(''.join(svg),encoding='utf-8')
print('Updated docs/pipeline.svg')
