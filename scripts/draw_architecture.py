"""Generate the presentation pipeline SVG using only the Python standard library.

Keep the main data flow left to right. Build/deployment and shared controls sit
below it so supporting technologies do not obscure the pipeline.
"""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 2200, 1480
INK, MUTED = "#243b53", "#62758a"
BLUE, GREEN, PURPLE = "#367ce0", "#258577", "#7754bd"


def draw():
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
<defs><marker id="data" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{GREEN}"/></marker>
<marker id="build" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{BLUE}"/></marker>
<marker id="control" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{PURPLE}"/></marker></defs>
<rect width="{WIDTH}" height="{HEIGHT}" fill="white"/><g font-family="Arial,Segoe UI,sans-serif">''']

    def text(x, y, value, size=21, color=MUTED, bold=False, anchor="middle"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(value)}</text>')

    def rect(x, y, w, h, fill="white", stroke="#d5dee8", radius=24, dashed=False):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"'+(' stroke-dasharray="8 7"' if dashed else '')+'/>')

    def line(d, kind="data", arrow=True, both=False):
        color = {"data": GREEN, "build": BLUE, "control": PURPLE}[kind]
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3"'+(' stroke-dasharray="9 7"' if kind == "control" else '')+(f' marker-end="url(#{kind})"' if arrow else '')+(f' marker-start="url(#{kind})"' if both else '')+'/>')

    def run_icon(x, y, scale=1):
        parts.append(f'<g transform="translate({x},{y}) scale({scale})"><path d="M-30-18L0-35L30-18V18L0 35L-30 18Z" fill="{BLUE}"/><path d="M-15-12L0 0L-15 12M0-12L15 0L0 12" stroke="white" stroke-width="5" fill="none"/></g>')

    def bucket(x, y, scale=1):
        parts.append(f'<g transform="translate({x},{y}) scale({scale})"><path d="M-46-30H46L35 35Q0 58-35 35Z" fill="{BLUE}"/><ellipse cy="-30" rx="46" ry="15" fill="#8bb4f6"/><path d="M-26-10V26M0-7V33M26-10V26" stroke="white" stroke-width="5"/></g>')

    text(45, 59, "RepoScope AI | From GitHub activity to evidence-backed answers", 35, INK, True, "start")
    text(45, 99, "Daily collection, tested analytics and an AI analyst for pandas, Polars and Dask", 23, MUTED, anchor="start")

    # One cloud boundary; the explicit inference label identifies its global exception.
    rect(355, 135, 1810, 1210, "#fcfdff", "#d8e3f0", 32)
    text(385, 175, "GOOGLE CLOUD  /  reposcope-ai-516413", 23, BLUE, True, "start")
    text(2135, 175, "Regional storage and compute: Paris (europe-west9)", 21, MUTED, anchor="end")

    # Scheduler above the two ordered jobs; it does not schedule the chat service.
    for angle, color in [(0,"#00b7c8"),(90,"#e84555"),(180,"#44c4a1"),(270,"#3e86d4")]:
        parts.append(f'<path d="M0 0 Q15-42 38-32L17 4Z" transform="translate(855,235) rotate({angle})" fill="{color}"/>')
    text(915, 231, "Apache Airflow on Cloud Composer", 28, INK, True, "start")
    text(915, 263, "08:00 Europe/Paris  |  DAG and settings in Composer bucket", 20, MUTED, anchor="start")
    line("M545 355V300H1060V612H1115", "control")
    line("M545 405V420", "control")
    # Cover the line with readable labels, leaving the two task controls unambiguous.
    rect(405, 313, 280, 40, "#fcfdff", "#fcfdff", 0)
    text(545, 340, "1. Collect and load", 20, PURPLE, True)
    rect(755, 313, 350, 40, "#fcfdff", "#fcfdff", 0)
    text(930, 340, "2. Freshness + dbt after success", 20, PURPLE, True)

    for x, label in [(185,"SOURCES"),(545,"INGESTION"),(890,"RAW ARCHIVE"),(1340,"WAREHOUSE"),(1900,"ANALYTICS + AI")]:
        text(x, 390, label, 20, MUTED, True)

    # GitHub sources: source repositories are not dependencies used to implement the app.
    rect(40, 420, 290, 575, "white", "#c9e6e5", 12, True)
    text(185, 460, "GitHub REST API", 25, INK, True)
    for y, title, repo in [(535,"pandas","pandas-dev/pandas"),(660,"Polars","pola-rs/polars"),(785,"Dask","dask/dask")]:
        parts.append(f'<g transform="translate(87,{y})"><circle r="24" fill="#24292f"/><path d="M-7-11V9Q-7 15 0 15M-7 2Q9 2 9-9" fill="none" stroke="white" stroke-width="3"/><circle cx="-7" cy="-11" r="3" fill="white"/><circle cx="9" cy="-9" r="3" fill="white"/><circle cy="15" r="3" fill="white"/></g>')
        text(126, y-3, title, 26, INK, True, "start")
        text(126, y+28, repo, 18, MUTED, anchor="start")
    text(185, 885, "Repositories", 22)
    text(185, 918, "Issues + milestones", 22)
    text(185, 964, "Recent-update sample", 19, GREEN, True)

    # Ingestion cloud silhouette retains the visual language of the original overview.
    parts.append('<path d="M435 610C382 610 378 548 409 532C389 488 429 450 468 465C482 416 549 416 572 453C618 439 660 469 651 512C698 531 680 598 640 601C621 633 589 629 566 616C538 636 508 629 489 617Z" fill="white" stroke="#c6ddea" stroke-width="3"/>')
    run_icon(540, 502)
    text(540, 564, "Cloud Run Job", 27, BLUE, True)
    text(545, 690, "Python 3.12", 26, INK, True)
    text(545, 727, "Collect + validate", 23)
    text(545, 762, "Exclude pull requests", 21)
    text(545, 797, "Pagination + bounded retries", 20)
    text(545, 875, "collect.pipeline", 20, BLUE, True)
    text(545, 914, "30-day update lookback", 20)
    line("M330 548H393")

    bucket(890, 534, 1.15)
    text(890, 637, "Cloud Storage", 28, BLUE, True)
    text(890, 681, "Landing bucket", 24, INK, True)
    text(890, 721, "Run-by-run archives", 21)
    text(890, 758, "JSON + NDJSON", 22)
    text(890, 860, "Load via staging tables", 20)
    text(890, 898, "Insert-only MERGE", 22, GREEN, True)
    text(890, 934, "Same-run replay protection", 19)
    line("M682 548H825")
    line("M951 548H1085")
    text(1016, 525, "Load", 19, GREEN)

    # Warehouse layers show SQL/dbt on a real transformation job, not a separate database.
    rect(1085, 420, 510, 610, "white", "#ced9e5", 42)
    parts.append(f'<g transform="translate(1170,470)"><circle r="27" fill="{BLUE}"/><circle cx="-3" cy="-3" r="12" stroke="white" stroke-width="4" fill="none"/><path d="M7 7L19 19M-10 2V-5M-3 2V-10M4 2V-3" stroke="white" stroke-width="3"/></g>')
    text(1215, 480, "BigQuery", 33, BLUE, True, "start")
    text(1340, 526, "raw: 3 observation tables", 22, INK, True)
    line("M1340 542V566")
    rect(1115, 574, 450, 104, "#fff8f4", "#f4d5c9", 18)
    text(1340, 612, "dbt Core + SQL", 29, "#d66e50", True)
    text(1340, 647, "Python on a Cloud Run Job", 21)
    line("M1340 688V710")
    text(1340, 744, "staging + curated", 24, INK, True)
    text(1340, 778, "Typed views + latest observed state", 20)
    line("M1340 792V811")
    text(1340, 845, "marts + snapshots", 24, INK, True)
    text(1340, 878, "4 dimensions + issue fact + SCD2", 20)
    line("M1340 890V910")
    text(1340, 941, "analytics: 5 query views", 24, INK, True)
    text(1340, 998, "3 freshness checks  |  99 data tests", 20, GREEN, True)

    # Model traffic and warehouse queries are separate paths through the same agent.
    rect(1670, 420, 455, 345, "white", "#eed2da", 30)
    parts.append('<g transform="translate(1897,468)"><rect x="-38" y="-24" width="76" height="52" rx="6" stroke="#da5b74" stroke-width="4" fill="white"/><path d="M-38-9H38M-22 4H21M-22 15H5" stroke="#da5b74" stroke-width="3"/></g>')
    text(1897, 540, "Streamlit chat", 29, "#cf526d", True)
    text(1897, 576, "Private Cloud Run service", 21, INK, True)
    text(1897, 621, "Python agent + 5 read-only tools", 22)
    text(1897, 658, "Parameterized BigQuery SELECTs", 21)
    text(1897, 708, "Answers + rows + refresh times", 21)
    text(1897, 741, "Manual analyst-check Cloud Run Job", 18)
    line("M1595 942H1630V648H1670", both=True)
    line("M1897 775V840", both=True)
    text(1920, 814, "Model + tool calls", 18, MUTED, anchor="start")
    rect(1670, 850, 455, 180, "#fbf8ff", "#dfd2ee", 28)
    parts.append(f'<path d="M1730 880Q1735 900 1755 905Q1735 910 1730 930Q1725 910 1705 905Q1725 900 1730 880Z" fill="{PURPLE}"/>')
    text(1915, 911, "Google Vertex AI", 27, PURPLE, True)
    text(1897, 955, "Gemini 3.5 Flash Lite", 23, INK, True)
    text(1897, 997, "Global inference endpoint", 21, PURPLE)

    # Build/release rail makes Docker and all three container images visible.
    text(390, 1084, "BUILD AND DEPLOY", 19, BLUE, True, "start")
    rect(385, 1104, 1750, 135, "#f0f6ff", "#d5e4f8", 20)
    for x, title, detail in [(565,"Docker + Python code","3 Dockerfile targets"),(1000,"Cloud Build","Source/logs: build bucket"),(1435,"Artifact Registry","3 images pinned by digest"),(1905,"Cloud Run runtimes","Ingestion / dbt / analyst")]:
        text(x, 1151, title, 25, BLUE, True)
        text(x, 1196, detail, 20)
    for a,b in [(750,806),(1190,1230),(1640,1700)]:
        line(f"M{a} 1165H{b}", "build")

    text(1260, 1285, "Terraform  |  IAM + service accounts  |  ADC / workload identity  |  Cloud Logging", 23, INK, True)
    text(1260, 1320, "Infrastructure and permissions  /  keyless authentication  /  execution and build logs", 20)

    # Local source/checks outside the Google Cloud boundary.
    rect(40, 1104, 290, 175, "white", "#d5dee8", 16)
    text(185, 1146, "Git + GitHub", 25, INK, True)
    text(185, 1183, "GitHub Actions", 23, INK, True)
    text(185, 1218, "Source checks configured", 18)
    text(185, 1253, "Bash + gcloud: manual deploy", 17)
    line("M330 1165H385", "build")

    for x, kind, label in [(50,"data","Data / query / model interaction"),(755,"control","Airflow task order"),(1340,"build","Container build and deployment")]:
        line(f"M{x} 1391H{x+55}", kind)
        text(x+73, 1398, label, 21, MUTED, anchor="start")
    text(45, 1450, "Coverage: recently updated GitHub issues, not the complete backlog. SCD2 records only changes observed between collection runs.", 20, MUTED, anchor="start")
    parts.append("</g></svg>")
    destination = ROOT / "docs/pipeline.svg"
    destination.write_text("".join(parts), encoding="utf-8")
    print(f"Generated {destination.relative_to(ROOT)} ({WIDTH} x {HEIGHT})")


if __name__ == "__main__":
    draw()
