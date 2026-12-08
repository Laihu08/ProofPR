<h1 align="center">
  <img src="docs/assets/proofpr-banner.png" width="900"
       alt="ProofPR: before-and-after test evidence. A failed check becomes a passing check.">
</h1>

<p align="center">
  <strong>Turn two JUnit reports into a reviewable “failed before, passes after” evidence summary.</strong><br>
  Offline · standard library only · Python 3.11–3.14 · MIT
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#try-the-demo">Demo</a> ·
  <a href="#what-qualifies">What qualifies</a> ·
  <a href="#scope-and-limits">Limits</a> ·
  <a href="docs/headroom-pilot.md">Real pilot</a> ·
  <a href="#agent-skill-optional">Agent skill</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="https://github.com/Laihu08/ProofPR/releases/tag/v0.2.1">v0.2.1 release</a>
</p>

<p align="center">
  <img src="docs/assets/proofpr-demo.png" width="760"
       alt="Terminal showing the ProofPR evidence report for the toy cart demo: status VERIFIED, five checked qualification boxes, and outcome counts of 1 pass and 1 failure before, 2 passes after.">
</p>
<p align="center"><sub>Rendered from the actual output of <code>python examples/run_cart_demo.py</code>: one failed test before, all tests passing after.</sub></p>

ProofPR compares JUnit XML from a **baseline** and a **candidate** run of the same trusted, ordinary functional regression tests. It reports whether that evidence shows the focus test going from failing to passing, without breaking anything that passed before. ProofPR never runs tests, fetches code, contacts a network, or opens pull requests.

## Quick start

ProofPR 0.2.1 is distributed via the [GitHub release](https://github.com/Laihu08/ProofPR/releases/tag/v0.2.1) and source checkouts. It is not on PyPI.

```sh
git clone --branch v0.2.1 https://github.com/Laihu08/ProofPR.git proofpr
cd proofpr
python -m pip install .
proofpr --version
```

![Three steps: run the same tests in two revisions, compare the two JUnit reports locally, read a Markdown or JSON verdict.](docs/assets/proofpr-workflow.svg)

Use separate checkouts of your project and a shared output directory. In this
example, replace the checkout paths, test selector, focus identity, and labels
with your own values. The baseline command is expected to fail the focus test.

```sh
# 1. Run the baseline tests and save the report
mkdir -p "$HOME/proofpr-evidence"
(cd /path/to/baseline && python -m pytest tests/ --junitxml="$HOME/proofpr-evidence/before.xml")

# 2. Run exactly the same tests on the candidate
(cd /path/to/candidate && python -m pytest tests/ --junitxml="$HOME/proofpr-evidence/after.xml")

# 3. Compare the two reports; this step makes no network calls
proofpr --before "$HOME/proofpr-evidence/before.xml" \
  --after "$HOME/proofpr-evidence/after.xml" \
  --focus 'tests.test_cart::test_quantity_arithmetic' \
  --base main --head fix/cart-quantity
```

> **Keep the runs comparable.** Select the same tests on both revisions. `--focus` must exactly match the `classname::name` recorded in both XML files. ProofPR checks that previously passing tests are still present and passing. It cannot confirm that every other baseline test was rerun.

Exit codes: `0` means the evidence qualifies, `1` means the reports are valid but do not qualify, and `2` means a usage or input error.

## Try the demo

In the ProofPR checkout, run the bundled toy shopping-cart demo. The baseline undercharges by one unit when two items are bought, and the candidate fixes the total. The script runs both versions, then passes the freshly generated reports to ProofPR:

```sh
python examples/run_cart_demo.py
```

The static [`examples/`](examples) XML files show the report format without running anything.

## What qualifies

Evidence qualifies only when all of the following hold:

- The baseline and candidate labels differ.
- The exact, unique focus test reports a failure before and a pass after.
- Every previously passing test is still present and passing.
- The candidate reports no failures or errors.

Skipped tests do not count as passes. A whole test module that pytest skipped or could not import during collection (recorded with an empty `classname`) is counted as a skip or an error, never as a pass; tests inside it are absent, so a focus or previously passing test there does not qualify. ProofPR rejects duplicate or incomplete identities, contradictory outcomes, unsupported outcome tags, suite-level errors, inconsistent suite counters, invalid XML, and DTD or entity declarations. It does not evaluate or copy messages, logs, stack traces, timing, or environment data.

<details>
<summary><strong>Advanced commands</strong></summary>

```sh
# Deterministic JSON instead of Markdown
python -m proofpr --before examples/cart-before.xml --after examples/cart-after.xml \
  --focus 'shop.tests.CartTests::test_quantity_arithmetic' \
  --base demo-before --head demo-after --format json

# Run without the console entry point
python -m proofpr --version

# Build an sdist and a wheel (may download build-only tools)
python -m build

# Run ProofPR's own standard-library test suite, offline
python -m unittest discover -s tests -v
```

The [portability workflow](.github/workflows/portability.yml) is configured to run that suite and an installed-wheel smoke test (`scripts/smoke_installed.py`) on Linux, macOS, and Windows with Python 3.11–3.14. That describes configured coverage, not a guarantee for every environment.
</details>

## Agent skill (optional)

Install the CLI in the agent's environment. Then copy [`skills/proofpr`](skills/proofpr) into `.agents/skills/` (Codex), `.claude/skills/` (Claude Code), or the directory your client uses under the [Agent Skills specification](https://agentskills.io/specification). Start a new session and ask the agent to compare two existing reports. The skill grants no tool permissions, and the CLI works without it.

## Real-world pilot

[Headroom token-savings accounting](docs/headroom-pilot.md) records a real public pytest case. The same test fails at the baseline revision and passes at the fix revision in [Headroom PR #5070](https://github.com/headroomlabs-ai/headroom/pull/5070).

## Requirements

- Python 3.11–3.14. No runtime dependencies.
- Each input is a single UTF-8 file of at most 5 MiB.
- Reports must be JUnit XML. Standard [pytest JUnitXML](https://docs.pytest.org/en/stable/how-to/output.html#creating-junitxml-format-files) output was verified in the pilot. Ambiguous results specific to other producers are rejected rather than read as passes.

## Scope and limits

ProofPR compares **reported evidence**. It does not prove a fix is correct, verify how the reports were produced, rerun tests, or sandbox anything. Use it only with code and tests you trust and ran yourself. It is not a tool for reproducing security vulnerabilities. Reports are treated as untrusted data: Markdown output escapes labels and test identities, and both output formats show only a bounded summary, never raw report content.

## Contributing

Bug fixes, regression tests, and docs corrections are welcome. Start with the [contributor guide](CONTRIBUTING.md). AI-assisted PRs are welcome when a human reviews the diff, runs the checks, and discloses the help they used.

## Project logo

<a href="docs/assets/proofpr-logo.png"><img src="docs/assets/proofpr-logo.png" width="96" alt="ProofPR logo: a red X followed by an arrow and a green checkmark."></a>

## License

[MIT](LICENSE)
