"""Run live AI routing checks; keep generated answers in ignored data/."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
from agent.analyst import ask
from agent.tools import VIEWS

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = yaml.safe_load((ROOT / "evaluation/questions.yaml").read_text(encoding="utf-8"))["questions"]
    results = []
    for case in cases:
        result = ask(case["question"])
        expected_view = VIEWS[case["expected_tool"]]
        passed = any(item["view"].endswith("." + expected_view) for item in result["evidence"])
        results.append({"question": case["question"], "passed": passed, **result})
        print(case["expected_tool"], "PASS" if passed else "FAIL", flush=True)
    output = ROOT / "data/agent-evaluation.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, default=str, indent=2), encoding="utf-8")
    return 0 if all(item["passed"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
