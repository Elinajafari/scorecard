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
Deployed on studionet at [`0x369FeA946A627b226A95C3e71Ec445a6A0FDEFc7`](https://explorer-studio.genlayer.com/address/0x369FeA946A627b226A95C3e71Ec445a6A0FDEFc7) (deploy [`0x520f6858...`](https://explorer-studio.genlayer.com/tx/0x520f68585cebb2cf062353c61f4f68ffc55cc049cbf9628e367fa171b8967e9f)). Every value below was read back from the chain by `pnpm demo:contract` and written to [`deployments/studionet.json`](packages/contracts/deployments/studionet.json); none of it is typed by hand. The two pages the contract fetched are real, public files in this repository: [`good_guide`](https://raw.githubusercontent.com/Elinajafari/scorecard/main/demo/good_guide.md), [`partial_guide`](https://raw.githubusercontent.com/Elinajafari/scorecard/main/demo/partial_guide.md).

The criteria, frozen at open: *The page explains how to install the tool in at least two steps.* / *The page gives the command that starts the local server.* / *The page says what to do when something goes wrong.*

| Card | Page submitted | Criteria met | Labels | Fee | Paid to the worker | Returned to the funder | Status |
|---|---|---|---|---|---|---|---|
| 0: Quickstart guide | [`demo/good_guide.md`](https://raw.githubusercontent.com/Elinajafari/scorecard/main/demo/good_guide.md) | 3 of 3 | **yes** / **yes** / **yes** | 0.03 GEN | 0.03 GEN | 0 GEN | scored |
| 1: Quickstart guide, shorter | [`demo/partial_guide.md`](https://raw.githubusercontent.com/Elinajafari/scorecard/main/demo/partial_guide.md) | 2 of 3 | **yes** / **yes** / **no** | 0.03 GEN | 0.02 GEN | 0.01 GEN | scored |
| 2: Quickstart guide, never written | - | 0 of 3 | - | 0.03 GEN | 0 GEN | 0.03 GEN | refunded |

What the leader's model said about the page (not consensus):

| Card | Reason the leader gave |
|---|---|
| 0 | The Installing section lists two numbered steps: pip install lumen-cli, then lumen init to download model files. |
| 1 | The page explicitly provides a two-step installation process under the Installing section. |

StudioNet charges a fee on every write, so a wallet's balance alone cannot show what it was paid. What each wallet received is read from the chain's own index: the transfers the contract sent it, against what the contract says it sent:

| Wallet | Received from the contract | The contract sent | Transfer |
|---|---|---|---|
| funder | 0.04 GEN | 0.04 GEN | [`0x74bb9457...`](https://explorer-studio.genlayer.com/tx/0x74bb9457e8d6b9b70181d2099ea167db0d9cb23ee96ee11bfb088a45938f1478), [`0xcda2a779...`](https://explorer-studio.genlayer.com/tx/0xcda2a779b69eeb44d9af023db5678475bf63cb46f4b6a5e3bc4047ca6ca25e46) |
| worker | 0.05 GEN | 0.05 GEN | [`0xde5f2b89...`](https://explorer-studio.genlayer.com/tx/0xde5f2b891f09a1127b59a6f8bdee30f622d86977ee0dca1d750613420a250daa), [`0xd147a6ae...`](https://explorer-studio.genlayer.com/tx/0xd147a6ae69ce5599794b8634aafde3ba5070025e80cb55fb4bd6213755c30696) |

Held by the contract afterwards: 0 wei.

Every transaction, in order, refusals included, with the wallet that sent it:

| Step | From | Outcome | Transaction |
|---|---|---|---|
| card 0 opened: three criteria, 0.03 GEN | funder | ok | [`0x8242aa3d...`](https://explorer-studio.genlayer.com/tx/0x8242aa3dccfb87dcc8dc2aeee680142b4f93226870405594a4a5e5371cf9bd6c) |
| someone other than the worker submits: refused | stranger | refused: only the named worker may submit | [`0x3d8d2b7d...`](https://explorer-studio.genlayer.com/tx/0x3d8d2b7dd4bc3f4ba5150bbb20fc4141f5b2e167161067cf0e4f6598228f894c) |
| card 0: the page is fetched and every criterion judged alone: all met, paid in full | worker | ok | [`0xb68f59bd...`](https://explorer-studio.genlayer.com/tx/0xb68f59bd03d79cf20eb6e801dbeee8377adc19250457d7cba1fd1b83117b758d) |
| a second submission on a scored card: refused | worker | refused: this card is scored; only an open one takes a submission | [`0x04a54654...`](https://explorer-studio.genlayer.com/tx/0x04a54654f2528204e1b1f8ab752c885640a8ea5f0b4be3c3b352aa6e47e409f3) |
| card 1 opened: the same three criteria | funder | ok | [`0x666146d2...`](https://explorer-studio.genlayer.com/tx/0x666146d2e06ebedfe6eefe56b055be1b21bea74f1afb299abfb29bae910d79dc) |
| card 1: a page that meets two of the three: paid two thirds, one third back | worker | ok | [`0xb4465b08...`](https://explorer-studio.genlayer.com/tx/0xb4465b08cb867840bfeb47faefb96b28f514ae00cec696ab908c075dd792da6e) |
| card 2 opened: nobody will submit | funder | ok | [`0xb552f1aa...`](https://explorer-studio.genlayer.com/tx/0xb552f1aa53205a38b63fe5ebce7fe5b75c4b7a364fc737448e05775b86db3f5d) |
| a settlement while card 2 is still open: refused | stranger | refused: the card is open until 2026-12-01T11:53:53Z | [`0x44a74716...`](https://explorer-studio.genlayer.com/tx/0x44a7471603be4d473443c63cb6094938dc5363c627377005cc05a66d39024505) |
| a submission after card 2's deadline: refused | worker | refused: the deadline passed at 2026-12-01T11:53:53Z; a late submission is never read | [`0xdb6d6f7c...`](https://explorer-studio.genlayer.com/tx/0xdb6d6f7c5f422efc28ebc3008e8e92baddaee5154067ba147a7b74ec0102dc6b) |
| card 2 settled: nothing was submitted, the whole fee returns to the funder | stranger | ok | [`0xdbf00da7...`](https://explorer-studio.genlayer.com/tx/0xdbf00da7d9b0766597fa6b98c02d3286b09e291cd2faaf8b623a3d845f4fb681) |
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
Measured: **98 passed**.
<!-- measured:tests:end -->

### The tests have teeth

<!-- measured:mutations:start -->
Measured: **75 mutations, 75 caught, 0 escaped.**

| Mutation | Caught by |
|---|---|
| a card may have any number of criteria | `test_a_list_of_criteria_is_checked_as_a_whole` |
| a criterion may be any length | `test_a_list_of_criteria_is_checked_as_a_whole` |
| a criterion may be written twice | `test_a_list_of_criteria_is_checked_as_a_whole` |
| two criteria that differ only in case are different | `test_a_list_of_criteria_is_checked_as_a_whole` |
| the criteria are not checked | `test_the_criteria_are_checked` |
| the criteria are stored in another order | `test_the_criteria_are_stored_in_the_order_the_funder_wrote_them` |
| an option past the list is accepted | `test_an_answer_is_an_option_number_and_nothing_else` |
| an answer in words is read as a number | `test_an_answer_is_an_option_number_and_nothing_else` |
| the second pass is asked in the forward order | `test_every_criterion_is_judged_alone_in_both_orders` |
| the reversed order is not reversed | `test_an_option_is_read_back_through_its_order` |
| a disagreement between the orders meets the criterion | `test_a_criterion_is_met_only_if_it_is_met_both_ways` |
| a disagreement between the orders keeps the forward label | `test_a_criterion_is_met_only_if_it_is_met_both_ways` |
| an answer is not read back through its order | `test_an_option_is_read_back_through_its_order` |
| the criteria are read in another order than written | `test_the_labels_are_in_the_order_the_funder_wrote_the_criteria` |
| an unusable answer is not retried | `test_an_unusable_answer_is_an_error_and_never_a_label` |
| an unusable answer is read as meeting the criterion | `test_an_unusable_answer_is_an_error_and_never_a_label` |
| an answer that is not an object crashes the block | `test_an_unusable_answer_is_an_error_and_never_a_label` |
| a fetch error is swallowed and read as an empty page | `test_fetch_wraps_a_non_user_error_as_fetch_error` |
| a short or empty page is still judged | `test_fetch_refuses_a_page_shorter_than_min_page` |
| the page is never actually fetched | `test_the_page_is_fetched_once_per_node` |
| the page is fetched once for each criterion | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the validator agrees with an error | `test_an_unusable_answer_is_an_error_and_never_a_label` |
| the validator skips the structural check | `test_a_leader_that_sends_unsound_labels_is_refused_before_any_prompt` |
| the validator agrees with anything sound | `test_nodes_that_read_one_criterion_differently_do_not_agree` |
| the validator agrees when its own fetch or model fails | `test_a_validator_whose_own_fetch_fails_does_not_agree` |
| agreement ignores soundness | `test_agreement_is_exact_symmetric_and_criterion_by_criterion` |
| a label string of the wrong length is sound | `test_the_structural_check` |
| a label the contract does not know is sound | `test_the_structural_check` |
| the agreed labels are not checked again | `test_the_contract_does_not_trust_a_consensus_value_it_cannot_read` |
| a criterion that is not met is counted | `test_the_count_is_the_contract_s_own` |
| a criterion that is met is not counted | `test_the_count_is_the_contract_s_own` |
| the worker gets the share rounded up | `test_the_worker_gets_the_share_met_rounded_down_and_the_funder_the_rest` |
| the worker gets everything | `test_the_worker_gets_the_share_met_rounded_down_and_the_funder_the_rest` |
| the funder keeps more than the rest | `test_the_worker_gets_the_share_met_rounded_down_and_the_funder_the_rest` |
| the division uses the wrong total | `test_the_worker_gets_the_share_met_rounded_down_and_the_funder_the_rest` |
| the worker is not paid | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the funder is not paid the rest | `test_a_page_that_meets_some_pays_in_proportion_and_the_rest_goes_back` |
| the worker is paid to the funder | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the card is not marked scored | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the labels are not recorded | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the count met is not recorded | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the address is not recorded | `test_the_labels_are_in_the_order_the_funder_wrote_the_criteria` |
| what the worker was paid is not recorded | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| what the funder was paid is not recorded | `test_a_page_that_meets_some_pays_in_proportion_and_the_rest_goes_back` |
| the scoring time is not recorded | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| a leader's reason is stored as sent | `test_a_leader_s_reason_is_stored_clean_and_capped_even_if_the_validator_never_saw_it` |
| a leader's reason is stored uncapped | `test_the_reason_is_sanitised_and_capped` |
| anyone may submit | `test_only_the_worker_may_submit` |
| a submission is taken on a card that is not open | `test_a_scored_card_takes_no_more_submissions` |
| submissions never close | `test_nothing_is_taken_after_the_deadline_and_the_last_moment_is_open` |
| the work's address is not checked | `test_the_address_must_be_a_plain_address` |
| a card settles while it can still be submitted to | `test_nothing_settles_while_the_card_can_still_be_submitted_to` |
| a scored or refunded card settles again | `test_a_scored_card_does_not_settle` |
| settle returns less than the fee | `test_after_the_deadline_anyone_returns_the_whole_fee_to_the_funder` |
| settle pays the worker | `test_after_the_deadline_anyone_returns_the_whole_fee_to_the_funder` |
| settle is not recorded | `test_a_refunded_card_takes_no_more_submissions` |
| a fee below one wei a criterion is accepted | `test_everything_else_is_bounded` |
| the held counter is not raised | `test_a_card_opens_with_its_criteria_frozen_and_the_fee_paid_in` |
| a payout beyond what is held is sent | `test_a_payout_beyond_what_is_held_is_refused` |
| the held counter is not lowered | `test_a_page_that_meets_every_criterion_pays_the_worker_everything` |
| the worker need not look like an address | `test_the_worker_must_be_an_address_and_not_the_funder` |
| the funder may name itself as the worker | `test_the_worker_must_be_an_address_and_not_the_funder` |
| the window is unbounded | `test_everything_else_is_bounded` |
| the window does not set the clock | `test_a_card_opens_with_its_criteria_frozen_and_the_fee_paid_in` |
| the title is unbounded | `test_everything_else_is_bounded` |
| an address with angle brackets is accepted | `test_a_fetchable_address` |
| a host without a dot is accepted | `test_a_fetchable_address` |
| the fence is removed | `test_the_fence_replaces_and_preserves_length` |
| the fence leaves square brackets | `test_the_fence_replaces_and_preserves_length` |
| the page reaches the prompt unfenced | `test_hostile_content_cannot_close_a_block_or_forge_an_option` |
| the criterion reaches the prompt unfenced | `test_hostile_content_cannot_close_a_block_or_forge_an_option` |
| the title reaches the prompt unfenced | `test_hostile_content_cannot_close_a_block_or_forge_an_option` |
| a whole page, however long, reaches the prompt | `test_only_the_first_part_of_a_long_page_is_shown` |
| the prompt gives credit for what a page might have said | `test_the_prompt_judges_one_requirement_by_what_the_page_says` |
| control characters are stored | `test_clean_text_collapses_whitespace_and_control_characters` |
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