# Research assistant validation

## What can produce an answer?

The default assistant is a deterministic analytical query tool in [TypeScript](../web/src/assistant.ts). It classifies the outcome, comparison, year and geography, checks for unsupported requests, selects reviewed rows and formats a response with a source. A follow-up can carry forward a supported context. Other pages' filters do not change its estimand. The conversation lives in page memory. Prompts are never executed as SQL, Python or file paths.

For example, “Did Medicaid expansion reduce employment?” selects the clustered employment coefficient, translates the fraction to percentage points, includes the interval and avoids concluding that the true effect is zero. “How does Illinois compare with Texas?” compares levels in the released state table. It cannot turn a state gap into a causal effect. For an uninsured contrast it negates the any-coverage slope and reverses the endpoints. Impossible probabilities, duplicate or missing main rows, nonfinite values and inverted intervals block the numerical response.

## Test results

| Check | Observed result |
|---|---:|
| Original development set before revisions | 142 / 148 |
| Same set after revisions | 148 / 148 |
| Numerical checks, including units and source | 91 / 91 |
| Expected abstentions | 47 / 47 |
| Supported qualitative responses | 10 / 10 |
| Follow-ups, overlapping categories above | 11 / 11 |
| Additional edge cases, first pass | 30 / 52 |
| Additional edge cases, revised | 52 / 52 |

The 200 curated checks include model comparisons, significance, rounding, invalid premises, subgroup and geographic support, event horizons, confounding and unavailable outcomes. Five additional mutations check reversed bounds, missing and duplicated entries, nonfinite coefficients and invalid p-values. The team revised routing in response to errors, especially ambiguous comparisons and unsupported filters. These are regression tests on a development set. They cannot measure out-of-sample language accuracy. A plausible but unexpected phrasing could select an unintended supported route. Read the source label before relying on a response.

Run `node scripts/ai-benchmark.mjs` and `node scripts/ai-scope.mjs` with Node 24 or later. The Python API tests and browser checks are separate. No live model request or provider cost was incurred. Live accuracy, latency and account permissions are untested.

## Optional local API

`python manage.py api` serves the built frontend and a loopback API. `GET /api/health` reports readiness. `POST /api/research` accepts a typed operation, for example `{"operation":"compare_states","state":"Illinois","other_state":"Texas","year":2019}`. The [allowlist](../src/assistant_tools.py) contains twelve operations. Unknown fields, mismatched filters, unavailable years and excluded states fail without substitution.

The optional [OpenAI SDK integration](../src/api.py) uses a fixed structured choice. It is off by default. A private build must explicitly enable `VITE_ENABLE_GUIDE=1` and a separate server process must have `POLICYLENS_ENABLE_OPENAI=1`, `OPENAI_MODEL` and a server-only `OPENAI_API_KEY`. Enabling live service could incur costs. Never pass a secret through the Vite build. The [official quickstart](https://developers.openai.com/api/docs/quickstart) describes credentials and SDK use.

Only a topic and two approved guidance identifiers reach the optional model. The server sets `store=False`, rejects a label outside the two choices and caches choices. No question text, person data or numerical evidence is transmitted. The browser inserts its own reviewed sentence and preserves the original numbers. A provider timeout, invalid choice or disabled service leaves the offline response available. Tests used mock clients and synthetic responses, including attempted numeric text injection. Keep the hosted demo entirely offline.
