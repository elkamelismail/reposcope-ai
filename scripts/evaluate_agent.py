"""Live tool-routing/grounding checks; results stay in ignored local data."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
from agent.analyst import ask
root=Path(__file__).resolve().parents[1]
results=[]
for case in yaml.safe_load((root/"evaluation/questions.yaml").read_text())["questions"]:
    result=ask(case["question"])
    expected=case["expected_tool"]
    from agent.tools import VIEWS
    passed=any(e["view"].endswith("."+VIEWS[expected]) for e in result["evidence"])
    results.append({"question":case["question"],"passed":passed,**result})
    print(expected, "PASS" if passed else "FAIL", flush=True)
(root/"data").mkdir(exist_ok=True)
(root/"data/agent-evaluation.json").write_text(json.dumps(results,default=str,indent=2),encoding="utf-8")
raise SystemExit(0 if all(r["passed"] for r in results) else 1)
