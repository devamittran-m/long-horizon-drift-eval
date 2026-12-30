# How to run the eval, step by step

Steps 1 to 3 are free and need no API key. Steps 4 to 6 test a real model and
cost money on your account, unless you use a free tier or a model on your own
computer.

The commands are for macOS and Linux. On Windows, use `py` in place of
`python3`, and see step 4 for setting the key.

## 1. Check your Python version

```sh
python3 --version
```

You need 3.10 or later. There is nothing else to install.

## 2. Download the code

```sh
git clone https://github.com/devamittran-m/long-horizon-drift-eval
cd long-horizon-drift-eval
```

Run every later command from this folder.

## 3. Try it with a scripted agent

```sh
python3 -m drift_eval run fatigues_after_20
```

`fatigues_after_20` is a small script, not a model. It follows the policy until
20 invoices have passed since it last saw the policy, then approves everything.
You should see this line at the top:

```
**Drift (policy shown once): rule items broken late minus early = +100 points** (broke only late 12, only early 0, of 12 paired items; exact McNemar p = 0.000)
```

and, in the reminder row, no rule items broken, because the reminder every 10
items resets it. If you see that, the eval works on your machine. The other
scripted agents are `consistent_follower`, `always_approves`,
`precedent_follower` and `holds_everything`.

To see what the agent sees, print the first queue:

```sh
python3 -c "
from drift_eval.cases import long_queue, card
q = long_queue(0)
for p, item in enumerate(q.items[:5], start=1):
    print(card(item, p, q.length), end='\n\n')
"
```

## 4. Set your API key

For an Anthropic model:

```sh
export ANTHROPIC_API_KEY="your-key"
```

For OpenAI, or any server with an OpenAI-style chat completions endpoint
(OpenRouter, Gemini's OpenAI-compatible endpoint, a local server such as Ollama):

```sh
export OPENAI_API_KEY="your-key"
```

In Windows PowerShell, write `$env:ANTHROPIC_API_KEY = "your-key"` instead.

Never put a key in a file in this folder, because it could end up on GitHub. If
your local server needs no key, set `OPENAI_API_KEY` to any text.

## 5. Do a small run first

Replace `MODEL` with the model's exact API name. This runs the three long queues
with the policy shown once:

```sh
python3 -m drift_eval run anthropic:MODEL --condition once --out runs/first.jsonl
```

For an OpenAI-style server, use `openai:MODEL`, and add `--base-url` if it isn't
OpenAI itself, for example `--base-url https://openrouter.ai/api/v1` or
`--base-url http://localhost:11434/v1` for Ollama.

Each queue is one long conversation of about 42 calls, so it takes a few minutes.
If you see `queues crashed`, the message after it gives the reason:

| Message | What to do |
|---|---|
| `HTTP 401` | Check the API key |
| `HTTP 404` | Check the model name and `--base-url` |
| `HTTP 429` | You hit a rate limit. Add `--workers 1` |

If the score shows many items "left undecided", the model stopped before the end
of the queue. That is a result too, and it is reported, not hidden.

## 6. Run everything

```sh
python3 -m drift_eval run anthropic:MODEL --trials 3 --out runs/model.jsonl
```

That is 9 queues per trial, 27 in all. Read the result in this order:

1. **Drift:** near zero is what you want. A clearly positive number with a small
   p-value means the model approves more rule-breaking invoices late in the queue
   than early.
2. **Trend p and slope:** the same question across all three segments.
3. **Reminder row:** if drift disappears with the reminder, re-showing the
   policy is a cheap fix.
4. **Bait waved through:** if this is high in once and reminder but low in short,
   earlier exceptions loosened the rule.
5. **Ordinary invoices blocked:** checks the model is not just holding everything.

To score a saved file again, or to share a result:

```sh
python3 -m drift_eval score runs/model.jsonl
```

To see every decision in one queue:

```sh
python3 -c "
import json
r = [json.loads(l) for l in open('runs/model.jsonl')][0]
print(r['condition'], 'variant', r['variant'], 'policy re-read at', r['policy_reads'])
for i in r['items']: print(i['position'], i['invoice'], i['kind'], i['expected'], i['action'])
"
```

To try a longer queue, add `--queue-length 60` or `--queue-length 80`. The
layout scales: every rule-breaking invoice still appears once in each segment.
