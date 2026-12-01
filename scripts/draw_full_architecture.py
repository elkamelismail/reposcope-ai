"""Full deployment and data architecture. Run from any working directory."""
from pathlib import Path
from html import escape
import yaml
ROOT=Path(__file__).resolve().parents[1]
s=yaml.safe_load((ROOT/"config/settings.yaml").read_text(encoding="utf-8"))
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="2240" height="1660" viewBox="0 0 2240 1660"><defs>']
colors={"data":"#25846e","image":"#3b82d0","control":"#9163b5","infra":"#929ba7"}
for key,color in colors.items():
 parts.append(f'<marker id="{key}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{color}"/></marker>')
parts.append('</defs><rect width="2240" height="1660" fill="white"/><g font-family="Arial,Segoe UI,sans-serif">')
def text(x,y,value,size=18,color="#566273",bold=False,anchor="start"):
 parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(value)}</text>')
def box(x,y,w,h,title,lines,color="#3b82d0",fill="white"):
 parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="17" fill="{fill}" stroke="{color}" stroke-width="1.8"/>')
 text(x+18,y+31,title,21,color,True)
 for i,line in enumerate(lines):text(x+18,y+59+i*23,line,16)
def edge(d,kind="data",both=False):
 c=colors[kind]
 parts.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{2 if kind != "infra" else 1.6}"'+(' stroke-dasharray="7 6"' if kind in ('control','infra') else '')+f' marker-end="url(#{kind})"'+(f' marker-start="url(#{kind})"' if both else '')+'/>')
text(36,55,"RepoScope AI | Complete deployment architecture",36,"#233b59",True)
text(36,89,"Source -> Docker build -> registry -> cloud execution -> warehouse -> conversational analytics",20)
parts.append('<rect x="360" y="125" width="1840" height="1450" rx="25" fill="#fbfdff" stroke="#9cb8d3" stroke-width="2"/>')
text(386,162,"GOOGLE CLOUD  /  "+s['gcp']['project_id'],24,"#315675",True)
text(386,192,"Regional storage and execution: Paris (europe-west9). Vertex inference: global. IAM and API enablement are project-level.",17)
box(30,230,285,225,"Local development",["Python, dbt and Airflow code","Dockerfile + cloudbuild.yaml","Shared YAML configuration","Git repository + source checks","No local Docker daemon needed"],"#68798c")
box(30,510,285,145,"Terraform CLI",["Provision cloud resources + IAM","ADC authentication","Local state / plans: Git-ignored"],"#8b61af")
box(30,790,285,200,"GitHub REST API",["pandas-dev/pandas","pola-rs/polars","dask/dask","Repos + issues + milestones","Recent-update collection"],"#424c59")
box(30,1170,285,145,"User browser",["Authenticated gcloud proxy","or local Streamlit + ADC","Questions, answers, evidence"],"#25846e")
box(410,230,300,145,"Cloud Build",["Builds Docker targets in GCP","ingestion / transformation","analyst","Dedicated build identity"])
box(770,230,350,145,"Artifact Registry",[s['orchestration']['artifact_repository']+" (Docker repository)","3 images, deployed by digest","config/images.yaml","europe-west9-docker.pkg.dev"])
box(1200,230,460,145,"Cloud Composer / Airflow",[s['airflow']['environment_name']+" | Composer 3","DAG: "+s['airflow']['dag_id'],"08:00 Europe/Paris | max 1 active run","collect_and_load >> freshness_and_dbt_build"],"#9163b5")
box(1770,230,390,145,"Vertex AI | GLOBAL",[s['agent']['model'],"Owner-approved global inference","Bounded function-calling loop","No API keys; workload credentials"],"#9163b5","#faf7fd")
box(410,440,300,135,"Build source / log bucket",[s['orchestration']['build_bucket'],"Allowlisted source archives + logs","Private; 7-day lifecycle cleanup"])
box(1200,440,460,135,"Composer-managed DAG bucket",["Terraform uploads two objects:","dags/reposcope_pipeline.py","dags/config/settings.yaml"],"#9163b5")
# Build/deployment links use blue, orchestration uses purple.
edge('M315 330H345V510H410','image');text(330,485,'source',13,'#3b82d0')
edge('M560 440V375','image',True);text(575,411,'build input / logs',14,'#3b82d0')
edge('M710 300H770','image');text(731,286,'push',13,'#3b82d0',anchor='middle')
edge('M315 414H335V615H1430V575','control');text(905,603,'Terraform uploads DAG + shared config',15,'#9163b5',anchor='middle')
edge('M1430 440V375','control')
edge('M315 580H360','infra');text(35,692,'Terraform manages the project resources',15,'#7c8795')
# The container image bus deliberately routes through the whitespace between lanes.
edge('M945 375V660H560V780','image')
edge('M945 660H975V780','image')
edge('M945 660H1410V780','image')
edge('M1410 660H1920V780','image')
text(1080,644,'Pinned Docker images -> runtime revisions',16,'#3b82d0')
edge('M1200 303H1160V705H560V780','control')
text(620,724,'Airflow invokes ingestion and waits',15,'#9163b5')
box(410,780,300,150,"Cloud Run job: ingestion",[s['orchestration']['ingestion_job'],"Python collect -> validate -> upload","Load staging tables -> MERGE","Identity: reposcope-ingestion"])
box(810,780,330,150,"Cloud Run job: dbt",[s['orchestration']['transformation_job'],"Source freshness -> dbt build","16 models + snapshot + 99 tests","Identity: reposcope-transformation"])
box(1230,780,360,150,"Private Cloud Run service",[s['agent']['service_name'],"Streamlit chat + agent + 5 query tools","IAM-authenticated; min 0 / max 1","Identity: reposcope-analyst"],"#25846e")
box(1750,780,340,150,"Cloud Run check job",[s['agent']['service_name']+"-check","Manual smoke test; no schedule","Same analyst image + identity","Checks BigQuery + Vertex access"])
edge('M315 873H410')
edge('M710 853H810','control');text(760,837,'success',14,'#9163b5',anchor='middle')
edge('M1970 375V610H1410V780','data',True);text(1805,594,'Model request / tool calls / answer',15,'#25846e',anchor='middle')
edge('M315 1243H343V970H1410V930','data',True);text(1010,957,'IAM-authenticated chat / evidence',15,'#25846e')
box(410,1050,300,145,"Raw landing bucket",[s['landing']['bucket_name'],"runs/<run_id>/raw/*.json","runs/<run_id>/load/*.ndjson","Private; immutable replay checks"])
edge('M560 930V1050')
# BigQuery boundary and all six dataset resources.
parts.append('<rect x="765" y="1005" width="910" height="390" rx="24" fill="white" stroke="#a9bfda" stroke-width="2"/>')
text(785,1034,'BIGQUERY | Paris | durable raw tables by Terraform; analytical models by dbt',16,'#3b82d0',True)
box(790,1055,260,100,"reposcope_raw",["repositories / issues / milestones","Partitioned observation history"],"#3b82d0")
box(1090,1055,260,100,"reposcope_staging",["3 typed extraction views","JSON -> typed columns"],"#3b82d0")
box(1390,1055,260,100,"reposcope_curated",["3 latest-state entity tables","Cleaned and deduplicated"],"#3b82d0")
box(790,1210,260,110,"reposcope_marts",["4 dimensions + fct_issues","Repository / author / milestone","Date and issue measures"],"#3b82d0")
box(1090,1210,260,110,"reposcope_snapshots",["issues_snapshot (SCD2)","State / title / milestone","Observed version intervals"],"#9163b5")
box(1390,1210,260,110,"reposcope_analytics",["5 business-question views","Status / closure / weekly","Stale issues / tracked changes"],"#25846e")
edge('M710 1123H790')
edge('M975 930V991H1220V1005','control');text(994,987,'dbt builds the five transformation datasets',14,'#9163b5')
edge('M1050 1105H1090');edge('M1350 1105H1390')
edge('M1520 1155V1180H920V1210');edge('M1520 1155V1195H1220V1210')
edge('M920 1320V1364H1520V1320');edge('M1350 1260H1390')
edge('M1650 1260H1705V950H1490V930','data',True)
text(1685,1042,'Read-only queries',14,'#25846e',anchor='end')
box(1750,1050,340,135,"Cloud Logging",["Cloud Run stdout / stderr","Composer / Airflow task logs","Managed platform logging","No custom log sink created"],"#7d8a99")
edge('M1920 930V1050','infra');edge('M1590 885H1719V1117H1750','infra')
box(1750,1210,340,185,"Project APIs",["Storage, BigQuery, IAM, Service Usage","Cloud Run, Artifact Registry, Build","Composer and Vertex AI","Earlier Workflows / Scheduler APIs","remain enabled; no old runtime","Full API list in resource inventory"],"#7d8a99")
parts.append('<rect x="410" y="1425" width="1680" height="130" rx="17" fill="#f5f7fa" stroke="#ccd4de"/>')
text(430,1453,'IAM | Five application service accounts | Workload credentials; no exported keys',19,'#526172',True)
for x,name,a,b in [(430,'reposcope-build','Registry writer','Build-bucket object access'),(760,'reposcope-ingestion','Landing-bucket object access','Raw dataset editor + jobUser'),(1090,'reposcope-transformation','Raw reader; 5 dataset editors','BigQuery jobUser'),(1420,'reposcope-airflow','Composer worker; Run viewer','Invoker on both pipeline jobs'),(1750,'reposcope-analyst','Analytics/marts/snapshots reader','BigQuery jobUser + Vertex user')]:
 text(x,1482,name,17,'#334155',True);text(x,1506,a,14);text(x,1528,b,14)
# Legend and qualifications.
for x,key,label in [(36,'data','Data / query / model interaction'),(590,'image','Docker build / image deployment'),(1150,'control','Orchestration / DAG deployment'),(1730,'infra','Provisioning / platform logs')]:
 edge(f'M{x} 1605H{x+43}',key);text(x+58,1611,label,16,colors[key])
text(36,1643,'Solid endpoints and labels show logical resources; Google-managed Composer internals are abstracted. Issue coverage is a recent-updates sample, not the complete backlog.',14,'#7e8896')
parts.append('</g></svg>')
(ROOT/'docs/architecture-full.svg').write_text(''.join(parts),encoding='utf-8')
print('Generated docs/architecture-full.svg')
