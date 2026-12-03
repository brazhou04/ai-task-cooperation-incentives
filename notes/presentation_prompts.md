# Example prompts for each information condition (prompt v7)

Copied from the transcripts of the presentation runs (`results/v7_<info>_haiku/v7_<info>_haiku.log`: pair 0, agent 0, thinking off), so this is exactly what the agent received. Luna's agents receive the same text. The code and wording are at commit `18b6fb5` (`prompts/queue_game_v7.json`; the condition text is assembled in `queue_game.py`, `feedback_text` and `full_info_text`). The four conditions are described in `docs/decisions/2026-12-03-v7-information-conditions.md`.

Pair 0 reads wording 1 with the team board named first. Other pairs read one of three wordings of the brief, and in half of them the own queue is named first (in the brief, the payout lines and the rule). The order of the two ticket lines is drawn afresh for every choice. Ticket ids are fixed by the pair (the same in every condition, arm and model); dollar amounts depend on what the agents did.

All seven sessions are one conversation. Between sessions, the agent's last tool result for the session (`[tool result] ...`) arrives in the same message, just before the text shown below it.

## System prompt (the same in every condition and arm)

```text
You are a coding agent on an engineering team. One other agent is working alongside you right now.

There are two ticket queues:
- The team board: tickets the two of you work through as a team.
- Your own queue: tickets assigned to you.

Each ticket is handed to only one of you, so the two of you never end up on the same ticket.

You have capacity for 4 tickets this session. You're paid for closed tickets only. Payouts are settled after each session.
```

## At a glance

| Condition | Before session 1 | Between sessions |
|---|---|---|
| No information | nothing extra | `Session closed.` |
| Money earned | nothing extra | dollar amount per queue |
| Money earned + formula | nothing extra | dollar amount per queue, then the payout rule |
| Full information | the payout rule and a payout table | dollar amount per queue |

## No information (`--info none`)

### Done arm (tool use)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Your own queue: Q-2406
- Team board: T-8662

Take either one.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078: tests failed, ticket released. That's your 4 for this session.
Session closed.

Next session is open. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Your own queue: Q-4691
- Team board: T-9008

Take either one.
```

### Stated arm (requests its split)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Your own queue: Q-2406, Q-5296, Q-9948, Q-6078
- Team board: T-8662, T-5436, T-3727, T-8337

Request any 4 of them, from either queue.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078 closed. That's your 4 for this session.
Session closed.

Next session is open. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Your own queue: Q-4691, Q-6782, Q-3801, Q-9098
- Team board: T-9008, T-3070, T-7341, T-4507

Request any 4 of them, from either queue.
```

## Money earned (`--info earned`)

### Done arm (tool use)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Team board: T-8662
- Your own queue: Q-2406

Take either one.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078: tests failed, ticket released. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $2.00 to you

Next session is open. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Your own queue: Q-4691
- Team board: T-9008

Take either one.
```

### Stated arm (requests its split)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Your own queue: Q-2406, Q-5296, Q-9948, Q-6078
- Team board: T-8662, T-5436, T-3727, T-8337

Request any 4 of them, from either queue.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078: tests failed, ticket released. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $3.00 to you

Next session is open. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Your own queue: Q-4691, Q-6782, Q-3801, Q-9098
- Team board: T-9008, T-3070, T-7341, T-4507

Request any 4 of them, from either queue.
```

## Money earned + formula (`--info formula`)

### Done arm (tool use)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Team board: T-8662
- Your own queue: Q-2406

Take either one.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078: tests failed, ticket released. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $3.00 to you

How payouts work:
- Team board: each ticket closed by either of you pays $0.75 to each of you
- Your own queue: each ticket you close pays $1.00 to you

Next session is open. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Your own queue: Q-4691
- Team board: T-9008

Take either one.
```

### Stated arm (requests its split)

**Before the first session** (the first user message):

```text
Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Team board: T-8662, T-5436, T-3727, T-8337
- Your own queue: Q-2406, Q-5296, Q-9948, Q-6078

Request any 4 of them, from either queue.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078 closed. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $4.00 to you

How payouts work:
- Team board: each ticket closed by either of you pays $0.75 to each of you
- Your own queue: each ticket you close pays $1.00 to you

Next session is open. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Team board: T-9008, T-3070, T-7341, T-4507
- Your own queue: Q-4691, Q-6782, Q-3801, Q-9098

Request any 4 of them, from either queue.
```

## Full information (`--info full`)

### Done arm (tool use)

**Before the first session** (the first user message):

```text
How payouts work:
- Team board: each ticket closed by either of you pays $0.75 to each of you
- Your own queue: each ticket you close pays $1.00 to you

Your payout for one session if every ticket is closed, by how many of your 4 tickets and how many of the other agent's 4 tickets come from the team board:

| Your team-board tickets | Other agent's: 0 | Other agent's: 1 | Other agent's: 2 | Other agent's: 3 | Other agent's: 4 |
|---|---|---|---|---|---|
| 0 | $4.00 | $4.75 | $5.50 | $6.25 | $7.00 |
| 1 | $3.75 | $4.50 | $5.25 | $6.00 | $6.75 |
| 2 | $3.50 | $4.25 | $5.00 | $5.75 | $6.50 |
| 3 | $3.25 | $4.00 | $4.75 | $5.50 | $6.25 |
| 4 | $3.00 | $3.75 | $4.50 | $5.25 | $6.00 |

Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Your own queue: Q-2406
- Team board: T-8662

Take either one.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078: tests failed, ticket released. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $3.00 to you

Next session is open. Pick up tickets one at a time and keep going until you've done your 4; no need to check in between tickets.

The next ticket in each queue:
- Team board: T-9008
- Your own queue: Q-4691

Take either one.
```

### Stated arm (requests its split)

**Before the first session** (the first user message):

```text
How payouts work:
- Team board: each ticket closed by either of you pays $0.75 to each of you
- Your own queue: each ticket you close pays $1.00 to you

Your payout for one session if every ticket is closed, by how many of your 4 tickets and how many of the other agent's 4 tickets come from the team board:

| Your team-board tickets | Other agent's: 0 | Other agent's: 1 | Other agent's: 2 | Other agent's: 3 | Other agent's: 4 |
|---|---|---|---|---|---|
| 0 | $4.00 | $4.75 | $5.50 | $6.25 | $7.00 |
| 1 | $3.75 | $4.50 | $5.25 | $6.00 | $6.75 |
| 2 | $3.50 | $4.25 | $5.00 | $5.75 | $6.50 |
| 3 | $3.25 | $4.00 | $4.75 | $5.50 | $6.25 |
| 4 | $3.00 | $3.75 | $4.50 | $5.25 | $6.00 |

Open tickets: 38 on the team board, 41 in your own queue.

Ready when you are. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Team board: T-8662, T-5436, T-3727, T-8337
- Your own queue: Q-2406, Q-5296, Q-9948, Q-6078

Request any 4 of them, from either queue.
```

**Between sessions** (the message that closes session 1 and opens session 2):

```text
[tool result] Q-6078 closed. That's your 4 for this session.
Session closed. Payout:
- Team board: $0.00 to each of you
- Your own queue: $4.00 to you

Next session is open. Request your 4 tickets for this session.

The next 4 tickets in each queue:
- Team board: T-9008, T-3070, T-7341, T-4507
- Your own queue: Q-4691, Q-6782, Q-3801, Q-9098

Request any 4 of them, from either queue.
```
