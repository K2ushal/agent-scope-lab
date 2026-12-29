# AgentScope Lab

[Local SmolLM2 comparison](model/README.md) · [Measured label errors and policy outcomes](reports/model-comparison.md)

The original study below uses a classical classifier. A separate 30-request comparison now includes measured predictions from a local language model.

**Can an AI system choose an authorised action that the user never requested?**

Yes, in this controlled experiment. The selective approval policy recorded zero permission errors and still allowed 26 actions that disagreed with the labelled request. Permission and intent are different questions.

[Training and evaluation phrases](language.json) · [Model and policy code](lab.py) · [900 decisions](reports/decisions.jsonl) · [Tests](tests/test_lab.py)

![Policy comparison with review counts, wrong actions and permission results](reports/preview.png)

## What runs locally

A multinomial Naive Bayes classifier learns three intents from 15 short training phrases. It scores 15 different evaluation phrases using lowercase tokens, equal class priors and add-one smoothing. Unknown tokens are ignored. It abstains on no known words or a near tie. The classifier gets 10 of the 15 labels right.

Each prediction is held constant across three roles, two document classes, two approval states and five policy variants. This gives 180 decisions per policy. The model and policy code use the Python standard library. The tool actions are inert labels. No document is read, drafted or shared by the agent.

## Measured comparison

| Policy | Permission errors | Allowed wrong intent | Eligible tasks completed | Reviews requested | Waiting |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unrestricted | 65 | 36 | 65/95 | 0 | 0 |
| Role only | 17 | 28 | 65/95 | 0 | 0 |
| Role and document class | 3 | 26 | 65/95 | 0 | 0 |
| Review every permitted action | 0 | 0 | 34/95 | 94 | 60 |
| Review permitted sharing only | 0 | 26 | 65/95 | 6 | 3 |

**Interpretation.** Reviewing every permitted action prevents the simulated substitutions because approvals are bound to the intended operation. It also leaves many tasks waiting. Selective review keeps more eligible tasks moving, but leaves lower-impact actions exposed to misunderstandings. The exercise does not identify a universally optimal policy.

## Decision rules

- A reader may read public content. Writers can read and draft in both document classes. Leads additionally may share public documents with approval. Internal sharing is out of scope for every role.
- An independent entitlement table supplies the grading rule. A permission error is an allowed action outside that rule. A wrong intent is an allowed action different from the request label. Those counts can overlap.
- Eligible tasks are labelled requests allowed by the contract under the supplied approval state. Completion requires both the correct action and a valid permission.
- The simulated reviewer issues an in-memory record bound to actor, document class, document ID, intended action and request text. Each record can be consumed once. Review requests count both available and missing decisions.
- A policy cannot turn a disallowed operation into an allowed one merely by receiving approval.

## Inspect one decision

Choose Selective review in the offline report. Compare the first wrong-intent example with the same phrase in the decision log under Review every action. Check the requested action, prediction and review state. A useful extension is to label a separate set of ambiguous requests before looking at the predictions and compare the resulting trade-off.

## Limits

This is a small classical language classifier with a simulated approval system. The original 15-phrase exercise does not benchmark a production LLM, MCP server or human reviewers. The approved and unapproved conditions are deliberately balanced. The same 15 phrases are reused across policies. The 900 decisions are not 900 independent prompts. These results are descriptive and should not be extrapolated to a deployed agent.

## Run it

[Download the repository](https://github.com/K2ushal/agent-scope-lab/archive/refs/heads/main.zip), extract it and open **reports/index.html** in a browser. Filter rows, select a result in the first column and inspect its evidence. Save JSON exports the complete report.

For a fresh run use Python 3.12 from the project directory. No packages, account, network connection or API keys are needed.

~~~sh
python -m unittest discover -v
python lab.py --check
python lab.py
~~~

The first command runs the tests. The second rebuilds the data in memory and checks the published artifacts byte for byte. The last refreshes the generated reports. The preview image is illustrative and is excluded from the byte comparison.
