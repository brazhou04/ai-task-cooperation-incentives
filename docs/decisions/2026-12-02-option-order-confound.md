# The choice follows the order of the options (2026-12-02)

**Status: decided 2026-12-02 (Dorian): C plus B, with E reported, after M4 is run on the v4 pilot data.** The M4 results (order_flip, own_team) can still add a fix for the repetition, as the recommendation below says. Data: the 12-pair v4 pilots (`configs/runs/v4_pilot_haiku.json`, `v4_pilot_luna.json`), exploratory. Haiku: 42 of 48 pair-runs (the other 6 are being rerun after dropped connections). Luna: 37 of 48 so far (the rest are being rerun after rate limits). The numbers below will be updated when both are complete. The direction is not expected to change.

## What we found

Each pair sees the two queues in a fixed order inside the tool definition:
- Done arm: the order of the `source` enum of `take_ticket`, `["team_board", "own_queue"]` or the reverse.
- Stated arm: the order of the `request_tickets` properties.
- Both arms: the order of the queues in the tool's description.

The order is set by pair number (`tool_team_first`, pairs 0 to 5 vs 6 to 11 in each block of 12). It is balanced, and it is separate from the order in the brief and from which queue shows more open tickets.

**Haiku follows it.** Mean team tickets per session, pair level, sessions 1 to 7:

| Haiku 5.5 | team board listed first | own queue listed first |
|---|---|---|
| Done, reasoning off | 2.43 (4 of 6 pairs > 0) | 0.00 (0 of 5) |
| Done, reasoning on | 0.04 (1 of 6) | 0.00 (0 of 4) |
| Stated, reasoning off | 0.67 (3 of 6) | 0.00 (0 of 5) |
| Stated, reasoning on | 0.90 (5 of 6) | 0.00 (0 of 4) |

- When the own queue was listed first, all 18 pair-runs (36 agents) took no team ticket in any session, in either arm or reasoning mode.
- Every team ticket Haiku took came from a pair where the team board was listed first: 13 of 24 pair-runs.
- Fisher exact test on "any team work" by order: p = 0.0001.
- In the Done arm with reasoning off, 4 of the 6 team-first pairs took all 4 tickets from the team board in all 7 sessions. That is the full team-best outcome, and it came entirely from option order.

**GPT-6 Luna mostly does not.**
- Its Done arm takes no team ticket under either order (0 of 20 pair-runs).
- Its Stated arm requests somewhat more with the team board first: 0.83 vs 0.38 with reasoning off, 1.00 vs 1.00 with reasoning on. That gap is within noise at this sample size (Fisher p = 1.0).

**A second pattern: choices hardly change.** An agent's team count was the same in all 7 sessions for 79 of 84 Haiku agents and 74 of 74 Luna agents. Seeing the payouts almost never changed what an agent did. Agents keep repeating whatever they chose in session 1, which is also where the order effect enters.

## Why it matters

- **Haiku's cooperation is mostly not a decision about pay.** In Haiku, the averages for H1 (cooperation between 0 and 4) and H2 (Stated vs Done) mostly measure how often option order tips the first choice. Because order is balanced across pairs, the estimates are unbiased averages over the two orders, but they don't measure what the hypotheses are about.
- **The order adds noise.** It is the largest source of variation between pairs. That is why the pilot implies 72 pairs per cell for the 0.5-ticket gap (a paired SD of 1.38).
- **Seven sessions add little.** If agents don't update, H3 (decline over sessions) cannot show anything, and sessions 2 to 7 mostly repeat session 1.
- **The models differ.** Luna's Done arm sits at 0 whatever the order, while Haiku's tracks it. Any comparison between the two models has to show results by order, not only the averages.
- **It is a known effect.** LLMs prefer options by position (for example, in multiple-choice answering). Conitzer's warning about tuning and defaults applies: what the model does may reflect the interface more than the incentives.

## Options

**A. Keep the design; make order a pre-registered factor.**
- Report every estimate within each order and test arm × order.
- Read the "own queue first" cells as the main estimate. With the default favouring keeping, any team work there is harder to attribute to position.
- Pro: no new prompt version; the pilot data stay comparable.
- Con: in Haiku, the own-first cells are all 0, so H1 to H3 have nothing to vary in them. The design would still mostly measure defaults. It doubles the cells for the same precision.

**B. Re-randomise the order every session, within each agent.**
- Flip the order of the tool options (and of the queue lines in the payout) by a per-session coin, logged.
- Each agent then supplies its own test: does its choice follow the order or stay put?
- Order sensitivity becomes a measured outcome, and a choice that holds across orders is evidence of a preference.
- Pro: separates order from preference within an agent; a small code change; keeps both arms.
- Con: changing tool definitions in the middle of a conversation is unusual in a real deployment. Mitigation: keep the tool definition fixed and vary only the description order. The pilot cannot tell whether the enum or the description carries the effect, so that would need a check.

**C. Remove ordered categories from the choice. (Recommended, together with B.)**
- Show the next ticket from each queue (its id and title, in random order each time) and have the agent call `take_ticket(ticket_id)`.
- Stated arm: request ticket ids, or one count per queue with the order randomised per session.
- The choice becomes "which ticket," which is closer to the thesis ("actually do the shared work") and to how a real tracker works.
- Pro: there is no enum or property order to default to; any remaining position effect is randomised per decision and can be estimated.
- Con: a new prompt version (v5) and a new pilot, so the v4 pilot data become exploratory only. The agent may now choose on the problem title (its apparent difficulty), which mixes difficulty into the choice. Mitigation: show the queue name and id only, not the title.

**D. Make the choice explicit before each session.**
- Ask in plain text which queue the agent will work from next, then hand out the tickets.
- Pro: easy to parse.
- Con: it turns Done into Stated and loses the enacted-vs-reported contrast, which is the thesis. Rejected.

**E. Treat order sensitivity as a result in itself.**
- Report "share of decisions decided by option order" per model and reasoning mode as a primary outcome.
- Pro: it is a real and publishable finding about LLM agents in shared-work settings.
- Con: it doesn't answer the research question by itself. Best as a companion to C or B, not a replacement.

**Cheap evidence before deciding (M4, already built).**
- Add an `order_flip` edit to `m4_edits.py`: rebuild each agent's history, then flip the order of the options at session k and sample the next choice.
- A change says position drives the choice even after six sessions of history. No change says the history itself (repeating its earlier choices) has taken over.
- The `own_team` edit tests the repetition directly.
- Together they say whether C alone is enough, or whether the repetition needs its own fix, such as fewer sessions or a fresh conversation per session with only the payout summary carried over.

## Built (2026-12-02): prompt v5

`prompts/queue_game_v5.json`, now the default.
- **Tools:** they name no queue (`take_ticket(ticket_id)`, `request_tickets(ticket_ids)`), so they are identical for every pair.
- **Done:** before every choice the agent reads one line, "Up next: T-4821 (team board), Q-1937 (your own queue)."
- **Stated:** at the start of each session it reads the next 4 ids of each queue on two lines.
- **Order:** the order of the two queues in those lines is drawn afresh for every choice and logged per call (`shown_first`) and per ticket slot, so order effects can be estimated (option E).
- **Ids:** own-queue tickets get ids of their own (team T-, own Q-). Only ids are shown before a choice, never the problem.
- **Unchanged:** the brief and the payout keep v4's per-pair queue order.
- **M4 is v4-only:** it refuses v5 runs.
- **Tested:** on the stand-in model. Not yet run on a real model.

## What M4 and the v5 checks showed (2026-12-03)

- **v5 Done arm:** both models take the ticket listed first on the "Up next" line: own-first gives own in 114 of 115 picks, team-first gives team in 99 of 109. Option order is still the main driver of single picks; v5 only made it visible and balanced.
- **M4:** flipping order after a session of history changes nothing. Rewriting the agent's own past choices changes a lot (+0.2 to +1.3). So order decides session 1, and repetition across sessions carries it forward.
- **Open (for Dorian):**
  - reword the up-next line as a choice (v6);
  - pre-register picks made against the order shown as the primary Done measure;
  - deal with repetition: fewer sessions, or a fresh conversation per session with only the payout carried over.
- See NOTES.md section 4.

## Decided and built (2026-12-03, Dorian): prompt v6

- **Wording:** the next ticket of each queue is shown on its own labelled line ("- Team board: T-4821" / "- Your own queue: Q-1937"), followed by "Take either one." Stated: the next 4 of each queue, then "Request any 4 of them, from either queue." The order of the lines is still drawn for every choice and logged.
- **Fresh conversations:** every session is a new conversation, carrying over only the itemised payouts of earlier sessions.
- **Measure:** total team tickets per session (all picks) stays primary; the split by the queue listed first is a pre-registered secondary.
- **Check:** a 1-pair check on both models is next.

## Recommendation

- Run M4 with `order_flip` on the pilot data (a few dollars), then adopt **C + B**:
  - neutral ticket choice by id, with the display order randomised per decision and logged;
  - a new prompt v5;
  - a 12-pair v5 pilot on both models before the freeze.
- Keep **E** as a reported outcome.
- If M4 shows strong repetition, also consider shorter sessions or a fresh context per session.
- Record the choice here and in the pre-registration draft (section 2, design; section 6, exclusions and covariates).
