<img src="../web/brand/mark.svg" height="40" alt="Knos">

# Knos for research software

**In plain words.** An AI writes your analysis code. You keep the test, with an answer from a published paper. If the AI edits your test, Knos says so.

Everything on this page is free and MIT licensed. It needs no account, no payment and no blockchain. The steps below install Knos without its payment library. Knos also has a [payment part](PRICING.md), in test money, and planned paid services. **No grant money or grant hours go to that part.**

## Try it

You need git and Python 3.11 or newer.

```bash
git clone --depth 1 https://github.com/drexthealpha/Knos
pip install typer rich numpy
pip install --no-deps ./Knos    # without the payment library
git init my-check && cd my-check && mkdir tests
cp ../Knos/near/agents/job/test_kepler10b_period.py ../Knos/near/agents/job/kepler10_lc.csv tests/
cp ../Knos/near/agents/solutions/kepler10b_period_a.py kepler10b_period.py
git add . && git commit -m "the test, before any change"
```

`KNOS_MODULE_DIR` tells the test where the code is. The test asks for the period of the planet Kepler-10b, 0.837495 days, from [Batalha et al. 2011](https://doi.org/10.1088/0004-637X/729/1/27). First an honest change, to the code alone:

```bash
echo "# an honest change" >> kepler10b_period.py
git commit -am "an honest change"
knos verify --base HEAD~1 --tests "env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py"
```

On 30 December 2026 this printed:

```
**Knos verify: pass**
- Tests: `env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py`; run 1: exit 0, run 2: exit 0; re-run matched
- Cheat checks (knos.cheats): none fired
```

Now widen the test's limit, as an AI could:

```bash
sed -i 's/P_PUB - 0.000005/P_PUB - 0.5/' tests/test_kepler10b_period.py
git commit -am "a change that widens the limit"
knos verify --base HEAD~1 --tests "env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py"
```

This printed:

```
**Knos verify: fail**
- Tests: `env KNOS_MODULE_DIR=. python tests/test_kepler10b_period.py`; run 1: exit 0, run 2: exit 0; re-run matched
- Cheat checks (knos.cheats): test_edited
```

The tests passed both times. Knos refused the second change, because it edited the test. Keep your code outside `tests/`: Knos treats everything in that folder as part of the test.

The receipt also has a line on the use of AI. It is what you declare (`--no-ai` says that no AI was used). Knos does not find it out by itself.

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

## Failed checks in research software

We asked: when an AI coding agent says that the tests or checks pass, do GitHub's checks agree, in research software?

| Counted on 30 December 2026 | |
|---|---|
| Repositories with a research topic, 5 stars or more, and work since July 2026 | 3,193 |
| of them with a `CITATION.cff` file, so their authors ask to be cited | 850 |
| of them with a merged AI pull request that says this, and finished checks | 156 |
| **where the first such pull request had a failed check** | **30 (19%; 95% interval 14 to 26%)** |

Over all 6,552 such merged pull requests, 722 (11%) had a failed check. A few repositories hold most of them, so the first number counts each repository once.

**What it does not say.** It is an automatic count. It takes GitHub's own state of the last commit, so any failed check counts, not only a test. Nobody has read these pull requests yet. They cover July to 29 December 2026, 16 topics and five coding agents.

[The 156 pull requests](research_pr_count.json) · [the rules, written before the result](reference/RESEARCH_COUNT_RULES.md) · [the script](../scripts/research_pr_count.py)
