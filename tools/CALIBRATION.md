# Calibration — how the bands were set, and what's still wrong with them

Spec `v0.9.0`. Run `python3 tools/calibrate.py --clone` to reproduce everything here.

## Why the first attempt was thrown away

The obvious method is: score a corpus, set band boundaries at percentiles, done. **That
method is wrong here, and running it is what proved it.**

The corpus is 36 well-known public Python libraries. Their median score is **78**. A sample
of nine real solo/private repositories has a median of **26**. Those are two different
populations with almost no overlap, and percentile-fitting to the first one would put
essentially every genuine user of this tool in the bottom band — which is useless as
feedback and wrong as a description.

So the bands are **anchored on meaning** and then **validated against both populations**.
`tools/calibrate.py` no longer fits; it checks.

## Three bugs the first run exposed

Calibration earned its keep before it produced a single band.

| Bug | Symptom | Cause |
|---|---|---|
| `.github` excluded from the walk | `has_ci` false for **all 36** repos, Flask included | the skip rule was `d.startswith(".git")`, which also matches `.github` |
| `rigour` degenerate | p25 = median = p75 = **6.5**, an identical score for half the corpus | every component saturated: tests, CI, tenure all maxed, IaC and migrations absent for libraries |
| `transmission` degenerate | 10.0 for 34 of 36 repos | three boolean-ish inputs that all mature OSS passes |

A fourth was fixed pre-emptively during the run: a repo with no Python was having its
Architecture score computed from *default* AST values rather than being marked unmeasured.
Missing measurements are now dropped and the remaining weights renormalised.

## What changed in the model

- **Graded signals replaced boolean gates.** `doc_ratio` and `docstring_coverage` instead of
  `has_docs`; release-tag count instead of nothing; contributor band widened 1→25.
- **Ranges widened to the observed distribution.** `test_ratio` was banded 0→0.5 when the
  corpus median is 0.88 and the max is 4.95. Nearly everything saturated.
- **Project shape is respected.** A library with no Terraform is not deficient, it is a
  library. Service-shaped (IaC, migrations) and library-shaped (packaged and published)
  repos each get a route to full marks instead of being scored against the other's checklist.

Result: `transmission` went from a flat 10.0 to a real 2.9–9.4 spread, and separation between
flagship and small projects widened from 7.5 points to 12.

## The bands

| Band | Range | Means |
|---|---|---|
| Dormant | 0–14 | little engineering signal yet — a scratch or scratch-shaped repo |
| Kindled | 15–29 | working code, shipped, but no test or CI discipline behind it |
| Drawn | 30–44 | discipline appearing — some tests, some structure |
| Formed | 45–59 | real practice: tested, documented, maintained over time |
| Marked | 60–72 | professional open-source standard — others could rely on this |
| Sealed | 73–81 | a strong, well-maintained library others do rely on |
| Sovereign | 82–88 | flagship quality — among the best-run projects in its language |
| Apex | 89–100 | best-in-class. Reference-grade engineering |

### Validation

Corpus occupancy (n=36 elite public libraries):

```
  Kindled     15-29   #                          n=1
  Marked      60-72   #######                    n=7
  Sealed      73-81   #############              n=13
  Sovereign   82-88   ##############             n=14
  Apex        89-100  #                          n=1
```

35 of 36 land in Marked→Apex, which is the correct answer for that population — if elite
libraries *didn't* sit high the bands would be broken, and that is what makes this a check
rather than a tautology. The single Kindled outlier is `chrisdonahue/wavegan`, an abandoned
research repo: no tests, no CI, no maintenance since publication. Correctly placed.

Named anchors: `pallets/flask` **90** (Apex) · `simonw/datasette` **83** · `psf/requests`
**79** · `scrapy/scrapy` **74** · `simonw/shot-scraper` **71**.

## Known bias — read this before trusting a number

1. **The corpus is elite and small.** 36 repos, all published, maintained, Python-majority
   open source. That is a tiny and unrepresentative slice of software. It anchors the *top*
   of the scale credibly and says nothing reliable about the middle.
2. **The low anchor is worse.** Nine private repositories from a single developer. It is
   directionally right and statistically nothing.
3. **Three languages, and JS/TS is heuristic.** Python uses a real AST. JavaScript and
   TypeScript use a hand-written lexical scanner, because a real parser would mean a
   dependency and the zero-dependency property is what makes the tool auditable. Its
   limits ship in the payload as `js_scanner_limits`. Every other language has
   Architecture marked unmeasured.
4. **`has_ci` is 97% true in the corpus.** It no longer discriminates *within* open source.
   It is kept because it discriminates sharply against typical private work, which is the
   population that will actually run this.
5. **Repos are not developers.** A single score describes one repository; use
   `aura portfolio` for a person. Since v0.7.0 agent-authored commits count as the
   directing human's work, so AI-assisted development is no longer diluted.
6. **`hash()` was unstable until v0.6.0.** Identifier hashes in payloads from earlier
   versions changed on every run and cannot be compared. Fixed with blake2s.

## Round two — adding JavaScript/TypeScript (v0.4.0 → v0.5.0)

Extending the corpus to 54 repos exposed three more faults, two of them worse than
anything in round one.

| Bug | Symptom | Cause |
|---|---|---|
| **A git timeout was scored as a result** | `date-fns` reported `revisit_ratio` **0.0** across 3,124 commits — an actively maintained library reading as abandoned | `_git()` swallowed `TimeoutExpired` and returned `""`, which callers read as "no history". Its score was **56**; it is really **65** |
| Catastrophic regex backtracking | some files took minutes | the method pattern used `(?:public\|private\|…\|\s)*`, whose `\s` branch could match newlines |
| Quadratic brace matching | scan time scaled with the square of file size | `_match_brace` rescanned to end-of-file once per function |

The first is the serious one, and it is the **third instance of the same class** this
project has produced: *a failure silently substituted with a plausible-looking value.*
Architecture defaulting from absent AST data, plain `.js` scored as 0% typed, and now a
timeout scored as zero maintenance. `_git()` returns `None` on failure now, and every
consumer drops the signal rather than zeroing it.

### Performance

A full scan of `prettier/prettier` went **>300s → 1.6s**, and five large repos
**80.1s → 3.2s**. The fixes: one regex pass instead of a per-character state machine,
a single O(n) brace scan replacing per-function rescans, token-driven iteration, and a
bounded `--since=3.years` window on the revisit walk.

That last one is not only a speed fix. Over fifteen years of history nearly every
surviving file gets touched in more than one month, so the unbounded ratio drifts toward
1.0 and stops discriminating. **The recent window is both faster and a sharper signal.**

### Does the JS analyzer agree with the Python one?

The question that decides whether cross-language scores are comparable at all:

| Language mix | n | median |
|---|---|---|
| python | 29 | 78.0 |
| javascript + typescript | 14 | 74.0 |
| javascript + python | 7 | 82.0 |
| javascript | 2 | 73.5 |

**Within four points.** A hand-written lexical scanner landing that close to a real AST
is the result that had to hold — if JS repos had come in twenty points low, the analyzer
would be measuring the parser rather than the code.

Occupancy over 52 scored repos (2 skipped as too small to say anything about):

```
  Kindled    15-29   #                          n=1
  Formed     45-59   #####                      n=5
  Marked     60-72   ###########                n=11
  Sealed     73-81   ######################     n=22
  Sovereign  82-88   #############              n=13
  Apex       89-100                             n=0
```

Anchors: `scrapy` **88** · `flask` **87** · `fastapi` **86** · `requests` **84** ·
`express` **78** · `axios` **76** · `zod` **72** · `react-window` **55**.

**Apex is empty**, which is the one band this corpus cannot validate. Either it is
correctly reserved for something rarer than n=52 can sample, or its floor is too high.
Unresolved, and stated rather than hidden.

## What would make this real

- A representative sample — a few thousand repos across the popularity distribution,
  including abandoned, small and application-shaped ones, not just libraries.
- Go and Rust analyzers, and a resolution for the empty Apex band.
- Multi-repo aggregation, so the unit of measurement is a person rather than a directory.

Until then: **the per-dimension breakdown is the useful output, and the single number is
provisional.** Said here rather than discovered by a user.

## Round three — fitting the middle to a real population (v0.9.0)

The bands were previously anchored on meaning and validated against 52 hand-picked
libraries. That could only ever anchor the ceiling; the middle of the scale was
reasoned, not fitted, because flagship open source is not what most software is.

`tools/discover.py` samples public repositories at random across the whole
popularity range, scores them and stores no identity. That gave the project its
first thing resembling a population, and `tools/recalibrate.py` fits the middle
to it while the elite corpus continues to anchor the top.

### The sampler was biased, and the first refit was wrong

The first pass queried `pushed:>2024-01-01`, which silently excluded every
abandoned repository. The "ordinary" population it measured was really *ordinary
and still maintained*, median **55**. Bands fitted to that were too harsh — wrong
in the same direction as the elite corpus, just less visibly.

Sampling the abandoned tail (`pushed:<2021-01-01`) returned scores of 18, 24, 27,
30, 32, 36, 37, 38, 38, 39, 43, 49, 50 and 60 — a median near **37**. Adding them
moved the population median from 55 to **48**, and the bands with it.

That is the sixth instance in this project of a filter or fallback quietly
changing what a measurement means. The others: a git timeout scored as zero
maintenance, absent AST data defaulting Architecture, plain `.js` scored 0% typed,
`.github` excluded from the walk, and a `head -1` pipeline killing a script
mid-run.

### Bands as of v0.9.0

| Band | Range | Anonymous % | Elite % |
|---|---|---:|---:|
| Dormant | 0–26 | 6% | 2% |
| Kindled | 27–36 | 17% | 0% |
| Drawn | 37–43 | 22% | 0% |
| Formed | 44–54 | 19% | 2% |
| Marked | 55–63 | 24% | 10% |
| Sealed | 64–77 | 11% | 35% |
| Sovereign | 78–84 | 2% | 42% |
| Apex | 85–100 | 0% | 10% |

### Deepened to n=82 — and the bands held

Doubling the sample (54 -> 82) moved the population median only 48 -> 49, and a
score of 39 stayed in the same band through the refit. **That stability is the
first evidence the scale is converging** rather than tracking whatever happened to
be sampled last. The bands shifted by 1-3 points at the edges and not at all in
their meaning.

| Band | Range | Anonymous % |
|---|---|---:|
| Dormant | 0–23 | 6% |
| Kindled | 24–33 | 16% |
| Drawn | 34–42 | 22% |
| Formed | 43–53 | 20% |
| Marked | 54–61 | 15% |
| Sealed | 62–77 | 18% |
| Sovereign | 78–84 | 2% |
| Apex | 85–100 | 0% |

**Still provisional, on two counts.** Apex remains occupied by nobody in either
corpus — either its floor is too high or it is correctly rarer than 134 repos can
sample. And the anonymous corpus is public code only; private and client work,
which is most software, is invisible to any sampler by construction.

One operational note: GitHub search allows roughly 30 queries a minute. The
sampler slept 1 second between them and got rate-limited; it now sleeps 2.5.


## Re-measure, 2026-12-18 (spec 0.8.0 -> 0.10.0, code fetched to current)

The reference set had been measured once, at spec 0.8.0 on 2026-08-29, while users were
scored at 0.10.0 -- a position computed across two rubrics. Every repository was fetched
to its current default branch and scored twice, so each move splits into its two causes.

| Person | Aug (0.8.0) | Dec code, 0.8.0 | Dec code, 0.10.0 | from code | from spec |
|---|---|---|---|---|---|
| Will McGugan | 82 | 83 | 84 | +1 | +1 |
| Hynek Schlawack | 86 | 86 | 83 | +0 | -3 |
| David Lord | 85 | 85 | 82 | +0 | -3 |
| Matteo Collina | 83 | 83 | 82 | +0 | -1 |
| Sebastian Ramirez | 82 | 82 | 81 | +0 | -1 |
| Tom Christie | 80 | 80 | 80 | +0 | +0 |
| TJ Holowaychuk | 78 | 79 | 79 | +1 | +0 |
| Sindre Sorhus | 80 | 80 | 78 | +0 | -2 |
| Rich Harris | 78 | 81 | 77 | +3 | -4 |
| Armin Ronacher | 74 | 76 | 77 | +2 | +1 |
| Simon Willison | 79 | 78 | 76 | -1 | -2 |
| Kent C. Dodds | 73 | 73 | 74 | +0 | +1 |
| Colin McDonnell | 72 | 72 | 73 | +0 | +1 |
| Guillermo Rauch | 75 | 76 | 73 | +1 | -3 |
| Feross Aboukhadijeh | 83 | 74 | 72 | -9 | -2 |
| Ned Batchelder | 79 | 75 | 71 | -4 | -4 |
| Luke Edwards | 70 | 70 | 71 | +0 | +1 |
| Mitchell Hashimoto | 68 | 68 | 70 | +0 | +2 |
| Anthony Sottile | 67 | 67 | 66 | +0 | -1 |
| Matt Pocock | 68 | 68 | 64 | +0 | -4 |
| Fabrice Bellard | 59 | 54 | 50 | -5 | -4 |
| Andrej Karpathy | 44 | 44 | 46 | +0 | +2 |

Matt Pocock was first measured today, so his August column is his 0.8.0 score on today's code.
Largest code-driven moves: Feross Aboukhadijeh -9, Fabrice Bellard -5, Ned Batchelder -4,
Rich Harris +3. Largest spec-driven: Bellard, Ned Batchelder, Rich Harris and Matt Pocock -4.


## Spec 0.10.1, 2026-12-18: the JS/TS test analyzer could not see node:test

`assert.equal(...)`-style assertions were not counted (only `assert(`/`expect(`), and
module reach read empty for every relative import. Fleet effect: test depth on Node-style
suites rose sharply, e.g. morrell-crm 0.35 -> 0.86, ballast-payments 0.35 -> 1.0.
Reference set re-measured on the same corpus the same day; movers:

| Person | 0.10.0 | 0.10.1 |
|---|---|---|
| Matteo Collina | 82 | 83 |
| Sindre Sorhus | 78 | 79 |
| Rich Harris | 77 | 76 |
| Guillermo Rauch | 73 | 74 |
| Feross Aboukhadijeh | 72 | 73 |
| Luke Edwards | 71 | 72 |
| Matt Pocock | 64 | 65 |

Two judgment moves (Rich Harris 7.3 -> 7.0, Ned Batchelder 7.1 -> 7.0) are NOT this fix:
`revisit_ratio` reads a git window counted back from now, so a re-run hours later shifts it.
Known, unfixed limitation: a suite built on a home-made `check(name, cond)` helper (verdikt)
has no test functions or assert calls to see, and reads as near-zero depth.


## Spec 0.10.2, 2026-12-18: .mjs/.cjs were invisible; route names counted as tests

Reported by the new-build session. `SOURCE_EXT` had no `.mjs`/`.cjs`, so node:test suites
written as tests/*.mjs were never seen (haslett-website: 1 test file counted, 22 real).
And `TEST_HINT` matched `test` anywhere in a path, so `blower-door-test/page.tsx` was a
test and `scripts/run-tests.sh` a test file. A test is now a file in a test directory, or
one whose own name carries the marker; shell is never a test. Reference set re-measured;
movers:

| Person | 0.10.1 | 0.10.2 |
|---|---|---|
| Guillermo Rauch | 74 | 73 |
| Luke Edwards | 72 | 71 |
| Matt Pocock | 65 | 64 |


## Spec 0.10.3, 2026-12-18: RegExp `.test(` counted as test declarations

Reported by the verdikt session. `\b(?:it|test)\s*\(` matched after a dot, so
`/re/.test(x)` counted as a test: verdikt's 160 "test functions" were all RegExp calls, and
`s.expect.filter(` (a field) counted as an assertion. Depth got a number (0.391) computed
from noise instead of None. Both patterns now refuse a preceding `.`; node:test subtests
`t.test(` still count. verdikt: depth 0.391 -> None, rigour 4.9 -> 5.0.

Known limitation, not fixed: the scanner cannot tell which test files a run executes, so a
file only reachable by an opt-in script (verdikt's auth.live.test.mts) counts toward breadth.

Reference movers:

| Person | 0.10.2 | 0.10.3 |
|---|---|---|
(none)


## Spec 0.10.4, 2026-12-18: App Router entry files left the reach denominator

Reported by the morrell session. Module reach divided by ALL source files, including Next.js
`app/**/page|layout|loading|error|not-found|...` files that the framework loads by name and
nothing imports. morrell-ministries-website's tests import all six src/lib modules and read
0.113 (23 of 53 files were page/layout; haslett-website 82 of 143). They are now excluded from
the reach denominator only; breadth still counts them; route.ts stays. morrell reach
0.113 -> 0.2.

OPEN, not changed: assertions-per-test (weight 0.45) rewards fewer, fatter tests. morrell
added 18 focused tests and quality fell 0.684 -> 0.674. A rubric question, not a bug.

Reference movers:

| Person | 0.10.3 | 0.10.4 |
|---|---|---|
(none)


## 2026-12-18: six people added to the reference set (spec 0.10.4)

Jason Miller re-done over his larger repos (mitt alone is one source file), and five
added: George Wang, and four solo product builders (Peteris Caune / healthchecks, Mike
Cao / umami, Elie Steinbock / inbox-zero, Louis Lam / uptime-kuma). People may now
carry several hand-verified addresses, because a single email split their history.

| Person | before | now |
|---|---|---|
| Louis Lam | new | 77 |
| Peteris Caune | new | 76 |
| Mike Cao | new | 74 |
| Elie Steinbock | new | 72 |
| Jason Miller | new | 64 |
| George Wang | new | 63 |

## Open, 2026-12-19: edge_case_ratio rewards vocabulary

Reported by the verdikt session. `edge_case_ratio` counts tests whose NAME or body uses
failure words, so a suite named for mechanisms reads low regardless of what it exercises
(trading-bot: 0.18). Same family as the open assertions-per-test question: both reward how a
test is written more than what it catches. Evidence from 19 Dec: 214 mutation-proven checks
across verdikt, trading-hub and trading-bot moved rigour +0.2 in total, and trading-hub's
depth FELL while its coverage rose. Not changed tonight; a rubric decision for JD.


## Spec 0.10.5, 2026-12-19: a git repo is measured by what it tracks

Reported by the jaklabs-crm session. The scanner walked the filesystem, so gitignored
build output counted: jaklabs-website read 134 source files with `infrastructure/cdk.out/`
built and 109 from a clean checkout of the same commit; jaklabs-crm's test functions read
952 dirty vs 913 clean. Files now come from `git ls-files` (filesystem walk only for a
non-git directory), and cdk.out/.serverless/.aws-sam/.turbo/.vercel joined SKIP_DIRS.
Also: a test RUNNER (run-tests.mjs, run_tests.py, test-runner.js) is no longer a test file.

Known limitation, not fixed: a Python module with a hyphen in its filename (publish-facts.py)
can only be loaded via importlib, which module_reach does not see.

Reference movers:

| Person | 0.10.4 | 0.10.5 |
|---|---|---|
| Sebastian Ramirez | 81 | 82 |
| Rich Harris | 76 | 77 |
| Mike Cao | 74 | 72 |


## Spec 0.11.0, 2026-12-19: test depth reads what tests DO (JD's decision)

Two of the open rubric questions, decided by JD:

- **Assertions:** `0.45 * band(assertions_per_test, 0, 3)` became `0.45 * asserting_share`,
  the share of tests that assert anything. The old form paid for fewer, fatter tests:
  morrell added 18 focused tests and its quality fell 0.684 -> 0.674. A hollow test still
  scores zero.
- **Edge cases:** judged from CODE, not words. A test counts when it expects a throw or
  rejection, passes or expects null/None/undefined/NaN, uses an empty collection or string,
  a negative number, or a 4xx/5xx status. Names, docstrings, comments and strings no longer
  count; in JS the old rule counted failure words anywhere in the FILE. JS tests are now
  judged per test (declaration to next declaration), which also gives a per-test assert.

Fleet effect, old -> new rigour: trading-bot 3.7 -> 3.9, trading-hub 5.4 -> 5.6,
morrell-ministries-website 5.4 -> 5.5, jaklabs-crm 6.2 -> 6.3, quarry 6.8 -> 6.9, and
haslett-website 5.9 -> 5.8 (edge 0.98 -> 0.32: its tests read pages as text; the old 0.98
was vocabulary). The third question, cadence decay on finished repos, is NOT changed.

| Person | 0.10.5 | 0.11.0 |
|---|---|---|
| Hynek Schlawack | 83 | 84 |
| Simon Willison | 76 | 77 |
| Rich Harris | 77 | 76 |
| Mike Cao | 72 | 73 |
| Anthony Sottile | 66 | 67 |
| Matt Pocock | 64 | 65 |


## Spec 0.12.0, 2026-12-19: finished repos do not lose points (JD's decision)

Cadence was active months / months from first to last commit, so a finished repo lost
points the moment someone RETURNED to it: the new commit stretched the span across the
quiet months. morrell-ministries-website fell 54 -> 53 and a grade for a test-only commit
after seven quiet weeks. Now a run of 3+ empty months is DORMANCY and leaves the
denominator (reported as `dormant_months`); shorter gaps inside active work still count.
revisit_ratio still separates dump-and-run from maintained work. morrell: cadence
0.636 -> 1.0, judgment 6.1 -> 7.1, score 54 -> 56. Steady repos are unchanged.

| Person | 0.11.0 | 0.12.0 |
|---|---|---|
| Sebastian Ramirez | 82 | 83 |
| Kent C. Dodds | 74 | 80 |
| TJ Holowaychuk | 79 | 78 |
| Luke Edwards | 71 | 75 |
| Feross Aboukhadijeh | 73 | 74 |
| Anthony Sottile | 67 | 68 |
| Jason Miller | 64 | 67 |
| Matt Pocock | 65 | 66 |
| Fabrice Bellard | 50 | 53 |
| Andrej Karpathy | 46 | 51 |
