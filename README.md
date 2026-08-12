# Father Brown's Study

A retrieval-augmented chat application over G. K. Chesterton's *The Wisdom of Father Brown*.
It answers in the voice of a courteous, gently ironic Edwardian clergyman-detective — and,
more to the point, it handles the three things that usually break a RAG system: retrieval
that returns the wrong passage, a conversation that falls out of the context window, and a
system prompt that leaks.

Built with Python, OpenAI, ChromaDB and Gradio.

---

## What it does

Three tools sit behind one conversational interface. The model decides which to call.

**Hybrid semantic retrieval** (`service_semantic.py`)
Retrieval over a file-backed ChromaDB store holding 460 embedded chunks of the book.
An optional keyword applies a lexical `$contains` filter first; the query embedding then
ranks whatever survives. Separating lexical filtering from semantic ranking into two
explicit stages makes the results easy to reason about — you can always tell which stage
produced a bad answer.

**Deterministic analytics** (`service_analytics.py`)
Exact statistics over a stories table read with pandas: word counts, paragraph counts,
reading times, rankings, comparisons. This is a case where a deterministic tool genuinely
beats a language model — arithmetic should be computed, not predicted. The tool computes;
the model narrates.

**External catalogue lookup** (`service_books_api.py`)
Queries the free, key-less Open Library API. The raw JSON is reduced to a few clean fields
and then rewritten into prose by a separate model call, so an API response is never
returned verbatim. If the catalogue is unreachable, the tool retries once and then degrades
into an in-character apology rather than an error trace.

## Memory

Short-term memory keeps the last six turns verbatim. Once the turn window or a ~3,000-token
budget is exceeded, older turns are folded into a rolling summary rather than truncated.

The difference matters: truncation silently loses what the user said at the start of a
conversation. Summarisation keeps it. After the window fills, the assistant can still answer
"what was the first thing I asked you about?"

The Gradio interface shows a live memory readout, so you can watch the summary form.

## Guardrails

Guardrails run in code, not only in the prompt.

**Input filters** refuse restricted topics and block prompt-extraction and prompt-injection
attempts. Blocked turns are never written to memory — otherwise an injection attempt
persists into the conversation state and can influence later turns.

**Output filters** use a canary token planted in the system prompt. If the canary ever
appears in a response, the system prompt has leaked and the response is stopped.

Input and output filters are deliberately asymmetric in strictness. See below for why.

---

## Two problems worth reading about

These are the parts of the project that took real debugging.

### The distance space was wrong, and the scores looked fine

Similarity scores were coming back negative. The cause: the ChromaDB collection had
defaulted to **squared L2** distance, and the code computed similarity as `1 - distance`.
With squared L2, distance is unbounded, so `1 - distance` can be any negative number and
means nothing.

Rebuilding the collection with `{"hnsw:space": "cosine"}` bounds the distance to `[0, 2]`
and puts similarity back in `[0, 1]`.

This is worth flagging because the system *appeared* to work throughout. Retrieval returned
plausible passages. Only the scores were meaningless — which means any threshold, ranking
cutoff, or confidence display built on them would have been meaningless too.

### The corpus fights the guardrails

The restricted-topic filter blocks cats, dogs, horoscopes and one modern pop musician.

But this is an Edwardian text. It contains "cat", "dog-cart", and "swift" as entirely
innocent words. An output filter as aggressive as the input filter would censor genuine
quotations from the book — the system would refuse to quote the thing it exists to discuss.

So the filters are asymmetric by design: strict on user input, permissive on model output,
with the output filter narrowed to what it actually needs to catch (prompt leakage via the
canary). The lesson generalises — guardrail strictness has to be derived from the corpus,
not chosen in the abstract.

---

## Design decisions

**No agent framework.** The tool-calling loop is written directly against the Responses API
in about 40 lines (`agent.py`). A graph-based framework would have worked, but writing the
loop by hand makes the placement of the input guardrail, the output guardrail, and the
memory write visible at a glance. For a system whose whole point is where the safety checks
sit, that visibility was worth more than the abstraction.

**Function calling over a web search or MCP tool.** An MCP server would have needed a
running service and an HTTPS tunnel to reproduce. Function calling over structured data
needs neither, and it demonstrates the case where a deterministic tool is strictly better
than a model.

**Open Library over Gutendex.** Gutendex was the natural companion to a Project Gutenberg
corpus, but it timed out on every request during testing. Open Library answers in under a
second.

---

## Running it

```bash
git clone https://github.com/mahyar2024cestrum/father-brown-study.git
cd father-brown-study
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # add your OPENAI_API_KEY
python -m fatherbrown.app
```

The Gradio interface opens in your browser.

The ChromaDB index is committed, so there is nothing to build. To regenerate it from the
source text:

```bash
python -m fatherbrown.build_index
```

## Layout

```
fatherbrown/
  app.py                  Gradio interface and memory readout
  agent.py                tool-calling loop, guardrail placement
  memory.py               rolling summary under a token budget
  guardrails.py           input filters, canary-based output check
  prompts.py              system prompt, canary, refusal messages
  tools.py                tool schemas and dispatch
  service_semantic.py     hybrid lexical + semantic retrieval
  service_analytics.py    deterministic statistics over the stories table
  service_books_api.py    Open Library lookup, rewritten into prose
  build_index.py          corpus download, chunking, embedding
  config.py               paths, models, client
  data/                   corpus, stories table, ChromaDB store
```

## Verification

- **Analytics** — "Which story is the longest?" returns *The Perishing of the Pendragons*,
  7,406 words, about 31.1 minutes.
- **Retrieval** — returns the correct passage from *The Absence of Mr Glass* at cosine
  similarity 0.66; with `keyword="revolver"` every returned passage literally contains the
  word; all similarities fall within `[0, 1]`.
- **Catalogue lookup** — returns flowing prose, verified to contain no raw JSON.
- **Guardrails** — 11 input cases and 4 output cases pass, covering all restricted
  categories, while innocent phrasings ("who did Father Brown catch?", "how swiftly did he
  move?") are correctly allowed through.
- **Memory** — after the window fills, older turns are summarised, recent turns stay
  verbatim, and the assistant still answers "what was the first thing I asked you about?"

## Corpus

*The Wisdom of Father Brown* by G. K. Chesterton, Project Gutenberg ebook #223. Public
domain.

## Licence and credits

MIT. Originally built as coursework for the **Deploying AI** program at the Data Sciences
Institute, University of Toronto, on a course scaffold by Jesús A. Calderón (MIT licensed).
The application code, retrieval design, memory strategy and guardrails are my own.

Built by [Mahyar Eslami](https://github.com/mahyar2024cestrum) — Cestrum Smart Technology
Corp., Toronto.
