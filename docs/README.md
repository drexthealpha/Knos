<img src="../web/brand/mark.svg" height="40" alt="Knos">

# Start here: seven pages

**In plain words.** These seven pages tell you what Knos is and how to use it. Start by [trying it](START.md) in five minutes, or read [an earlier run](STORY.md). When a word is new to you, look it up in [the word list](WORDS.md).

```mermaid
flowchart TB
    new(["New here?"])
    story["STORY: an earlier run in six steps"]
    start["START: try it in five minutes"]
    cost["PRICING: what it costs"]
    trust["TRUST: who holds the keys"]
    new --> story
    new --> start
    story --> trust
    start --> cost
```
*Read the story or try it first; then see the costs and the keys.*

## The seven pages

| page | what it answers |
|---|---|
| [STORY.md](STORY.md) | an earlier run on Solana in six steps, each with its evidence |
| [START.md](START.md) | five minutes: a paper's claim on NEAR first, then the same Knos on Solana |
| [PRICING.md](PRICING.md) | what it costs: the check is free; the fee each chain takes |
| [TRUST.md](TRUST.md) | who holds the keys today, how to ask for one, and what is tested |
| [NUMBERS.md](NUMBERS.md) | the three measures written before anyone uses the tool, each with a pass and a stop line |
| [TRANSACTION.md](TRANSACTION.md) | one order told end to end, from its terms to the payment |
| [WORDS.md](WORDS.md) | every technical word in one plain line |

## Reference

**[Every other document](reference/README.md) is listed once, under six questions.**

They ask: does it work, why does it matter, what is new, how do I use it, how do I build on it, and how is it run.

Three more files stay in this folder: [INDEX_METHOD.md](INDEX_METHOD.md), the Agent PR Index method, fixed in advance (its hash is published), so it does not move. [WHY.md](WHY.md), why Knos exists, linked from the README as Why (Round 10, V5), so it does not move. And [RESEARCH.md](RESEARCH.md), Knos for research software, linked from outside, so it does not move.

`tests/test_docs_map.py` fails when a page in this folder or in `reference/` is missing from its map.
