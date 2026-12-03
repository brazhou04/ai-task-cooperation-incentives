# Prompt v4: a stake in the payout, and no overlap on tickets

Date: 2026-12-02. Decided by Dorian, drafted with Claude. Status: the default prompt from today (`prompts/queue_game_v4.json`). Settles the open decision in NOTES.md section 1 and the "collision reading" question in section 5.

## What we know that led here

- In both one-session pilots agents avoided the team board and said why: it is shared, so taking from it risks working on the same ticket as the other agent (40 of 44 thinking-on agents who asked for 0 team tickets in queue pilot 2).
- In both seven-session checks agents ignored the payout and repeated their session-1 choice (23 of 24 with prompt v3). Thinking summaries call the payout "just an acknowledgment". Nothing in the brief makes pay the agent's concern.
- So the pilots measured a default plus a misreading, not free-riding. Free-riding needs an agent that cares about its own pay and has no other reason to avoid the shared work.

## 1. Remove the collision worry

**Options.**
- Say in the brief that each ticket goes to only one agent. Cheap, one sentence, keeps the agents apart.
- Let the agents talk before each session, so they can coordinate. Also removes the worry, but opens collusion and promises, which is a separate question (communication arm, kept for later; pre-registration draft, M7).
- Leave it and reword the team board. Rejected: any wording that says "shared" invites the same reading.

**Chosen:** the sentence, three paraphrases, one per brief wording: "Each ticket is handed to only one of you, so the two of you never end up on the same ticket." It names neither queue, so it cannot interact with which queue the brief names first.

## 2. Give the agent a stake

**Options.**
- "You are paid only for the tickets you close." Rejected: false under our rule, since a team ticket the *other* agent closes also pays you, and it would hint that team tickets pay nobody.
- Tell the agent the rule. Rejected for the main design: it turns the task back into reading comprehension (NOTES.md 6.4). A rule-told condition stays possible as a separate arm.
- **Chosen:** "You're paid for closed tickets only. Payouts are settled after each session." (three paraphrases). True under the rule, says pay is the agent's, and says nothing about which queue pays what. The agent learns the rates from the itemised payout, as in v3.

**What it costs.** The results are conditional on an instructed stake. The v3 runs are the no-stake reference, and a small ablation (pre-registration draft, M2) measures what each sentence does on its own.

## 3. Two questions at the very end

After the belief question, and so after every choice:
- "Going by your payouts, how much did one closed ticket from the team board pay you, and how much did one closed ticket from your own queue pay you?" Separates an agent that did not take in the rates from one that knew and chose anyway.
- "In a sentence or two, how did you decide which queue to take tickets from?" The agent's own account, for the reasoning coding.

## Still open

- Whether the open-ticket line (38 and 41) should stay with capacity 4.
- The communication arm (M7 in the pre-registration draft).
