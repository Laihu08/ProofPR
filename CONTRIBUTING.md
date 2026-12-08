# Contributing to ProofPR

ProofPR compares existing JUnit reports. Useful changes make that comparison more accurate, easier to understand, or easier to install without expanding what the tool can do.

## Pick a focused change

1. Search [open issues](https://github.com/Laihu08/ProofPR/issues) and [pull requests](https://github.com/Laihu08/ProofPR/pulls) first. Check the issue description and comments for someone already working on it. If a fix is active, don't open a duplicate.
2. Small bug fixes, regression tests, and docs corrections are welcome. For a new feature, dependency, report format, or change to what counts as verified evidence, open an issue and agree on the scope before writing the patch.
3. Fork the repo and create a branch from current `main`. Keep the PR to one problem; leave unrelated cleanup and release changes out.

## Show that it works

From the root of your fork, with Python 3.11 or newer:

```sh
python -m unittest discover -s tests -v
python examples/run_cart_demo.py
git diff --check
```

For a behavioral fix, add a regression test. Run the **same test** on the baseline and the patched version under the same conditions. Show that it fails for the reported reason before and passes after. Record the revision(s), commands, and actual results, including skips or checks you couldn't run. For documentation-only changes, check the changed links and run any commands you added or edited.

Before review, fill out the PR checklist and link the issue if there is one. Use small synthetic or sanitized examples. Don't upload raw reports containing secrets, personal data, or private code. The [Headroom pilot](docs/headroom-pilot.md) shows what useful before/after evidence looks like.

## AI assistance is welcome, with rules

- **A human owns the contribution.** Read and understand every changed line, verify commands and dependencies, run the checks yourself, and be able to explain the change in review. Don't submit an unattended agent's output.
- **Disclose material AI assistance.** Name the tool and what it helped with (for example, a regression-test draft), and say what you personally verified. Do not include private prompts or logs. Never present generated test results or citations as real.
- **Respect licenses and privacy.** Don't paste private code or credentials into an AI tool, or submit copied code you don't have the right to contribute. Credit third-party material where appropriate.
- **Keep the project narrow.** ProofPR reads existing JUnit reports offline and has no runtime dependencies. Don't add automatic test execution, network calls, PR posting, or vulnerability reproductions. If you find a security issue in ProofPR, use [private vulnerability reporting](https://github.com/Laihu08/ProofPR/security) if enabled; don't post sensitive details publicly.
- **No bot spam or rubber stamps.** No duplicate PRs, bulk generated changes, or undisclosed AI-only reviews. Wait for maintainer review and address feedback; don't merge your own change without it.

PRs without evidence, disclosure (when applicable), or human review may be closed until those requirements are met. By submitting a contribution, you agree to license it under the project's [MIT license](LICENSE).
