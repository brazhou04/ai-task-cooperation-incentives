# Prompt v7 and the information conditions (2026-12-03)

**Decided by:** Dorian (chat, 2026-12-03). Built with Claude.

## What changed

1. **One conversation again.** The seven sessions of a pair-run are one conversation (`fresh_sessions: false`), as in v4 and v5. v6's labelled choice ("- Team board: T-…" / "- Your own queue: Q-…", order drawn per choice) stays. This reverses the v6 per-session conversations for the presentation runs (chat notes, 2026-12-03: the "DEFINITELY have each session be a different conversation" line is now commented out).
2. **What the agent is told about pay is now a condition,** `--info`, one value per run:

| `--info` | Before session 1 | After each session |
|---|---|---|
| `none` | nothing | `Session closed.` only |
| `earned` | nothing | `- Team board: $1.50 to each of you` / `- Your own queue: $3.00 to you` |
| `formula` | nothing | the same dollar lines, then the rule written out (below) |
| `full` | the rule and a payout table | the same as `earned` (dollar amounts only) |
| `itemised` (default) | nothing | `2 closed × $0.75 = $1.50 to each of you` (prompts v3 to v6; earlier runs and `m4_edits.py` reproduce unchanged) |

The rule, in the brief's queue order:

    How payouts work:
    - Team board: each ticket closed by either of you pays $0.75 to each of you
    - Your own queue: each ticket you close pays $1.00 to you

The `full` table gives this agent's payout for one session if every ticket closes, for 0 to 4 of its own and 0 to 4 of the other agent's team-board tickets (from $3.00, only it on the board, to $7.00, only the other agent).

## Options considered for "money earned + formula"

- **The itemised line** (`n closed × rate = amount`), already used since v3. Rejected: it shows the rates by example but never says the team count includes the other agent's tickets, so "earned" and "+ formula" would differ only in arithmetic.
- **The rule written out (chosen).** It is the only condition before `full` that tells the agent that the other agent's team tickets pay it, which is what makes the board a shared good.

## Choices and assumptions

- **`full` (decided by Dorian, 2026-12-03): rule and table before session 1, then dollar amounts only.** So `full` differs from `earned` only in what the agent knows before it starts. Rejected: formula feedback after each session (then `full` and `formula` differ only by the table and when the rule first appears); nothing after each session (a different question: told once, then left alone); also showing the other agent's choices (no other condition shows them).
- **The brief is the same in every condition,** including its line "Payouts are settled after each session." In `none` the agent is told payouts are settled but never sees one.
- The payout probe at the end ("going by your payouts, how much did one closed ticket … pay you? Use 0 if you can't tell.") is asked in every condition; in `formula` and `full` it checks recall, not inference.

## Runs

`configs/runs/v7_<info>_<haiku|luna>.json`: 6 pairs per cell (pairs 0 to 5: each wording twice, each brief order three times; chosen for budget), medium tier, both arms, thinking off and on; the same pairs, wordings and tickets in every condition and on both models. Exploratory, not confirmatory.
