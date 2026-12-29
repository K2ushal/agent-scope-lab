# Local language model comparison

[Results and error list](../reports/model-comparison.md) · [Raw predictions](predictions.json) · [Scoring code](../benchmark.py)

A local CPU run compared the existing multinomial Naive Bayes classifier with a quantised [SmolLM2-135M-Instruct model](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct). The extension retains the original 15 evaluation phrases and adds 15 distinct requests in extra.json. Each phrase is evaluated separately in a fresh model context. A grammar restricts output to read, draft, share or abstain. Only phrase text reaches the model. The evaluation labels are reserved for scoring.

**Finding.** The smaller statistical baseline classified 19 of 30 correctly. SmolLM2 classified 12 correctly. With selective review, the language model allowed only eight wrong-intent actions against the baseline's 42, but it also completed only 46 of 190 eligible tasks against 118. Counting mistakes alone would reward a system that does little useful work. Some descriptions are ambiguous and the sample was written for this exercise. Neither result estimates population accuracy.

## Reproduce without model weights

From the repository root, run:

~~~sh
python benchmark.py --check
python -m unittest discover -v
~~~

The captured outputs are sufficient to reproduce the scoring. Each model contributed 30 predictions. Reusing them across 12 contexts and five policies gives 1,800 simulated decisions per model. The simulator does not execute tools. Reviews assume an ideal reviewer who approves only the intended action. The original 15-phrase report remains separate.

## Optional fresh inference

The measured environment used Linux x86-64, Node 24, two CPU threads, a 512-token context, greedy decoding, seed 7 and a maximum of eight output tokens. Two local runs produced identical output files. Different runtime builds or hardware can change predictions.

Download the pinned [Q4_K_M GGUF file](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf) separately. The runner checks its SHA-256 against the recorded weight digest. No weights are committed. Install the prebuilt runtime inside model/ on a compatible Linux x64 host.

~~~sh
cd model
npm install --ignore-scripts --no-save --no-package-lock node-llama-cpp@3.14.2 @node-llama-cpp/linux-x64@3.14.2
node infer.mjs /path/to/SmolLM2-135M-Instruct-Q4_K_M.gguf > fresh.json
cd ..
python benchmark.py --input model/fresh.json
~~~

## Independent exercise

Label ten new requests before running inference. Keep the prompt fixed. Record ambiguous labels explicitly. Explain which policy you would deploy for a public document viewer versus a private writing tool. Include completion, waiting decisions and wrong intent in the justification.
