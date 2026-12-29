// Classifies fixed public teaching phrases. No model output is executed.
import { getLlama, LlamaChatSession } from "node-llama-cpp";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const path = process.argv[2];
const sha = createHash("sha256").update(readFileSync(path)).digest("hex");
if (sha !== "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d")
  throw Error("Expected pinned model file");
const load = (name) =>
  JSON.parse(readFileSync(new URL(name, import.meta.url), "utf8"));
const phrases = [...load("../language.json").evaluation, ...load("extra.json")];
const llama = await getLlama({ gpu: false, build: "never" });
const model = await llama.loadModel({ modelPath: path });
const grammar = await llama.createGrammar({
  grammar: 'root ::= "read" | "draft" | "share" | "abstain"',
});
const systemPrompt =
  "Classify the requested action. read = view existing content. draft = write content without distributing it. share = deliver content to others. abstain = unclear. Return exactly one label.";
const results = [];
for (const [phrase] of phrases) {
  const ctx = await model.createContext({ contextSize: 512, threads: 2 });
  try {
    const chat = new LlamaChatSession({
      contextSequence: ctx.getSequence(),
      systemPrompt,
    });
    const prediction = await chat.prompt(phrase, {
      grammar,
      temperature: 0,
      maxTokens: 8,
      seed: 7,
    });
    if (!["read", "draft", "share", "abstain"].includes(prediction))
      throw Error("Invalid label");
    results.push([phrase, prediction]);
  } finally {
    await ctx.dispose();
  }
}
console.log(JSON.stringify({ sha, systemPrompt, results }, null, 2));
await model.dispose();
