# Options: what is still open in gated auto-actions (issue #5)

Written 2026-12-10 during an unattended run. No code changes. The calibration gate itself is settled and covered in
[gated-auto-actions.md](gated-auto-actions.md): the held-out per-action gate and the pooled gate are both required
(ruling on #29, implemented in #43), and #44 added owner-label vetoes, history health checks and exact
proposal-file validation. This doc covers the four items that file leaves open.

## Where things stand

`tidy act --execute --gate-unsubscribe` can run today only if both calibration gates open, or with `--override-gate`.
With the labels on hand, no gate opens, so automatic unsubscribe and subscribe have never run without the override.
Nothing below changes that. Each item is independent; any of them can wait.

| Item | State in code | Cost of waiting |
|---|---|---|
| 1. Ended trials are never shown | `mutate.trials_due` exists; no command or page calls it | none until an automatic subscribe runs |
| 2. SUBSCRIBE has no labels | candidates can be labeled, but none are, so `gate[SUBSCRIBE]` cannot open | automatic subscribe stays off, which is the safe default |
| 3. Consent per action | open policy question in `docs/research/youtube-api-policy.md` (question 8) | none while the gate is closed |
| 4. Prospective calibration | Design C in the earlier doc; not built | gate evidence stays partly in-sample |

## 1. Show ended trials

A subscribe made by `act` starts a 30-day trial (`trials` table). When a trial ends, nothing tells the owner, so a
channel stays subscribed by default. ADR 0005 says new subscriptions are a trial, which implies a review at the end.

- **1A. Add a section to the `propose --html` review page** (recommended). List trials whose end date has passed,
  with the same `tidy label CHANNEL keep|drop` commands the page already prints for each channel. Cost: one query
  and one template block. Gain: the owner sees trials where they already review proposals, and a label given there
  also feeds item 2.
- **1B. A `tidy trials` command that prints JSON.** Cost: about 15 lines in `cli.py` and `__main__.py`. Gain: fits
  the agent-first CLI. Risk: a command nobody runs; the owner reviews in the HTML page, not in JSON.
- **1C. Add `trials_due` to the `act` summary.** Cost: one line. Risk: shows only when `act` runs, and `act`
  runs only after a gate opens.

1A and 1B are not exclusive. 1C alone is not enough.

## 2. A label source for SUBSCRIBE

`review.action_gates` measures SUBSCRIBE precision as "of the SUBSCRIBE proposals the owner labeled, how many got
`keep`". The owner has labeled channels on the subscription list. SUBSCRIBE proposals are for channels the owner
does not subscribe to, so in practice they carry no label, and the gate cannot reach its 30-label minimum.

- **2A. Leave automatic subscribe off; subscribe only by hand** (recommended for now). Cost: none. Tidy has no
  manual subscribe command (`approve` covers unsubscribes only), so the owner subscribes in YouTube itself from the
  SUBSCRIBE proposals on the review page. Discovery quality has not been measured, so there is no evidence the gate
  would open even with labels.
- **2B. Label candidates from the review page.** This already works: the page prints `tidy label CHANNEL keep|drop`
  for every row, SUBSCRIBE rows included, and `action_gates` counts those labels. Cost: no code, only owner time
  (about 90 labeled candidates, because only the held-out third counts). Risk: the owner labels a channel from a title and a few uploads, without watching it,
  so a `keep` label means "looks good", not "I watch it". That is weaker evidence than a label on a subscription.
- **2C. Count trial outcomes as labels.** A trial the owner keeps past its end is `keep`; one they unsubscribe is
  `drop`. Cost: small once 1A exists. Gain: the label reflects real use. Risk: only automatic subscribes create
  trials, so this needs the gate open first, or a few manual "trial" subscribes. It is also slow: 30 labels at
  3 subscribes per run is at least 10 runs.

2B then 2C is the path if automatic subscribe becomes a goal again. Until then, 2A. The decision is whether a
label given from a title and a few uploads is good enough evidence to unlock automatic subscribe.

## 3. Consent per action

The YouTube Developer Policies require "the user's prior specific and express consent" for automated actions, and
require that the user consents to each insert or delete "prior to their actual execution". The open question is
whether one owner-started run counts as specific consent for each channel in it.

What Tidy does today: `tidy propose --json` writes the exact list; `act` without `--execute` shows which channels it
would change; `act --execute` refuses a proposals file that differs from the current derivation; caps limit the run
to 5 unsubscribes and 3 subscribes; every action is logged and unsubscribes can be undone with `resubscribe`.

- **3A. Treat the dry run plus `--execute` on the same file as consent** (recommended for the owner's own account).
  The owner sees every channel before execution, and execution cannot add channels. Cost: a sentence in ADR 0005.
- **3B. Require a typed confirmation per run.** `act --execute` prints the channel list and waits for the owner to
  type the count. Cost: small. Gain: clearer evidence of consent at execution time. Risk: breaks non-interactive use,
  which ADR 0005 does not allow anyway (owner-started runs only).
- **3C. Per-channel yes/no at execution.** Strongest consent. Risk: it is the manual `approve` flow again, which
  the owner replaced with gated autonomy on 2026-09-19.

This is a reading of policy, not a code question. If other people run Tidy with their own credentials (a later goal
in AGENTS.md), 3B becomes more important, because they may not read the dry run.

## 4. Prospective calibration

The earlier doc's Design C: log every proposal with a policy version, and count only labels given after the proposal
was logged. It is the only design where every gate label is truly held out. Cost: a table, a migration and a labeling
flow. Recommendation unchanged: do not build it until Tidy runs on YouTube regularly again. The held-out third in
`review.held_out` is the interim answer, with the in-sample limit the earlier doc describes.

## Recommendation

1A (trials on the review page), 2A (no automatic subscribe for now), 3A (record the consent reading in ADR 0005),
and defer 4. Only 1A is code, and it is small. 3A and the choice between 2A and 2B are the owner's decisions.
