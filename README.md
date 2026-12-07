# ProofPR 0.2.1

ProofPR is a portable Python 3.11–3.14, standard-library-only command-line tool for comparing two JUnit XML reports from trusted, ordinary functional regression tests. It does not execute tests, fetch repositories, contact a network service, submit pull requests, or reproduce security vulnerabilities.

Authors run the same trusted test suite on a baseline and candidate, export JUnit XML, and then run:

```sh
python -m proofpr \
  --before examples/cart-before.xml \
  --after examples/cart-after.xml \
  --focus 'shop.tests.CartTests::test_quantity_arithmetic' \
  --base main --head fix/cart-quantity
```

Add `--format json` for deterministic JSON instead of Markdown. The process exits 0 when all qualification checks pass, 1 when valid reports do not qualify, and 2 for usage or input errors. A `proofpr` console entry is declared in `pyproject.toml` for installations built from this repository.

## Install and run

ProofPR uses standard setuptools metadata and has no runtime dependencies. Install a source checkout, sdist, or wheel with normal pip:

```sh
python -m pip install .
proofpr --version
python -m proofpr --version
```

Building distributions uses the usual Python packaging tools (and may require downloading build-only dependencies):

```sh
python -m build
```

The resulting `dist/` directory contains a traditional source distribution and a platform-independent wheel. Once installed, comparison is fully offline and uses only the Python standard library.

Evidence qualifies only if:

- the baseline and candidate labels differ;
- the exact, unique focus test reports a JUnit failure before and a pass after;
- every previously passing test is still present and passing; and
- the candidate has no reported failures or errors.

Skipped tests are not passes. Duplicate or incomplete identities, contradictory outcomes, invalid or oversized XML, and DTD/entity declarations are rejected. Test messages, logs, stack traces, timing, and environment data are neither evaluated nor copied into output. Inputs are single UTF-8 files, up to 5 MiB each. Unsupported outcome tags, suite-level errors and inconsistent suite counters (when supplied) are rejected rather than treated as passes.

The reports are untrusted data. Markdown output escapes report labels and test identity text, and both formats expose only the bounded evidence summary—not raw report content.

## Scope and limits

ProofPR compares **reported evidence**. It does not independently prove that a fix is correct, confirm how the reports were produced, rerun tests, or sandbox tests. Use it only with reports from tests and code you trust and ran yourself. Check that both runs selected the same tests: qualification requires previously passing tests to remain present and passing, but it does not establish that every other baseline test was rerun. JUnit is a family of formats; ambiguous producer-specific results are rejected rather than interpreted as passes. Standard pytest JUnit reports were verified in the pilot below.

The example describes an illustrative shopping-cart quantity arithmetic regression and contains no private code or information.

## Run the demo from scratch

The supplied XML files illustrate the report format. To independently generate
two real test reports from the included toy shopping-cart implementation, run:

```sh
python examples/run_cart_demo.py
```

The demo runs a small trusted suite twice. The baseline charges one unit less
than it should when two items are bought; the candidate fixes the total. It
then passes the actual reports to ProofPR and prints the Markdown result.

## Agent skill (optional)

Install the CLI in the environment the agent uses. Then copy the full
[`skills/proofpr`](skills/proofpr) directory into your target project's
`.agents/skills/` (Codex) or `.claude/skills/` (Claude Code). For another
client, use its [Agent Skills](https://agentskills.io/specification) install
directory. Start a new session and ask it to compare two existing JUnit reports.
The skill is not needed to use the CLI and does not grant tool permissions.

## Real functional pilot

[Headroom token-savings accounting](docs/headroom-pilot.md) documents a real
pytest failure before and pass after, using the same test at both revisions.

## Tests

Run the standard-library test suite offline from the repository root:

```sh
python -m unittest discover -s tests -v
```

The GitHub Actions portability workflow is configured to run that suite on Linux, macOS, and Windows with Python 3.11, 3.12, 3.13, and 3.14. Each matrix job builds both distribution formats, creates a clean virtual environment outside the checkout, installs the wheel with `--no-index --no-deps`, and runs `scripts/smoke_installed.py`. The smoke covers the installed `proofpr` console entry in Markdown and JSON modes, `python -m proofpr`, Unicode paths containing spaces, UTF-8 Markdown output, and exit statuses 0, 1, and 2.

These are the platforms and interpreter versions exercised by the workflow; the claim is about the configured test coverage, not a guarantee about every Python environment.

## License

ProofPR is available under the [MIT License](LICENSE).
