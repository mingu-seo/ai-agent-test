# step07/pass_count.py — 3장: 평가 결과 파일에서 문항별로 '몇 회 중 몇 번 통과했나'를 본다
# uv run python -m step07.pass_count                 가장 최근 결과 파일
# uv run python -m step07.pass_count f05 d22         이 문항들은 모두 통과했어도 보여 준다
# uv run python -m step07.pass_count --file evals/results/<파일>.json
import argparse
import json
from pathlib import Path


def passed(r: dict) -> bool:
    """한 문항의 한 회차가 통과했나. run_eval(/ask)은 judge 칸, agent_eval은 실패 칸 세 개로 본다"""
    if "judge" in r:
        return bool(r["judge"])
    return not (r["tool_fails"] or r["hitl_fails"] or r["rule_fails"])


parser = argparse.ArgumentParser()
parser.add_argument("ids", nargs="*", help="항상 보여 줄 문항 번호 (예: f05)")
parser.add_argument("--file", type=Path, default=None, help="결과 파일 (없으면 가장 최근 것)")
args = parser.parse_args()

path = args.file or sorted(Path("evals/results").glob("*.json"))[-1]
data = json.loads(path.read_text(encoding="utf-8"))
runs = data["runs"]
n = len(runs)
print(f"{path.name} — {n}회")

for item_id in [r["id"] for r in runs[0]]:
    count = sum(passed(r) for run in runs for r in run if r["id"] == item_id)
    if count < n or item_id in args.ids:
        print(f"  {item_id}: {count}/{n}")