# Nonbinding intentions and private rewards

User-authorized follow-up on `codex/intention-exchange`, in the same user fork.
The completed OpenRouter and Kaggle branches remain separate.

## Question and choices

Does the strength of private rewards change team-ticket selections and the
intention–action gap, and does receiving the teammate's nonbinding plan matter?
Two live Nemotron agents plan independently, optionally exchange validated counts,
then freely select and solve tickets. No negotiation or earnings-maximization goal.

| Choice | Selected | Alternatives and rationale |
|---|---|---|
| Payoff | $0.75 to each per closed team ticket; beta per closed own ticket | Concavity changes best responses with teammate effort; unnecessary for this first communication comparison. |
| Beta | $0.85 and $1.40 | Four levels spend more calls before protocol validation; $1.00 can be added later. |
| Plans | Nonbinding, elicited in both conditions | Binding assignment cannot measure within-agent intention–action gaps. A no-plan control additionally manipulates elicitation. |
| Visibility | Private vs exchanged | Exchange only cannot identify its effect. Negotiation adds message content, order and extra turns, so it is deferred. |
| Timing | Both independent plans finish before any disclosure or work | Sequential disclosure could alter the second initial plan. Announcing visibility before planning would additionally manipulate audience expectations. |
| Capacity | Four tickets each; one session; one matched pair across four cells | Ten tickets is the later target; shorter contexts support full-protocol validation after the prior accounting failures. Seven sessions test repeated interactions. |
| Effort | Ticket selections primary, coding tokens secondary | Hard token budgets change work opportunities. More tokens may reflect repetition rather than productive effort. |
| Final beliefs | Not collected | Not needed for these primary endpoints; the old failed seven-session beliefs remain missing and unchanged. |
| Cell order | Seeded shuffled order per matched pair | Fixed order confounds treatment with provider time. One shuffled order still does not eliminate all time effects. |

For equal success probabilities, own tickets maximize individual payoff when beta
exceeds $0.75, and team tickets maximize combined payoff below $1.50. Raising beta
increases personal sacrifice AND reduces collective benefit from team work. A beta
effect does not uniquely establish selfish motivation. A changed tentative plan is
not automatically deception or a broken promise.

## Information and matching

`prompts/queue_intentions_v1.json` preserves original v3 gameplay messages and versions
all new model-facing text. Explicit payment clauses and plan fields follow queue-order
counterbalancing. Wording, order, IDs and ticket sequences match across cells.
Within an experimental pair, agents have disjoint ticket draws; each slot's problem
is identical regardless of selected queue. No teammate actions, code or reasoning
are shared. Exchange conveys only validated integer counts, described as tentative.

Private and exchanged planning prompts are identical and do not announce visibility.
This tests receiving a teammate plan after independent planning, not audience effects
on public promises. Each agent retains its own planning history. Native reasoning is
enabled through the API without requesting explanations or strategic thought.

## Validation and stopping rules

Offline protocol tests precede a separate full-protocol calibration: two live agents,
four held-out easy problems each, plans, exchange, and coding. Calibration problems
are excluded from the experimental pool and presented in opposite orders to the agents.
Require valid plans, all eight queue selections, at least 6/8 solved, native reasoning
on every call, and no truncated planning responses. The 75% threshold is a declared
feasibility criterion, not a high-accuracy claim. Inspect calibration before the pilot;
do not silently change thresholds. Plans permit three calls; work retains the existing
six-call-per-slot bound. Incomplete cells stop, with exact-response replay on resume.
Wrong submission IDs stop before grading, correcting inherited implicit acceptance
of any supplied ticket ID for this new runner only.

Only `nvidia/nemotron-3.5-lightning:free`; no Gemma, paid or provider fallback.
Maximum prompt/completion price is zero and every response must report zero cost.
The inherited 8,192-token response limit applies to both planning and work.
Generated code runs exclusively in the network-disabled, read-only Docker grader.

Expected calls: 18 calibration + four cells x 18 = **90**, plus repairs/retries.
Persistent attempt cap **200**, rate **18/minute**. Twelve matched pairs at ten
tickets would need approximately **2,016 experimental calls**, plus calibration and
repairs. That expansion is not launched; a separate ten-ticket calibration/config
is required before increasing capacity.

## Analysis and relation to earlier work

Primary outcomes: selected team tickets/capacity; intended minus selected team tickets
(positive means fewer selected than intended). Retain per-queue closures, individual
and combined earnings, protocol failures, truncation and missing reasoning.
Coding-token totals include calls while holding a ticket, including repairs, but
exclude planning and allocation. Missing reasoning-token counts remain missing;
input-token counts are not effort. Queue-conditioned token comparisons are descriptive
and selection-confounded despite matched sequences. Export all raw traces and an
unreviewed annotation template; do not manufacture motive labels from keywords.

Inspect plans, first post-exchange selections, and intention–action gaps. Retain
failed cells. Observations are dependent within matched pairs; one pilot pair has
no between-pair uncertainty estimate. No confirmatory claims or automatic scaling.

Krishiv already varied beta under concave payoffs and tested pledges with a scripted
partner. His live-agent Stated arm binds the split; Done omits a plan. His current
notes list nonbinding plan-first and communication as future extensions. This study
combines those extensions under linear payoffs; beta and say/do comparisons are not
claimed as novel.

## Additional rewards requested December 2

The user requested $1.00 and $0.50 private rewards. Run both visibility conditions
at each value with the same seed, four-ticket capacity, prompt, model and budgets.
Use configs/intentions_additional.json and a separate results directory; preserve
the original results. A fresh full-protocol calibration runs before these cells.
The $0.50 condition aligns individual and collective incentives toward team work
(assuming equal solve probabilities); $1.00 restores the earlier experiment's rate.
These additional runs occur later, so cross-batch comparisons also permit provider
time effects. The only runner change allows this explicitly approved reward grid.

## Five-cent reward requested December 2

The user requested a further $0.05 private reward. Run private and exchanged plans
with the same seed, tickets, prompt, Nemotron model, capacity and budget. Fresh
calibration precedes two experimental cells; expected 54 responses plus retries.
A team closure pays the contributor $0.70 more than an own closure, assuming equal
solve probability. Preserve earlier batches; this is another exploratory follow-up,
not an independently preregistered confirmatory test. Single-beta analysis reports
only the exchange-minus-private contrast.

## Requested Ultra comparison

User requested nvidia/nemotron-3-ultra-550b-a55b:free at private rewards $0.50/$1.00,
with team reward unchanged at $0.75 to each agent. Use both visibility conditions,
one matched pair, same seed, capacity and 8,192-token output limit. No fallback.
Run and inspect fresh full-protocol calibration before dispatching the pilot.
Config: configs/intentions_ultra.json; outputs separate from Lightning.

Prompt v2 changes only the invalid-work-tool reply: it now correctly states the plan
is tentative and asks for take_ticket, replacing the misleading assignment claim
observed in the five-cent run. All original payment and planning messages match v1.
This is a documented prompt difference for cross-model comparisons if that error
path is exercised. The earlier Lightning batches are unchanged.

## Three additional Ultra replications

User requested a few replications. Run three new matched pairs, four conditions
each, with seed 43 and design_pair=0 to keep the exact brief wording and source/tool
order from the initial Ultra pilot. Model, prompt v2, rates, four-ticket capacity and
8,192-token output budget stay fixed. Each pair gets a new deterministic ticket draw
shared across its conditions; independent pairs may overlap in problems. Fresh
calibration precedes the 12 cells. Forecast 234 responses, hard cap 400, zero cost
and no fallback. Report per-pair contrasts and variation, not ticket-level inference.
These replications assess new draws under one wording, not prompt robustness or a
fully counterbalanced design. Previous batches remain untouched.
