# Scoring Rubric — Observability Interview

**Interviewer use only.** Score each dimension 1–4. Completion of all tasks is
*not* required for a strong score — reasoning quality dominates. Note how much
help was needed.

Scale: **1** Poor (couldn't progress without heavy help) · **2** Below bar
(completed mechanically, weak understanding) · **3** At bar (solid, independent,
sound reasoning) · **4** Above bar (fast, deep, anticipates real-world concerns).

---

## Dimensions

### 1. Metrics & instrumentation (Task 1)
- 1 — Couldn't expose a working metric; no grasp of counter vs. histogram.
- 2 — Got `/metrics` up by copy-paste; flat counters, no latency, or path-based
  labels with no awareness of cardinality.
- 3 — Counter + latency histogram, route-templated labels, verified target UP,
  can explain buckets and cardinality.
- 4 — Above plus thoughtful label design, discusses exemplars / metric naming
  conventions / what *not* to measure.

### 2. Tracing (Task 2)
- 1 — Conflates traces with logs; no traces produced.
- 2 — Auto-instrumentation works but can't explain spans/context.
- 3 — Traces in Jaeger, understands span/trace/context, adds or reasons about a
  manual span; knows batch vs. simple processor.
- 4 — Above plus discusses sampling strategy, context propagation across
  services, span attributes/semantic conventions.

### 3. Dashboards & visualization (Task 3)
- 1 — No useful dashboard; graphs raw counters.
- 2 — One or two panels, uses `rate()` but no error or latency view.
- 3 — RED signals present (rate, errors, p95), correct `histogram_quantile`,
  per-route breakdown, reads the graphs correctly.
- 4 — Above plus deliberate layout for on-call, distinguishes RED vs USE, ties
  panels to user impact.

### 4. Alerting judgment (Task 4)
- 1 — No alert, or alerts on a raw counter.
- 2 — An alert exists but threshold is arbitrary and there's no `for:` clause.
- 3 — Meaningful symptom-based alert with justified threshold and `for:`
  duration; explains when it fires.
- 4 — Above plus discusses alert fatigue, SLO/error-budget framing,
  symptom-vs-cause, runbooks.

### 5. Debugging & systems reasoning (Stretch / throughout)
- 1 — Can't use the tooling to reason about behavior.
- 2 — Notices `/recommendations` is slow but only by guessing.
- 3 — Uses traces to see the three serialized calls and proposes
  parallelize/batch.
- 4 — Above plus quantifies the win, considers caching/timeouts/failure modes of
  the downstream dependency.

### 6. Communication & collaboration (throughout)
- 1 — Silent or unclear; doesn't respond to prompts.
- 2 — Explains what but not why; defensive about feedback.
- 3 — Thinks out loud, justifies trade-offs, engages with questions.
- 4 — Teaches as they go; clear narrative connecting telemetry to user/business
  impact; pleasant to pair with.

---

## Scorecard

| Dimension                          | 1 | 2 | 3 | 4 | Notes |
| ---------------------------------- |:-:|:-:|:-:|:-:| ----- |
| 1. Metrics & instrumentation       |   |   |   |   |       |
| 2. Tracing                         |   |   |   |   |       |
| 3. Dashboards & visualization      |   |   |   |   |       |
| 4. Alerting judgment               |   |   |   |   |       |
| 5. Debugging & systems reasoning   |   |   |   |   |       |
| 6. Communication & collaboration   |   |   |   |   |       |

**Hints given (how much hand-holding?):**

**Overall recommendation:** ☐ Strong No ☐ No ☐ Lean Yes ☐ Yes ☐ Strong Yes

**Summary (2–3 sentences):**

---

### Calibration notes
- A senior/SRE hire should reach ~3 across the board and 4 on at least dimensions
  4–6. Finishing only Tasks 1–3 with excellent reasoning can still be a "Yes".
- A junior/mid hire clearing Tasks 1–2 with solid understanding and good
  communication may be at bar for the level — adjust expectations to the role.
- Weight reasoning over completion. Someone who finishes all four by rote but
  can't answer "why" is a weaker signal than someone who finishes two and
  reasons clearly about the rest.
