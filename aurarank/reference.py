"""Measured reference portfolios, for the "you are here" position.

    NO NETWORK. These are static measurements, shipped with the package.

Every number here was produced by this same tool over that person's public
repositories, using the email that dominates their own commit history. Nobody's
score is an opinion, and anyone can reproduce the set:

    python3 tools/measure_people.py

That reproducibility is the only thing that makes it defensible to put a
stranger's name on a chart beside yours.

READ THIS BEFORE QUOTING A PERCENTILE
-------------------------------------
This is a small, deliberately chosen reference set -- not a census. A position
against it means "where you sit among these measured portfolios", and nothing
whatsoever about all developers alive. The tool will not print a global
percentile, because it has no population to compute one from and inventing one
would be the exact dishonesty the project exists to avoid.

Caveats that belong with the numbers:
  * Some portfolios are a single repository. Thin, and marked by `repos`.
  * Every entry is IDENTITY-VERIFIED: the dominant commit author in the repos
    must match the named person, or the entry is dropped. An earlier run of the
    harness inferred "whoever committed most" and would have credited John Gee's
    work on commander.js to TJ Holowaychuk, and two commits by a contributor to
    John Carmack. Nothing here is attributed on a guess.
  * Only portfolios where all four dimensions could be measured are included.
    C and Java repositories score on three and are not comparable, so Rich
    Hickey and Salvatore Sanfilippo are absent rather than misrepresented.
  * Agent-era developers can fall outside this method entirely. Lauren Tan
    (pstack) is absent: her current work lives in a team repository where
    her commits carry a GitHub noreply address and most commits are authored
    by "Cursor Agent". Identity here is the commit author, and when agents
    write the commits that identity no longer points at a person.
  * Solo product builders (added 2026-12-18): Peteris Caune, Mike Cao, Elie
    Steinbock and Louis Lam each build and run a real product largely alone, in
    the open -- the comparison the library authors above cannot offer someone
    who ships product. George Wang is agent-era like Lauren Tan, but his commits
    are on his own repos under his own address, so identity still holds.
  * A low score is not a low opinion. Teaching artifacts like nanoGPT are
    deliberately unmaintained minimal code -- scoring them low on maintenance
    discipline is the tool working, not a judgement of the author.
"""

from __future__ import annotations

from typing import NamedTuple


class Ref(NamedTuple):
    name: str
    score: int
    rigour: float
    architecture: float
    judgment: float
    transmission: float
    repos: int

    @property
    def craft(self) -> float:
        """Architecture and judgment: what the code is like."""
        return round((self.architecture + self.judgment) / 2, 2)

MEASURED_AT = "2026-12-18"
SPEC = "0.10.5"

# Re-measured 2026-12-18: every repository fetched to its current default branch,
# then scored by the SAME scanner users are scored by. Until then the set was
# spec 0.8.0 (Aug 2026) while the scanner was 0.10.0, so a user's position was
# computed across two versions of the rubric. tools/CALIBRATION.md has the
# per-person split of how much each score moved from code vs. from spec.

REFERENCE: list[Ref] = [
    Ref('Will McGugan', 84, 9.0, 7.1, 8.1, 9.3, 2),
    Ref('Hynek Schlawack', 83, 9.7, 5.8, 9.2, 8.4, 2),
    Ref('Matteo Collina', 83, 9.6, 8.2, 8.0, 7.3, 1),
    Ref('David Lord', 82, 9.7, 7.3, 8.1, 7.8, 4),
    Ref('Sebastian Ramirez', 82, 9.6, 8.1, 7.6, 7.3, 4),
    Ref('Tom Christie', 80, 9.7, 7.1, 7.5, 7.8, 2),
    Ref('Sindre Sorhus', 79, 9.7, 7.8, 7.8, 6.3, 4),
    Ref('TJ Holowaychuk', 79, 9.5, 7.9, 8.9, 5.2, 1),
    Ref('Rich Harris', 77, 9.6, 6.7, 6.5, 7.9, 2),
    Ref('Armin Ronacher', 77, 8.6, 7.9, 7.1, 7.2, 2),
    Ref('Louis Lam', 77, 8.6, 7.3, 8.5, 6.3, 1),
    Ref('Simon Willison', 76, 9.7, 5.3, 7.9, 7.4, 4),
    Ref('Peteris Caune', 76, 8.8, 8.0, 8.1, 5.3, 1),
    Ref('Kent C. Dodds', 74, 8.4, 7.7, 6.3, 7.2, 1),
    Ref('Colin McDonnell', 73, 9.2, 7.5, 7.4, 5.2, 1),
    Ref('Feross Aboukhadijeh', 73, 9.4, 8.5, 4.0, 7.2, 1),
    Ref('Guillermo Rauch', 73, 8.7, 8.3, 6.6, 5.7, 1),
    Ref('Mike Cao', 72, 8.3, 7.8, 8.4, 4.5, 1),
    Ref('Elie Steinbock', 72, 8.4, 7.6, 8.4, 4.4, 1),
    Ref('Ned Batchelder', 71, 9.8, 4.5, 7.0, 7.1, 1),
    Ref('Luke Edwards', 71, 8.7, 8.2, 4.8, 6.7, 3),
    Ref('Mitchell Hashimoto', 70, 5.4, 7.7, 9.8, 5.2, 1),
    Ref('Anthony Sottile', 66, 9.3, 6.1, 7.1, 4.2, 2),
    Ref('Jason Miller', 64, 9.4, 6.6, 2.4, 7.4, 3),
    Ref('Matt Pocock', 64, 8.4, 6.7, 5.6, 5.3, 4),
    Ref('George Wang', 63, 5.5, 6.6, 7.4, 5.8, 3),
    Ref('Fabrice Bellard', 50, 5.0, 5.6, 7.6, 1.9, 1),
    Ref('Andrej Karpathy', 46, 1.8, 4.8, 4.6, 7.1, 3),
]

def position(score: int) -> dict:
    """Where a score sits in the reference set. Deliberately not a percentile
    of developers -- only a rank among these named, reproducible measurements."""
    above = [r for r in REFERENCE if r.score > score]
    below = [r for r in REFERENCE if r.score <= score]
    nearest = min(REFERENCE, key=lambda r: abs(r.score - score))
    return {
        "rank": len(above) + 1,
        "of": len(REFERENCE) + 1,
        "above": above[-1].name if above else None,
        "below": below[0].name if below else None,
        "nearest": nearest.name,
        "nearest_score": nearest.score,
        "reference_measured_at": MEASURED_AT,
    }

# The repositories each portfolio was BUILT FROM, so a reader can check the
# measurement rather than take it on faith. Lifted from tools/measure_people.py,
# which is the harness that produced REFERENCE above.
#
# ⚠️ THESE ARE THE REPOSITORIES CONSIDERED, NOT THE ONES SCORED, and for one
# person those differ: Andrej Karpathy lists four and `repos` says three, because
# a repository that cannot be measured on all four dimensions is dropped rather
# than misrepresented (see the caveats at the top of this file). So anything
# displaying this list must read `repos` for how many were actually scored and
# must not claim every slug here contributed a number. Presenting four as
# measured when three were is a small lie about a named stranger, which is
# exactly what the reproducibility note above exists to prevent.
CONSIDERED: dict[str, tuple[str, ...]] = {
    'Hynek Schlawack': ('hynek__structlog', 'python-attrs__attrs',),
    'David Lord': ('pallets__flask', 'pallets__jinja', 'pallets__click', 'pallets__itsdangerous',),
    'Matteo Collina': ('pinojs__pino',),
    'Feross Aboukhadijeh': ('feross__standard',),
    'Sebastian Ramirez': ('tiangolo__typer', 'tiangolo__sqlmodel', 'tiangolo__asyncer', 'tiangolo__fastapi',),
    'Will McGugan': ('Textualize__rich', 'Textualize__textual',),
    'Tom Christie': ('encode__httpx', 'encode__starlette',),
    'Sindre Sorhus': ('sindresorhus__got', 'sindresorhus__execa', 'sindresorhus__ora', 'sindresorhus__p-limit',),
    'Simon Willison': ('simonw__datasette', 'simonw__sqlite-utils', 'simonw__llm', 'simonw__shot-scraper',),
    'Ned Batchelder': ('nedbat__coveragepy',),
    'Rich Harris': ('sveltejs__svelte', 'sveltejs__kit',),
    'TJ Holowaychuk': ('expressjs__express',),
    'Guillermo Rauch': ('socketio__socket.io',),
    'Armin Ronacher': ('mitsuhiko__minijinja', 'mitsuhiko__insta',),
    'Kent C. Dodds': ('kentcdodds__match-sorter',),
    'Colin McDonnell': ('colinhacks__zod',),
    'Luke Edwards': ('lukeed__clsx', 'lukeed__polka', 'lukeed__uvu',),
    'Mitchell Hashimoto': ('mitchellh__libxev',),
    'Matt Pocock': ('mattpocock__ts-reset', 'mattpocock__evalite', 'mattpocock__sandcastle', 'mattpocock__ts-error-translator',),
    'Anthony Sottile': ('asottile__pyupgrade', 'asottile__add-trailing-comma',),
    'Fabrice Bellard': ('bellard__quickjs',),
    'Jason Miller': ('developit__htm', 'developit__microbundle', 'developit__redaxios', 'developit__unfetch', 'developit__greenlet',),
    'George Wang': ('georgewangyu__GeorgeCodingAgent', 'georgewangyu__georgeskills', 'georgewangyu__liferepo', 'georgewangyu__GeorgeVideoAgent',),
    'Peteris Caune': ('healthchecks__healthchecks',),
    'Mike Cao': ('umami-software__umami',),
    'Elie Steinbock': ('elie222__inbox-zero',),
    'Louis Lam': ('louislam__uptime-kuma',),
    'Andrej Karpathy': ('karpathy__nanoGPT', 'karpathy__micrograd', 'karpathy__minGPT', 'karpathy__nn-zero-to-hero',),
}


def roster() -> list[dict]:
    """REFERENCE as plain JSON-able rows, newest calibration, best first.

    Exists so a consumer (the jaklabs-crm rank page) can show the set a position
    was computed against WITHOUT keeping its own copy. A second copy would drift,
    and a roster that disagrees with the rank beside it is worse than no roster:
    the page would say 21st of 22 next to a list the reader can count differently.
    """
    from .scan import tier_of
    rows = []
    for r in sorted(REFERENCE, key=lambda x: -x.score):
        grade, blurb = tier_of(r.score)
        rows.append({
            "name": r.name,
            "score": r.score,
            "grade": grade,
            "grade_means": blurb,
            "dimensions": {
                "rigour": r.rigour,
                "architecture": r.architecture,
                "judgment": r.judgment,
                "transmission": r.transmission,
            },
            "craft": r.craft,
            "repos_scored": r.repos,
            "considered": list(CONSIDERED.get(r.name, ())),
            "measured_at": MEASURED_AT,
        })
    return rows
