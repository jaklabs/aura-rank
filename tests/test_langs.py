"""Regression tests for the language analyzers.

The JS/TS scanner is a hand-written heuristic, not a parser. That makes a test
suite the only thing standing between it and silent wrongness -- every case here
is one the scanner previously got wrong, or one it would be easy to break.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from aurarank import langs

TS = '''
/** Adds numbers. */
export function add(a: number, b: number): number {
  if (a > 0) { for (const x of [1]) { while (true) { break; } } }
  return a + b;
}
const re = /\\}\\{/g;
const s = `tmpl ${ {a: 1}.a } end`;
function loose(x: any) { return x; }
async function risky() {
  try { await go(); } catch (e) {}
  try { await go(); } catch (e) { console.error(e); }
  try { await go(); } catch (e) { report(e); throw e; }
}
'''


def summary(src, typed=True):
    return langs.summarize(langs.analyze_js(src, typed_lang=typed))


def test_counts_block_bodied_functions():
    assert summary(TS)["functions"] == 3


def test_braces_in_regex_and_templates_do_not_corrupt_nesting():
    # if > for > while == 3. A `/\}\{/` regex and a `${ {a:1}.a }` interpolation
    # both contain braces that would break naive counting.
    assert summary(TS)["nesting_p90"] == 3


def test_any_does_not_count_as_typed():
    s = summary(TS)
    assert s["typable_functions"] == 3
    assert s["type_coverage"] == 0.333          # only `add`
    assert s["any_annotations"] == 1


def test_empty_and_log_only_catches_are_imprecise():
    s = summary(TS)
    assert s["except_handlers"] == 3
    assert s["imprecise_handlers"] == 2         # empty, and console-only
    assert s["except_precision"] == 0.333


def test_jsdoc_survives_export_modifier():
    assert summary(TS)["docstring_coverage"] > 0


def test_plain_js_is_not_penalised_for_being_untyped():
    # A .js file CANNOT carry annotations. Scoring it 0% typed would be measuring
    # the language, not the developer -- so it must be excluded, not zeroed.
    s = summary("function f(a) { return a; }", typed=False)
    assert s["typable_functions"] == 0
    assert s["type_coverage"] is None


def test_python_still_works():
    a = langs.analyze_python(
        "def f(x: int) -> int:\n    '''doc'''\n    try:\n        pass\n"
        "    except ValueError:\n        pass\n    return x\n")
    s = langs.summarize(a)
    assert s["functions"] == 1
    assert s["type_coverage"] == 1.0
    assert s["docstring_coverage"] == 1.0
    assert s["except_precision"] == 1.0


# --- test quality -----------------------------------------------------------

REAL = '''
def test_a_missing_issue_number_is_a_safe_no_op():
    """Never crash, and never claim clear as though it checked."""
    r = guard.check(None)
    assert r["alreadyBilled"] is False
    assert "no issue" in r["verdict"]

def test_a_voided_invoice_does_not_block_a_rebill():
    r = guard.check("103384", invoices=[{"TotalAmt": 0}])
    assert r["paid"] == []
'''

HOLLOW = "\n".join(f"def test_{i}(): pass" for i in range(40))


def test_hollow_test_files_cannot_game_the_score():
    """The whole reason this exists.

    A file-count ratio rewards forty empty test functions over two that each
    encode a real incident. Depth has to invert that, or the metric is an
    invitation to write filler.
    """
    real = langs.test_quality(langs.analyze_tests_python(REAL), source_modules=10)
    hollow = langs.test_quality(langs.analyze_tests_python(HOLLOW), source_modules=10)
    assert real["quality"] > hollow["quality"] * 4
    assert hollow["quality"] < 0.1


def test_assertions_and_edge_cases_are_both_counted():
    q = langs.test_quality(langs.analyze_tests_python(REAL), source_modules=10)
    assert q["test_functions"] == 2
    assert q["assertions_per_test"] >= 1.5
    assert q["edge_case_ratio"] > 0        # "missing", "None", "voided"


def test_no_tests_means_unmeasured_not_zero():
    """A repo with no tests has no test QUALITY to report. Returning 0.0 would be
    the fallback bug this project keeps producing -- absent is not bad."""
    assert langs.test_quality(langs.analyze_tests_python("x = 1"), source_modules=10) is None



NODE_TEST = """
const { test } = require('node:test');
const assert = require('node:assert');
const { handler } = require('../lambda/machine-auth');
import { sign } from '../lib/sign.ts';
const later = await import('./helpers/clock.mjs');
// const ghost = require('../not/a/real/import');
test('a missing token is refused, never waved through', async () => {
  assert.equal(handler({}).statusCode, 401);
  assert.ok(!handler({}).body.includes('secret'));
  assert.strict.deepEqual(sign('a'), sign('a'));
});
test('a valid token passes', () => {
  assert.notEqual(handler({ token: 'x' }).statusCode, 401);
  expect(sign('b')).toBe(sign('b'));
});
"""


def test_node_assert_style_counts_as_assertions():
    """Regression, 2026-12-18: `assert.equal(` was invisible -- only `assert(` and
    `expect(` matched -- so this fleet's node:test suites all read 0 assertions."""
    a = langs.analyze_tests_js(NODE_TEST)
    assert a["test_fns"] == 2, a
    assert a["assertions"] == 5, a


def test_relative_imports_are_distinct_local_modules():
    """Regression: module paths were read from blanked code (empty), and keyed by
    split('/')[0], which made every relative import the same module, '..'."""
    a = langs.analyze_tests_js(NODE_TEST)
    assert a["modules"] == {"lambda/machine-auth", "lib/sign", "helpers/clock"}, a["modules"]


def test_an_import_inside_a_comment_does_not_count():
    assert "not/a/real/import" not in langs.analyze_tests_js(NODE_TEST)["modules"]


def test_packages_are_not_counted_as_the_repos_modules():
    mods = langs.analyze_tests_js(NODE_TEST)["modules"]
    assert not any("node:" in m or m in ("node:test", "node:assert") for m in mods), mods


def test_test_path_classification():
    """Regressions reported by the new-build session, 2026-12-18."""
    from aurarank.scan import is_test_path, SOURCE_EXT
    assert SOURCE_EXT[".mjs"] == "javascript" and SOURCE_EXT[".cjs"] == "javascript"
    yes = ["tests/acceptQuote.mjs", "src/a.test.ts", "pkg/x_test.go", "test_quarry.py",
           "src/__tests__/b.tsx", "lib/c.spec.js", "spec/d.rb"]
    no = ["src/app/services/blower-door-test/page.tsx", "src/latest.ts", "src/contest.py",
          "src/attestation.py", "src/testimonials/page.tsx"]
    for p in yes:
        assert is_test_path(p, "javascript"), p
    for p in no:
        assert not is_test_path(p, "typescript"), p
    assert not is_test_path("scripts/run-tests.sh", "shell")


REGEX_GUARD = """
const TRADE_VERBS = /buy|sell/;
let failures = 0;
function check(name, cond) { if (!cond) failures++; }
check('no trade verbs', !TRADE_VERBS.test(src));
check('no sim copy', !/back to sim/i.test(x));
const ts = files.filter(f => /\\.tsx?$/.test(f));
const want = s.expect.filter(Boolean);
"""


def test_regexp_test_calls_are_not_test_declarations():
    """Regression reported by the verdikt session, 2026-12-18: `.test(` and
    `.expect.` after a dot were counted, so a check()-style suite got a depth
    score computed from RegExp calls instead of None."""
    a = langs.analyze_tests_js(REGEX_GUARD)
    assert a["test_fns"] == 0, a
    assert a["assertions"] == 0, a
    assert langs.test_quality(a, source_modules=10) is None


def test_node_subtests_still_count():
    a = langs.analyze_tests_js("test('outer', async (t) => { await t.test('inner', () => { assert.ok(1); }); });")
    assert a["test_fns"] == 2, a


def test_app_router_entry_files_are_not_reachable_modules():
    """Regression reported by the morrell session, 2026-12-18."""
    from aurarank.scan import is_app_entry
    for p in ["src/app/page.tsx", "src/app/donate/layout.tsx", "app/blog/[slug]/page.tsx",
              "src/app/not-found.tsx", "src/app/sitemap.ts"]:
        assert is_app_entry(p), p
    for p in ["src/app/api/contact/route.ts", "src/lib/mailer.ts", "src/components/page.tsx",
              "src/pages/page.py", "src/app/lib/layout-utils.ts"]:
        assert not is_app_entry(p), p


def test_test_runners_are_not_test_files():
    from aurarank.scan import is_test_path
    for p in ["scripts/run-tests.mjs", "scripts/run_tests.py", "tests/test-runner.js"]:
        assert not is_test_path(p, "javascript"), p
    assert is_test_path("tests/test_runs.py", "python")


def test_scan_reads_tracked_files_not_build_output():
    """Regression reported by the jaklabs-crm session, 2026-12-18: gitignored
    build output (cdk.out) counted as source, so a scan depended on the machine."""
    import subprocess, tempfile, pathlib
    from aurarank.scan import walk_sources
    with tempfile.TemporaryDirectory() as d:
        r = pathlib.Path(d)
        (r / "src").mkdir(); (r / "src" / "a.ts").write_text("export const a = 1;\n")
        (r / "out").mkdir(); (r / "out" / "gen.js").write_text("x\n")
        (r / ".gitignore").write_text("out/\n")
        for c in (["init", "-q"], ["add", "."], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "a"]):
            subprocess.run(["git", "-C", d, *c], check=True)
        (r / "src" / "untracked.ts").write_text("x\n")
        got = sorted(str(p.relative_to(r)) for p in walk_sources(r))
        assert got == [".gitignore", "src/a.ts"], got

if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"  PASS  {name}")
            except AssertionError as e:
                fails += 1; print(f"  FAIL  {name}: {e}")
    print(f"\n{'all passed' if not fails else str(fails) + ' FAILED'}")
    sys.exit(1 if fails else 0)
