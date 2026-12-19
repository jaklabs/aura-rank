# AURA

[![CI](https://github.com/jaklabs/aura-rank/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jaklabs/aura-rank/actions/workflows/ci.yml)

**A developer rank you can actually verify — that never sees your code.**

Working name. Spec `v0.12.0`. Early, opinionated, and open on purpose.

```
+--------------------------------------------------------------+
|  AURA  ·  local scan  ·  spec v0.5.0                         |
+--------------------------------------------------------------+
|  SOVEREIGN   87/100                                               |
|  best-in-class. Reference-grade engineering                  |
|  self-assessed · 4 of 8 dimensions measured                  |
+--------------------------------------------------------------+
|  ship           #################### 10.0                    |
|  architecture   ###############.....  7.6                    |
|  judgment       ###################.  9.4                    |
|  transmission   ##################..  9.1                    |
+--------------------------------------------------------------+
   Nothing left this machine.
```
<sub>`pallets/flask`, scanned locally in 0.4s — an early capture from spec v0.5.0. Nothing about it left the machine.</sub>

---

## The problem

There is no way for a developer without a famous employer to show what they can do.

GitHub stars measure marketing. Years of experience measure patience. LeetCode measures
LeetCode. Meanwhile the people who are actually good — the ones running production systems
alone, for real businesses, without a logo behind them — have no legible signal at all.

And the obvious fix is unacceptable: **nobody is uploading their private codebase to a
website to get a score.** Not their client's code, not their startup's code, not their own.
Any ranking system that requires it is dead on arrival, and should be.

## The design that makes it possible

Split the scan from the claim.

```
  LOCAL — never leaves your machine        PUBLIC — opt-in, independently checkable
  +-------------------------------+        +----------------------------------+
  |  aurarank scan ./repo         |        |  aurarank attest                 |
  |    git metadata (dates only)  |        |    published packages            |
  |    file tree structure        |        |    public repos + dependents     |
  |    AST metrics (counts only)  |        |    merged contributions          |
  |                               |        |                                  |
  |  emits: integers and ratios   |        |  emits: a signed, checkable claim|
  |  NO NETWORK CODE AT ALL       |        |  separate binary. separate opt-in|
  +-------------------------------+        +----------------------------------+
                  \                                     /
                   \                                   /
                    v                                 v
                  +---------------------------------------+
                  |  rank engine — open, versioned spec    |
                  +---------------------------------------+
```

`aurarank scan` **contains no network code.** That is not a privacy policy, it is a property of
the source, and you verify it yourself before you ever run the thing:

```bash
grep -rnE 'requests|urllib|http|socket|aiohttp|httpx|ssl' aurarank/
```

The only matches are the docstrings telling you to run it.

**One honest caveat, because a half-true guarantee is worse than none:** the scanner
does use `subprocess` — to run `git`, which is how it reads your commit history. A grep
can't distinguish "runs git" from "runs anything," so that's enforced by a test instead.
[`tests/test_no_network.py`](tests/test_no_network.py) parses every module and fails if a
subprocess call ever invokes something other than `git`, if any network library is
imported, or if `shell=True`, `eval` or `exec` appear. CI runs it on every push.

Everything it emits is integers and ratios. No source text, no file contents, no absolute
paths, no email addresses (author identities are hashed on read and never stored). Read the
exact payload before you share it with anyone:

```bash
python3 -m aurarank.scan ./your-repo --print
```

## Three tiers of claim

The reason most scoring systems become worthless is that they let unverifiable
self-reports sit in the same table as verified facts. This one keeps them apart, visibly.

| Tier | What it means | Fakeable? |
|---|---|---|
| **Self-assessed** | You ran the scan. The JSON is yours, on your disk. | Trivially — it's your file, and we say so |
| **Attested** | Public artifacts checked against public APIs | Hard. Anyone can re-run the check |
| **Witnessed** | An already-ranked developer vouches for a claim | Costs the voucher their own standing |

Self-assessed is the fun one and it's the default. It is **never** presented as
verified, because the moment a ranking system blurs that line it stops being worth anything.

## What it measures, and what it refuses to

Eight dimensions. **Four are measurable from a repository. Four are not**, and this tool
will not pretend otherwise.

| Dimension | Source | Why |
|---|---|---|
| **Rigour** | measured | test **breadth** and **depth**, CI, release tags, tenure, project shape |
| **Architecture** | measured | function length + nesting distributions, substrate breadth, typing (`: any` doesn't count) |
| **Judgment** | measured | revisit ratio, exception precision, cadence (a quiet stretch of 3+ months is dormancy, not a penalty) |
| **Transmission** | measured | doc ratio, docstring coverage, README substance, contributors (dropped when solo) |
| **Embed** | claim + witness | whether you can sit with a customer is not in your AST |
| **Fundamentals** | optional challenge | a timed exercise, not a repo property |
| **Reach** | attested | dependents, installs — public by nature |
| **Renown** | attested | public record — public by nature |

A system that claimed to measure whether you can map a messy business by reading your
source would be obvious nonsense to exactly the people whose respect it needs.

### Tests are judged, not counted

A ratio of test files to source files rewards forty empty test functions over two
that each encode a real incident — and makes the metric gameable by adding filler. So
tests score twice: **breadth** (how much of the codebase has tests near it) and
**depth**, which reads what the tests *do*:

- **asserting share** — the fraction of tests that assert anything at all. A hollow test
  scores zero; a focused one-assertion test scores the same as a long one.
- **edge cases** — tests whose *code* pushes on a failure path: expects a throw or
  rejection, passes or expects `None`/`null`/`undefined`/`NaN`, uses an empty collection
  or string, a negative number, or a 4xx/5xx status. Names, docstrings and comments do
  not count, so a suite cannot score by vocabulary.
- **module reach** — how many of the repo's own importable modules the tests import
  (framework entry files such as Next.js `page.tsx` are not importable and are excluded).

The tool never executes anything, so it **cannot measure coverage** — depth is a set of
static proxies, and the payload says so in a `tests` block you can read. A repo with no
tests reports depth as *unmeasured*, not zero: absent is already punished by breadth,
and counting it twice would double-penalise.

### It measures the commit, not the machine

In a git repository the scanner reads only the files git tracks. Build output, a
`node_modules`, a local `cdk.out` — anything gitignored — cannot change a score, so two
people scanning the same commit get the same number.

### Working alone is not a transmission failure

Contributor count used to be 25% of Transmission, which meant a solo developer
forfeited a quarter of *"can you make other people good"* for having no colleagues —
on a tool built specifically for developers without a company behind them. It was also
measuring the wrong thing: whether others **joined** is reach, not whether the work is
**legible**.

So contributors is now **dropped when a repo is solo**, not scored zero — nobody having
joined is a different fact from teaching badly — and it still counts where collaborators
exist, because sustaining them is real transmission. In its place, **README substance**:
does the README teach, or merely exist? Usage examples, real headings, enough prose to
orient a stranger. A solo developer controls every one of those.

### The load-bearing signal

`revisit_ratio` — the share of files touched in more than one distinct calendar month.

It separates maintained work from dump-and-run work, it is invisible to anyone optimising
for stars or commit counts, and **it cannot be faked without actually doing the thing.**
Most vanity metrics reward volume. This one rewards coming back.

## Anti-gaming

If it works at all, people will game it. Design consequences:

- **Nothing scores on volume.** Not commits, not lines, not repo count. All trivially inflated.
- **Ratios and sustained time only.** You cannot retroactively manufacture three years of
  monthly maintenance without leaving an obvious signature.
- **The spec is open**, so gaming is visible and gets patched like a CVE.
- **Nothing unverifiable is ever scored at the attested tier.**

## Quick start

No install. No dependencies. Clone it and run it:

```bash
git clone https://github.com/jaklabs/aura-rank && cd aura-rank
python3 -m aurarank.scan ~/code/your-project          # stdlib only
python3 -m aurarank.scan ~/code/your-project --print  # audit the exact payload
python3 -m aurarank.scan ~/code/your-project --json me.json
```

Requires Python 3.10+ and `git`. Nothing else. There are no dependencies, deliberately —
a tool that asks you to trust it should not ask you to install forty packages first.

Scanning several repositories at once:

```bash
python3 -m aurarank.portfolio ~/code/*/ --me you@example.com
```

⚠️ **`pip install aura-rank` does not work yet.** The package is not on PyPI —
`pip` resolves nothing and the project page you may find there is a placeholder, not a
release. This section used to lead with that command, which meant the first line anyone
copied was the one that failed. It will be added here when it is real.

## Status

- [x] Local scanner — git, tree, and Python AST signals
- [x] Open scoring spec, versioned
- [x] Terminal rank card
- [x] Calibration against a public corpus — bands anchored + validated
- [x] Multi-repo aggregation — `aurarank portfolio`
- [x] JS/TS analyzer — hand-written scanner, zero dependencies
- [ ] Go and Rust analyzers
- [ ] `aurarank attest` (public signals, separate binary)
- [ ] Witness protocol

### Calibrated — with stated bias

Bands are set against a corpus of 52 public Python/JS/TS repositories plus real private
work, and **validated rather than percentile-fitted** — fitting to the public corpus alone
would put every genuine user in the bottom band. Reproduce it:

```bash
python3 tools/calibrate.py --clone
```

Anchors: `scrapy` **88** · `flask` **87** · `fastapi` **86** · `requests` **84** · `express`
**78** · `axios` **76** · `zod` **72**. A typical solo project lands 15–45.

**The corpus is small (n=52), elite, and covers three languages.** It anchors the top of the scale
credibly and says little about the middle. The per-dimension breakdown is the useful output;
the single number is provisional. Full method, the three bugs calibration exposed, and every
known bias: **[tools/CALIBRATION.md](tools/CALIBRATION.md)**. The anchor scores above come from
that calibration run, on an earlier spec; they are not re-derived on every change.

### The reference set

The "you are here" position compares you with **28 named developers**, each measured by
this same scanner over their own public repositories (`python3 tools/measure_people.py`).
Mostly library and framework authors, plus four **solo product builders** — Pēteris Caune
(Healthchecks.io), Mike Cao (Umami), Elie Steinbock (Inbox Zero), Louis Lam (Uptime Kuma) —
because someone who ships products deserves a comparison with people who do the same.

Every entry is identity-verified: the repos' dominant commit author must match the person,
or each email address used is checked by hand against the repo's own history. The set is
re-measured whenever the spec changes, so you and the reference are never scored by two
versions of the rubric. Who is absent, and why, is in
[`aurarank/reference.py`](aurarank/reference.py).

## Contributing

[`CONTRIBUTING.md`](CONTRIBUTING.md) carries the engineering rules this project runs on —
four questions derived from bugs that actually shipped here, including the one that would
have published a stranger's work under a famous developer's name. PRs against the scoring
spec are the most welcome kind.

## Licence

**MIT.** Fork it, audit it, embed it, sell something built on it. Auditability is the
entire value proposition here — a restrictive licence would defeat the point of the tool.

_(Apache-2.0 was the alternative and adds an explicit patent grant; MIT was chosen for
being shorter and more permissive. Say so if you want it swapped.)_

---

Built by [JAK Labs](https://jaklabs.io) · [rank.jaklabs.io](https://rank.jaklabs.io)
