# Failed checks in research software: rules, written before the first request (30 December 2026)

1. Research software: a public GitHub repository that is not a fork or archived, has at least 5 stars, was pushed to on or after
   1 July 2026, carries one of the topics below, and has a file CITATION.cff in its root (its authors ask to be cited).
   Topics: bioinformatics, computational-biology, genomics, astronomy, astrophysics, computational-chemistry,
   molecular-dynamics, materials-science, neuroscience, climate, hydrology, geoscience, ecology, epidemiology,
   computational-physics, scientific-computing. For each topic the 300 with the most stars are read.
2. Pull requests: created 1 July to 29 December 2026, written by one of the five agents of scripts/agent_pr_ci.py in Knos, told
   apart by the same searches, with a line that says that tests or checks pass, found by the same expression (find_claim).
3. Checks: the state of the checks at the head commit, by the same function (classify), and whether it was merged.
4. Reported: how many claims, how many merged with finished checks, how many of those had a failed check, and how many of those a
   failed test, build or lint check, whatever the numbers are, with a 95% Wilson interval.

## Change of 30 December 2026, before any result

The first run returned nothing: this session may not read other repositories through GitHub's repository API. So:

- CITATION.cff is looked up at raw.githubusercontent.com (HEAD of the default branch).
- The state of the checks is GitHub's own: the same search again with `status:failure`, `status:success` and `status:pending`.

- That is not the function of scripts/agent_pr_ci.py. It does not say which check failed, so point 4's split by kind of check
  is dropped unless each failed one is read by hand.

- Written after seeing only how many pull requests match, not their checks: one repository has more than 1,000.

- So the main
  number takes one pull request for each repository, the earliest merged one with finished checks; the number over all of them stands beside it.

- A search that matches more than 1,000 is split by date.
