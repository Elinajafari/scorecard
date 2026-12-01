# Scorecard - a fee paid in proportion to how many of the funder's own criteria the published page meets

A GenLayer Intelligent Contract for paid work published on the web, with the fee
paid in before the work exists. A funder opens a card naming the worker, the
**criteria** the work has to meet (two to six, one per line, frozen at that
moment) and a deadline, and pays the fee in. The named worker submits the address
of the published page, once. In the same transaction the contract **fetches the
page itself** with `gl.nondet.web.render`, and the validators answer **one
question per criterion, on its own**: does this page meet THIS criterion, yes or
no. The contract then counts. The worker is paid the fee times the criteria met
over the criteria set, and the rest goes back to the funder, in the same
transaction. A page that meets two of three criteria earns two thirds. If the
worker never submits, the whole fee returns to the funder after the deadline.

- **Contract:** [`packages/contracts/scorecard.py`](packages/contracts/scorecard.py)
- **Tests:** `pnpm test` (or `python -m pytest packages/contracts/tests -q`): nothing to install but `pytest`
- **Mutation pass:** `python packages/contracts/scripts/mutate.py`
- **Deployed:** see [It is live](#it-is-live-and-every-path-is-on-chain) below, and [`packages/contracts/deployments/studionet.json`](packages/contracts/deployments/studionet.json)
- **Verify a deployment:** `pnpm verify:contract` - reads the source back off chain, diffs it with this file and lints those bytes
- **License:** MIT

---

## It is live, and every path is on chain

<!-- measured:deployment:start -->
Run `pnpm deploy:contract`, `pnpm demo:contract`, then `python packages/contracts/scripts/measure.py --write`.
<!-- measured:deployment:end -->

## The problem

A fee that is all or nothing makes every dispute a fight over one yes or no: a
page that meets nearly everything is refused outright, or a page that meets one
thing is paid in full. And a fee that a model sets ("rate this page out of ten")
is a number nobody can check.

Here the funder wrote the criteria before any work existed, each is judged
**alone**, the model only ever says yes or no to one sentence about a page the
contract fetched, and the amount is **the contract's own division**.

## How consensus is used

### Before any page is fetched, and before any model

The contract refuses for free what no answer could change: a submission from
anyone but the named worker, a submission after the deadline, and a second
submission on a card that was already scored.

### One question per criterion, in both orders

The block fetches the page, independently on the leader and on each validator,
then asks about **one criterion at a time**, each time picking one of two options
the contract wrote, labelled `[0]` `[1]` inside an `<options>` block: `yes` or
`no`. Each criterion is asked twice, in the order yes, no and then reversed and
renumbered, and each answer is read back through the order it was asked in. **The
same option both ways stands; anything else is `no`**: a criterion is met only if
the page clearly meets it both ways.

The model is never shown the fee, the funder, the worker, **how many criteria there
are, or any other criterion**.

### The validator, in two layers

1. **Structural, and free.** Exactly one `yes` or `no` per criterion.
2. **Exact agreement**, criterion by criterion, after the validator has fetched the page and asked both orders itself.

A page that cannot be fetched, or a model answer that is unusable, is raised as
`[FETCH_ERROR]` or `[LLM_ERROR]`, which no validator agrees with, so a broken
fetch or a broken model can never pay anyone and never uses up the worker's one
submission.

## What the contract decides, not the model

| | |
|---|---|
| met | the number of `yes` labels |
| worker | `fee * met // criteria`, rounded down |
| funder | the rest, so every wei is accounted for |
| never submitted | the whole fee back to the funder, after the deadline |

## The state machine and its clock

```
open --(the worker submits)--> scored   (worker and funder both paid in the same transaction)
open --(deadline passes, settle())--> refunded
```

## Who may write

| Method | Who | Why |
|---|---|---|
| `open(worker, title, criteria, window)` payable | anyone | the caller is the funder; the fee is theirs |
| `submit(id, url)` | only the named worker, once | the one who is paid |
| `settle(id)` | anyone | the refund goes to the recorded funder whoever asks, only after the deadline; it reads no page and no model |

## The API

```
open(worker: str, title: str, criteria: str, window: u256)   payable; criteria one per line
submit(card_id: u256, url: str)
settle(card_id: u256)

count() -> u256
held_total() -> u256
status(card_id) -> "open" | "scored" | "refunded"
card(card_id) -> {title, criteria[], funder, worker, fee, status, url, labels[], met, paid_worker, paid_funder, deadline, ...}
```

## Running the tests

```bash
pip install -r packages/contracts/requirements-dev.txt
python -m pytest packages/contracts/tests -q
python packages/contracts/scripts/mutate.py
```

<!-- measured:tests:start -->
Run `python packages/contracts/scripts/measure.py --write`.
<!-- measured:tests:end -->

### The tests have teeth

<!-- measured:mutations:start -->
Run `python packages/contracts/scripts/measure.py --write`.
<!-- measured:mutations:end -->

## Design rules applied

- **The coarsest answer that carries the judgment.** One yes or no per criterion; the reason sentence is display only.
- **Uncertainty goes in the value.** A disagreement between the orders is `no`, and `no` earns nothing.
- **Both presentation orders** for every criterion.
- **The contract counts and divides:** the model never sees an amount or a count.
- **Every write is bound to an address**, and a test fails when a write is added without being classified.
- **Untrusted text is fenced** at the prompt boundary, and a test fails when a prompt value is not.
- **The deployed bytes are the repository's bytes:** `pnpm verify:contract`.

## Known limits

- The model reads the first 6,000 characters of the page; a criterion that is only met further down reads as `no`.
- A card is judged once: a worker who submits a page that is later improved is scored on what was fetched.
- The demo's two pages are fixtures committed to this repository.