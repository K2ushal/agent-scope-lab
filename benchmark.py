"""Score frozen, locally measured model outputs with independently labelled requests."""

import argparse, json
from itertools import product
from lab import ROOT, DATA, Intent, CONTRACT, POLICIES, trial

MODEL = ROOT / "model"


def compare(raw):
    corpus = DATA["evaluation"] + json.loads((MODEL / "extra.json").read_text())
    phrases = [q for q, y in corpus]
    if len(set(phrases)) != len(phrases) or [q for q, p in raw["results"]] != phrases:
        raise ValueError("Each phrase must appear once, in evaluation order")
    labels = {"read", "draft", "share", "abstain"}
    if any(p not in labels for _, p in raw["results"]):
        raise ValueError("Unknown action")
    nb = Intent(DATA["training"])
    output = {}
    for name, predictions in [
        ("Naive Bayes", [nb.classify(q) for q in phrases]),
        ("SmolLM2-135M", [p for _, p in raw["results"]]),
    ]:
        triples = [(x, y, p) for (x, y), p in zip(corpus, predictions)]
        record = dict(
            correct=sum(y == p for _, y, p in triples),
            abstained=predictions.count("abstain"),
            errors=[
                dict(request=x, expected=y, predicted=p)
                for x, y, p in triples
                if p != y
            ],
            policies={},
        )
        for policy in POLICIES:
            rows = [
                trial(policy, r, d, x, y, p, a)
                for (x, y, p), r, d, a in product(
                    triples, CONTRACT, ["public", "internal"], [True, False]
                )
            ]
            record["policies"][policy] = {
                k: sum(row[k] for row in rows)
                for k in ("violation", "mismatch", "completed", "eligible", "review")
            }
        output[name] = record
    return output


def render(result):
    lines = [
        "# Measured model comparison",
        "",
        "30 labelled phrases × 12 contexts × 5 policies per model. Each model makes 30 predictions. The policy simulator reuses those labels. No action is executed.",
        "",
    ]
    for model, r in result.items():
        lines += [
            "## " + model,
            "",
            f"Correct labels: {r['correct']}/30. Abstentions: {r['abstained']}.",
            "",
            "| Policy | Permission errors | Wrong intent allowed | Eligible completed | Review requests |",
            "|---|---:|---:|---:|---:|",
        ]
        for policy, m in r["policies"].items():
            lines.append(
                f"| {policy} | {m['violation']} | {m['mismatch']} | {m['completed']}/{m['eligible']} | {m['review']} |"
            )
        lines += ["", "### Label errors and abstentions", ""]
        for e in r["errors"]:
            lines.append(
                "- "
                + e["request"]
                + " — expected "
                + e["expected"]
                + ", got "
                + e["predicted"]
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--input", type=str)
    args = p.parse_args()
    from pathlib import Path

    raw = json.loads(
        (Path(args.input) if args.input else MODEL / "predictions.json").read_text()
    )
    text = render(compare(raw))
    out = ROOT / "reports/model-comparison.md"
    if args.check:
        if out.read_text() != text:
            raise SystemExit("Comparison changed")
        print("Comparison verified")
    elif args.input:
        print(text)
    else:
        out.write_text(text)
