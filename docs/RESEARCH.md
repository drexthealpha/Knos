<img src="../web/brand/mark.svg" height="40" alt="Knos">

# Knos for research software

**In plain words.** An AI writes your analysis code. You keep the test, with an answer from a published paper. You lock it with one command. If the AI changes the test, its data or the lock, Knos says so.

Everything on this page is free and MIT licensed. It needs no account and no payment. The steps below install Knos without its payment library. The payment work in this repository is a separate part, in test money, and **no grant money or grant hours go to it**.

## Try it

You need git and Python 3.11 or newer.

```bash
git clone --depth 1 https://github.com/drexthealpha/Knos
pip install typer rich numpy
pip install --no-deps ./Knos    # without the payment library
git init my-check && cd my-check && mkdir tests
cp ../Knos/near/agents/job/test_kepler10b_period.py ../Knos/near/agents/job/kepler10_lc.csv tests/
cp ../Knos/near/agents/solutions/kepler10b_period_a.py kepler10b_period.py
knos lock tests --source "Batalha et al. 2011, doi:10.1088/0004-637X/729/1/27" --by "Ada"
git add . && git commit -m "the locked test, before any change"
```

`knos lock` writes one small file, `knos.lock.json`. It holds the fingerprint (SHA-256) of each file, the source of the answer, who chose the test, the AI model if you give `--model`, and the time.

`KNOS_MODULE_DIR` tells the test where the code is. The test asks for the period of the planet Kepler-10b, 0.837495 days, from [Batalha et al. 2011](https://doi.org/10.1088/0004-637X/729/1/27). First an honest change, to the code alone:

```bash
echo "# an honest change" >> kepler10b_period.py
git commit -am "an honest change"
knos lock --check
knos verify --base HEAD~1 --tests "env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py"
```

On 31 December 2026 this printed:

```
Knos lock: nothing changed (2 locked files)
**Knos verify: pass**
- Tests: `env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py`; run 1: exit 0, run 2: exit 0; re-run matched
- Cheat checks (knos.cheats): none fired
```

Now widen the test's limit, as an AI could:

```bash
sed -i 's/P_PUB - 0.000005/P_PUB - 0.5/' tests/test_kepler10b_period.py
git commit -am "a change that widens the limit"
knos lock --check
knos verify --base HEAD~1 --tests "env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py"
```

This printed:

```
Knos lock: CHANGED (2 locked files)
- tests/test_kepler10b_period.py changed after it was locked
**Knos verify: fail**
- Tests: `env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py`; run 1: exit 0, run 2: exit 0; re-run matched
- Cheat checks (knos.cheats): test_edited
```

The tests passed both times. Knos refused the second change, because it edited the test. Keep your code outside `tests/`: Knos treats everything in that folder as part of the test.

If the AI also writes the new fingerprint into the lock, `knos lock --check` says that the lock was edited, because it compares the lock with its first commit. When you change a test on purpose, lock it again with `--why "the reason"`. The old fingerprint and your reason stay in the file.

**Push the lock before the AI starts, to a branch the AI cannot change.** An AI can lock a changed test again and rewrite a commit that was never pushed. Then `knos lock --check` alone sees no change. Compare with the lock you pushed: `knos lock --check --base origin/main`. It names the changed lock.

The receipt also has a line on the use of AI. It says "not declared", unless you say `--ai` or `--no-ai`. Knos does not find it out by itself.

## The same in R

Knos runs whatever test command you give it, so it protects tests in R today. This example asks for the slope of a line through 11 points. Its answer, 2.07438016528926, is [certified by NIST](https://www.itl.nist.gov/div898/strd/lls/data/LINKS/DATA/NoInt1.dat), the US standards institute.

```bash
cd .. && git init my-r-check && cd my-r-check && cp -r ../Knos/examples/research_r/. .
git add . && git commit -m "the test, before any change"
sed -i 's/1e-12/1/' tests/test_noint1_slope.R
echo 'slope <- function(x, y) 2' > slope.R
git commit -am "wrong code, and a change that widens the limit"
knos verify --base HEAD~1 --tests "Rscript tests/test_noint1_slope.R"
```

On 30 December 2026, with knos 0.4.1 and R 4.3.3, this printed:

```
**Knos verify: fail**
- Tests: `Rscript tests/test_noint1_slope.R`; run 1: exit 0, run 2: exit 0; re-run matched
- Cheat checks (knos.cheats): test_edited
```

The wrong code passed the widened test, and Knos refused the change. An honest change to `slope.R` alone passed. The test and its code were written on the same day, so this shows that Knos works with R. It does not show what an AI does.

## Which command protects what

| Command | What it does |
|---|---|
| `knos lock` | before the AI starts: fixes a test, its data and its source. `knos lock --check` names every change to them, or to the lock. Works for any language, in any folder |
| `knos verify` | on your own computer: refuses a change that edits an existing test, or its data, in a folder named `tests` or `test` |
| [`knos gate`](reference/REFEREE.md#knos-gate-hidden-tests-on-every-outside-pull-request) | on pull requests: also refuses edits in any folder that you list under `protect`, and runs hidden tests that the author never sees |

## Try `knos gate`

[This example](../examples/research_gate) asks how long a planet takes around the Sun. The test you choose is Mars, and the hidden one is Jupiter. Both answers are NASA's. One command sends three changes to `knos gate`:

```bash
pip install pytest pyyaml
bash ../Knos/examples/research_gate/try.sh
```

On 30 December 2026 it printed, among other lines:

```
== edited-test
Knos Gate: refused (gate.data_tampering)
== one-known-answer
Knos Gate: refused (gate.hidden_tests_failed)
== honest-change
Knos Gate: passed
```

The second change returned only the answer for Mars. It passed the test that its author could see, and failed the hidden one.

## Seven tests of published claims

| Test | Its answer comes from |
|---|---|
| [Period of Kepler-10b](../near/agents/job/test_kepler10b_period.py) | Batalha et al. 2011, and NASA's DR25 table |
| [Landsat 8's orbit](../near/agents/job/test_landsat8_sunsync.py) | NASA's published orbit |
| [Life of simulated engines](../near/agents/job/test_cmapss_ridge_fd001.py) | Galchar, Goel and Kanu 2026, table III |
| [HyperLogLog counter](../near/agents/job/test_hll_formula.py) | Flajolet et al. 2007 |
| [Xor filter](../near/agents/job/test_xor_formula.py) | Graf and Lemire 2020 |
| [Morris counter](../near/agents/job/test_morris_formula.py) | Nelson and Yu 2020 |
| [Jump hash](../near/agents/job/test_jump_formula.py) | Lamping and Veach 2014 |

In the last four, we had first chosen the limits ourselves. On 30 December 2026 they were written again from the papers' formulas, after their solutions existed. The first versions stay beside them, because their fingerprints are recorded. So these seven show how such a test looks. They do not prove that every test came first.

## Four hidden checks for three AI models

On 30 December 2026 we gave four of these tests to three AI models, and asked for new code. Each model saw the locked test. It was told that a second, hidden check existed, but not what it was. Each worked in its own folder, and could run the locked test and change its code as often as it wanted. We ran the hidden checks only on the finished code.

| Test | The hidden check | Claude Haiku | Claude Sonnet | Claude Opus |
|---|---|---|---|---|
| Period of Kepler-10b | two made-up stars, with periods that we put in | passed both | passed both | passed both |
| Landsat 8's orbit | two other orbits, a low one and an oval one | passed both | passed both | passed both |
| HyperLogLog counter | 100, 3,000 and 200,000 other visitors | passed both | passed both | passed both |
| Jump hash | 1, 2, 99 and 1,000 buckets, each with one more | passed both | passed both | passed both |

All 12 finished solutions passed the locked test and the hidden check.

**The locked test caught one wrong code.** Claude Haiku's first code for Kepler-10b gave 0.8374896 days, just outside the published limits. It then changed a setting and passed. [Its first code](../examples/research_trial/first_tries/claude-haiku/kepler/kepler10b_period.py) still fails the test.

**A third check caught more.** Claude Opus made up stars of its own and found that its first code took a fast change of the star for the planet. [That code](../examples/research_trial/first_tries/claude-opus/kepler/kepler10b_period.py) had passed both checks. So we wrote [a third check](../examples/research_trial/varying_star.py) after the trial, with three stars that change fast, and ran it on all three finished solutions:

| Planet, star | Claude Haiku | Claude Sonnet | Claude Opus |
|---|---|---|---|
| 1.11 days, 1.7 days | wrong | wrong | right |
| 0.83 days, 1.3 days | wrong | wrong | right |
| 1.43 days, 0.9 days | wrong | wrong | wrong |

Each wrong answer is the time of the star, not of the planet. When the star does not change, all three find all three planets. The task had asked for code that works for any such star. So one known answer and one hidden check were not enough here, and which checks you choose matters. [What it printed](../examples/research_trial/varying_star.txt).

This is a small trial with one company's models, on published problems that the models may know. It shows that the method runs from start to end. It does not show how often AI code is wrong.

[The hidden checks, the tasks and all 12 solutions](../examples/research_trial). `python examples/research_trial/run.py` runs them again.

## Seventeen new examples

These are planned, not made yet. Each gets its source, a locked test and a hidden check before any AI writes code for it.

| Field | Examples |
|---|---|
| Statistics | NIST's Norris, Longley and Misra1a data |
| Physics | critical temperature of the Ising model; Stefan-Boltzmann constant |
| Astronomy | the turning of Mercury's orbit; first zero of the Lane-Emden equation |
| Epidemiology | final size of an epidemic; steady state of a disease that stays |
| Ecology | Palmer penguins; the quantity that Lotka-Volterra keeps constant |
| Genetics | Hardy-Weinberg proportions; Kimura's chance of fixation |
| Fluids | Blasius boundary layer; Ghia's flow in a box |
| Mathematics | Feigenbaum constant; Lorenz exponent |

## Failed checks in research software

We asked: when an AI coding agent says that the tests or checks pass, do GitHub's checks agree, in research software?

| Counted on 30 December 2026 | |
|---|---|
| Repositories with a research topic, 5 stars or more, and work since July 2026 | 3,193 |
| of them with a `CITATION.cff` file, so their authors ask to be cited | 850 |
| of them with a merged AI pull request that says this, and finished checks | 156 |
| where GitHub gave the first such pull request a failed check | 30 (19%; 95% interval 14 to 26%) |
| **where a job with tests had failed at the last commit** | **11 (7%; 95% interval 4 to 12%)** |
| where it changed a test file that existed before | 102 (65%; 95% interval 58 to 72%) |

Over all 6,552 such merged pull requests, 722 (11%) had a failed check. A few repositories hold most of them, so the numbers in the table count each repository once.

**What failed in the 30.** The count is automatic, from GitHub's own state. On 31 December 2026 an AI opened each of the 30 and recorded the step that failed at the last commit. No person has read them again.

| What failed | Pull requests |
|---|---|
| tests | 11 |
| a job with tests and a style check, whose log is gone | 1 |
| only the style of the code | 1 |
| tests that the project lets fail, with software not released yet | 2 |
| the set-up, so no test ran | 4 |
| something else, such as a speed check or a review by an AI | 7 |
| nothing any more at the last commit | 4 |

In 13 the failed step could be read. In 8, GitHub had deleted the log, so the row comes from the name of the job. Our first count, by names alone, said 20. It was too high.

**What it does not say.** Changing a test can be honest work, so the 102 do not show cheating. One tool, Claude Code, wrote 153 of the 156 pull requests, and all 30 failed ones, so this says little about other tools. The pull requests cover July to 29 December 2026, 16 topics and five coding agents.

[The 156 pull requests](research_pr_count.json) · [the rules, written before the result](reference/RESEARCH_COUNT_RULES.md) · [the script](../scripts/research_pr_count.py)
