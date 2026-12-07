# ProofPR 0.1

ProofPR is a Python 3.11+ standard-library-only command-line tool for comparing two JUnit XML reports from trusted, ordinary functional regression tests. It does not execute tests, fetch repositories, contact a network service, submit pull requests, or reproduce security vulnerabilities.

Authors run the same trusted test suite on a baseline and candidate, export JUnit XML, and then run:

```sh
python -m proofpr \
  --before examples/cart-before.xml \
  --after examples/cart-after.xml \
  --focus 'shop.tests.CartTests::test_quantity_arithmetic' \
  --base main --head fix/cart-quantity
```

Add `--format json` for deterministic JSON instead of Markdown. The process exits 0 when all qualification checks pass, 1 when valid reports do not qualify, and 2 for usage or input errors. A `proofpr` console entry is declared in `pyproject.toml` for installations built from this repository.

Evidence qualifies only if:

- the baseline and candidate labels differ;
- the exact, unique focus test reports a JUnit failure before and a pass after;
- every previously passing test is still present and passing; and
- the candidate has no reported failures or errors.

Skipped tests are not passes. Duplicate or incomplete identities, contradictory outcomes, invalid or oversized XML, and DTD/entity declarations are rejected. Test messages, logs, stack traces, timing, and environment data are neither evaluated nor copied into output. Inputs are single UTF-8 files, up to 5 MiB each. Unsupported outcome tags, suite-level errors and inconsistent suite counters (when supplied) are rejected rather than treated as passes.

The reports are untrusted data. Markdown output escapes report labels and test identity text, and both formats expose only the bounded evidence summary—not raw report content.

## Scope and limits

ProofPR compares **reported evidence**. It does not independently prove that a fix is correct, confirm how the reports were produced, rerun tests, or sandbox tests. Use it only with reports from tests and code you trust and ran yourself.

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

## Tests

Run the standard-library test suite offline from the repository root:

```sh
python -m unittest discover -s tests -v
```
