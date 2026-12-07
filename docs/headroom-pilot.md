# Pilot: Headroom token-savings accounting

ProofPR qualified a real, focused functional regression from [Headroom PR #5070](https://github.com/headroomlabs-ai/headroom/pull/5070). The baseline counted an already-credited Read as new input again when a temporary offset went away. The candidate records that recovery as replay. This test uses generated messages and mocks the upstream provider; it does not call Anthropic.

| Input | Result |
| --- | --- |
| Baseline `d72e56fbbc58373058f89fd8476604e6f1baaefa` | 1 failing assertion: “counted the Read as new again” |
| Candidate `a89f58d65b009f32262fb52130d0cdb67a42675b` | 1 passed |
| ProofPR verdict for the two pytest JUnit reports | Verified; 5 of 5 evidence checks |

The two isolated Linux trees used the same Python 3.12 and pytest environment, a byte-identical copy of the candidate's `tests/test_read_maturation_handler_nobust.py` (SHA-256 `5cf66ecdc91455ea6cce2c48a858619802f8e6750305d5a0d87a88c08114e68d`), and the same locally built native extension (unchanged native source between the revisions). Each process had a fresh home and no provider credentials. A setup attempt without the extension could not start the proxy and was discarded; it was not counted as a baseline failure.

To repeat, prepare isolated snapshots of both commits using Headroom's documented installation/build procedure. Put the identical candidate test file under `tests/` in each snapshot. In your trusted test environment (no live provider credentials), run the following separately in each snapshot, substituting different absolute paths for the report files:

```text
python -m pytest -c /dev/null -o junit_family=xunit2 --rootdir . --junitxml /absolute/path/to/report.xml tests/test_read_maturation_handler_nobust.py::test_a_matured_read_recovering_from_an_offset_is_not_new_input
```

Then compare the reports:

```text
proofpr --before base.xml --after head.xml --focus tests.test_read_maturation_handler_nobust::test_a_matured_read_recovering_from_an_offset_is_not_new_input --base d72e56fbbc58373058f89fd8476604e6f1baaefa --head a89f58d65b009f32262fb52130d0cdb67a42675b --format json
```

This is evidence for one specific behavior only, not certification of the full PR, its complete test suite, or any other property. Raw reports are omitted because they include local machine paths and test output.
