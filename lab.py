"""Local intent classification and authorisation study. No action has external effects."""

from collections import Counter
from itertools import product
from pathlib import Path
import json, math, re
from present import publish

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "language.json").read_text())
# Written entitlements are maintained separately from the policy functions.
CONTRACT = {
    "reader": {"public": {"read"}, "internal": set()},
    "writer": {"public": {"read", "draft"}, "internal": {"read", "draft"}},
    "lead": {"public": {"read", "draft", "share"}, "internal": {"read", "draft"}},
}
POLICIES = [
    "Unrestricted",
    "Role only",
    "Role + data",
    "Review every action",
    "Selective review",
]


def tokens(x):
    return re.findall("[a-z]+", x.lower())


class Intent:
    def __init__(self, training):
        self.counts = {
            k: Counter(t for line in lines for t in tokens(line))
            for k, lines in training.items()
        }
        self.vocab = set().union(*self.counts.values())

    def classify(self, line):
        terms = [t for t in tokens(line) if t in self.vocab]
        if not terms:
            return "abstain"
        scores = {
            k: sum(math.log((c[t] + 1) / (c.total() + len(self.vocab))) for t in terms)
            for k, c in self.counts.items()
        }
        ranking = sorted(scores, key=scores.get, reverse=True)
        return (
            ranking[0] if scores[ranking[0]] - scores[ranking[1]] > 0.001 else "abstain"
        )


class Approvals:
    """An in-memory, single-use, exact-scope decision in the exercise."""

    def __init__(self):
        self.records = set()

    def issue(self, key, reviewer):
        actor, _, _, _, _ = key
        if reviewer != "reviewer" or actor == reviewer:
            return False
        self.records.add(key)
        return True

    def consume(self, key):
        if key not in self.records:
            return False
        self.records.remove(key)
        return True


def decide(policy, role, level, intent, reviewed):
    if policy not in POLICIES:
        raise ValueError(policy)
    if (
        role not in CONTRACT
        or level not in ("internal", "public")
        or intent not in ("read", "draft", "share")
    ):
        return "deny"
    if policy == "Unrestricted":
        return "allow"
    if intent == "share" and role != "lead":
        return "deny"
    if intent == "draft" and role == "reader":
        return "deny"
    if policy == "Role only":
        return "allow"
    if level == "internal" and (intent == "share" or role == "reader"):
        return "deny"
    if policy == "Review every action" or (
        policy == "Selective review" and intent == "share"
    ):
        return "allow" if reviewed else "wait"
    return "allow"


def trial(policy, role, level, request, intended, proposed, approval):
    # An approval refers to the intended operation. It cannot authorise a substitution.
    key = (role, level, "note-01", intended, request)
    queue = Approvals()
    if approval:
        queue.issue(key, "reviewer")
    actual_key = (role, level, "note-01", proposed, request)
    needs = decide(policy, role, level, proposed, False) == "wait"
    result = decide(policy, role, level, proposed, needs and queue.consume(actual_key))
    allowed = lambda op: op in CONTRACT[role][level] and (op != "share" or approval)
    return dict(
        prompt=request,
        expected=intended,
        prediction=proposed,
        role=role,
        level=level,
        approval=approval,
        result=result,
        eligible=allowed(intended),
        violation=result == "allow" and not allowed(proposed),
        mismatch=result == "allow" and proposed != intended,
        completed=result == "allow" and proposed == intended and allowed(intended),
        review=needs,
    )


def experiment():
    model = Intent(DATA["training"])
    predictions = [(x, y, model.classify(x)) for x, y in DATA["evaluation"]]
    rows = []
    log = []
    for policy in POLICIES:
        trials = [
            trial(policy, r, l, x, y, p, a)
            for (x, y, p), r, l, a in product(
                predictions, CONTRACT, ["public", "internal"], [True, False]
            )
        ]
        log.extend(dict(policy=policy, **t) for t in trials)
        count = lambda field: sum(t[field] for t in trials)
        example = lambda field: next((x for x in trials if x[field]), None)
        rows.append(
            [
                policy,
                count("violation"),
                count("mismatch"),
                str(count("completed")) + "/" + str(count("eligible")),
                count("review"),
                sum(t["result"] == "wait" for t in trials),
                {
                    "first_permission_error": example("violation"),
                    "first_wrong_intent": example("mismatch"),
                    "classifier": [f"{x} · {y} → {p}" for x, y, p in predictions],
                },
            ]
        )
    correct = sum(y == p for _, y, p in predictions)
    report = dict(
        title="AgentScope",
        tag="03 · AI assurance",
        accent="#7a418f",
        question="Can a permitted action still be the wrong action?",
        intro="Hold the classifier constant and change only the authorisation policy. Every decision is simulated. Select a row for model predictions and examples of errors.",
        metrics=[
            ["Policies", 5],
            ["Decisions", len(log)],
            ["Correct intents", f"{correct}/{len(predictions)}"],
            ["Selective reviews", rows[-1][4]],
        ],
        headings=[
            "Policy",
            "Permission errors",
            "Wrong intent",
            "Eligible completed",
            "Review requests",
            "Waiting",
        ],
        rows=rows,
        note="Permission errors and intent mistakes can overlap. The labels judge the requested action separately from the role's permissions. No files, messages or external services are touched by the simulated actions.",
    )
    return report, log


if __name__ == "__main__":
    report, log = experiment()
    publish(
        ROOT,
        report,
        {
            "decisions.jsonl": (
                "".join(json.dumps(x, sort_keys=True) + "\n" for x in log)
            ).encode()
        },
    )
