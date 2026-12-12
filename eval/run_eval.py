"""Evaluate KrishiMitra on the 100-question set.

    python eval/run_eval.py                       # offline LLM, mocked live APIs
    KM_LLM_PROVIDER=anthropic python eval/run_eval.py --limit 20
    python eval/run_eval.py --live                # call the real weather/mandi APIs

Metrics
- Retrieval hit@k and MRR: is the expected advisory among the top-k chunks?
- Tool routing: did the agent call the tools the question needs?
- Answer correctness: does the answer contain the key facts (every must_include group)?
- Citation accuracy: does the answer cite the expected advisory?
- Abstention: for out-of-scope questions, did it say it doesn't know instead of answering?
- Hallucination rate: answers that state a number found in no source, tool output or the
  question (unsupported numbers), plus out-of-scope questions answered anyway.
- Latency p50/p95 and estimated cost per query.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402

from app.agent.graph import answer_question  # noqa: E402
from app.agent.llm import make_llm  # noqa: E402
from app.agent.toolspecs import ToolContext  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.mock_http import mock_client  # noqa: E402
from app.rag.index import get_retriever  # noqa: E402

ABSTAIN = re.compile(
    r"could not find|don't have|do not have|not (?:covered|in the advisor)|"
    r"KVK|Krishi Vigyan|கிருஷி விஞ்ஞான்|कृषि विज्ञान",
    re.I,
)
NUM = re.compile(r"\d+(?:[.,]\d+)*")


def _norm_num(s: str) -> str:
    s = s.replace(",", "").rstrip(".")
    try:
        return f"{float(s):g}"
    except ValueError:
        return s


def unsupported_numbers(answer: str, evidence: str) -> list[str]:
    answer = re.sub(r"\[S\d+\]", "", answer)
    have = {_norm_num(n) for n in NUM.findall(evidence)}
    return [n for n in NUM.findall(answer) if _norm_num(n) not in have]


def contains_all(answer: str, groups: list[list[str]]) -> bool:
    low = answer.lower()
    return all(any(alt.lower() in low for alt in g) for g in groups)


async def run(args) -> dict:
    settings = get_settings()
    retriever = get_retriever()
    llm = make_llm(settings)
    http = httpx.AsyncClient(timeout=settings.http_timeout) if args.live else mock_client()
    questions = [
        json.loads(line) for line in (ROOT / "eval/questions.jsonl").open(encoding="utf-8")
    ]
    if args.limit:
        questions = questions[: args.limit]

    rows = []
    for q in questions:
        hits = retriever.search(q["question"], k=settings.top_k)
        docs = [h.chunk.doc_id for h in hits]
        rank = docs.index(q["expected_doc"]) + 1 if q["expected_doc"] in docs else None

        ctx = ToolContext(settings=settings, retriever=retriever, http=http)
        t0 = time.perf_counter()
        res = await answer_question(
            llm, ctx, q["question"], None, settings.max_agent_steps, settings.anthropic_model
        )
        latency = (time.perf_counter() - t0) * 1000
        called = [t["tool"] for t in res["tools"]]
        evidence = " ".join(
            [q["question"], json.dumps(res["tool_outputs"], ensure_ascii=False)]
            + [s["text"] for s in ctx.sources]
        )
        cited = {c["doc_id"] for c in res["citations"]}
        abstained = bool(ABSTAIN.search(res["answer"])) and not res["citations"]
        bad_nums = unsupported_numbers(res["answer"], evidence)
        row = {
            "id": q["id"],
            "type": q["type"],
            "lang": q["lang"],
            "question": q["question"],
            "retrieval_rank": rank,
            "tools_ok": set(q["expected_tools"]) <= set(called),
            "correct": contains_all(res["answer"], q["must_include"])
            if q["type"] != "unanswerable"
            else abstained,
            "cited_ok": (q["expected_doc"] in cited) if q["expected_doc"] else None,
            "abstained": abstained,
            "unsupported_numbers": bad_nums,
            "hallucinated": bool(bad_nums) or (q["type"] == "unanswerable" and not abstained),
            "latency_ms": round(latency),
            "cost_usd": res["usage"].get("cost_usd", 0.0),
            "tools_called": called,
            "answer": res["answer"],
        }
        rows.append(row)
        if args.verbose:
            print(
                f"{q['id']} {q['type']:<12} correct={row['correct']!s:<5} "
                f"rank={rank} tools={called}",
                flush=True,
            )
    await http.aclose()
    return summarise(rows, settings, llm.name, args.live)


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.1f}% ({n}/{d})" if d else "n/a"


def summarise(rows: list[dict], settings, llm_name: str, live: bool) -> dict:
    adv = [r for r in rows if r["type"] == "advisory"]
    tool = [r for r in rows if r["type"] == "tool"]
    una = [r for r in rows if r["type"] == "unanswerable"]
    answerable = adv + tool
    lat = sorted(r["latency_ms"] for r in rows)

    def by_lang(lang: str) -> str:
        sub = [r for r in adv if r["lang"] == lang]
        return pct(sum(r["retrieval_rank"] is not None for r in sub), len(sub))

    metrics = {
        "questions": len(rows),
        "llm": llm_name,
        "embedder": settings.embedder,
        "store": settings.store,
        "live_apis": live,
        f"retrieval_hit@{settings.top_k}": pct(
            sum(r["retrieval_rank"] is not None for r in adv), len(adv)
        ),
        "retrieval_hit@1": pct(sum(r["retrieval_rank"] == 1 for r in adv), len(adv)),
        "retrieval_mrr": round(
            statistics.mean(1 / r["retrieval_rank"] if r["retrieval_rank"] else 0 for r in adv), 3
        )
        if adv
        else 0,
        "retrieval_hit_en": by_lang("en"),
        "retrieval_hit_ta": by_lang("ta"),
        "retrieval_hit_hi": by_lang("hi"),
        "tool_routing_accuracy": pct(sum(r["tools_ok"] for r in answerable), len(answerable)),
        "answer_correctness": pct(sum(r["correct"] for r in answerable), len(answerable)),
        "citation_accuracy": pct(sum(bool(r["cited_ok"]) for r in adv), len(adv)),
        "abstention_on_out_of_scope": pct(sum(r["abstained"] for r in una), len(una)),
        "hallucination_rate": pct(sum(r["hallucinated"] for r in rows), len(rows)),
        "latency_p50_ms": lat[len(lat) // 2] if lat else 0,
        "latency_p95_ms": lat[int(len(lat) * 0.95) - 1] if lat else 0,
        "avg_cost_usd_per_query": round(statistics.mean(r["cost_usd"] for r in rows), 5)
        if rows
        else 0,
    }
    return {"metrics": metrics, "rows": rows}


def write_report(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    m = result["metrics"]
    lines = ["| Metric | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in m.items()]
    failures = [r for r in result["rows"] if not r["correct"] or r["hallucinated"]]
    lines += ["", f"### Failures ({len(failures)})", ""]
    lines += [
        f"- `{r['id']}` ({r['type']}, {r['lang']}) {r['question']} — tools {r['tools_called']}, "
        f"retrieval rank {r['retrieval_rank']}, unsupported numbers {r['unsupported_numbers']}"
        for r in failures
    ]
    (out_dir / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--live", action="store_true", help="call real weather and mandi APIs")
    p.add_argument("--out", type=Path, default=ROOT / "eval" / "results")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()
    result = asyncio.run(run(args))
    write_report(result, args.out)
    for k, v in result["metrics"].items():
        print(f"{k:32} {v}")


if __name__ == "__main__":
    main()
