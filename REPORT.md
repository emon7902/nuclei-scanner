# Nuclei Scanner Assessment Report

- **Fork:** https://github.com/shiumahmedsowad-ui/nuclei-scanner
- **Branch:** `improvement-severity-download`
- **Commit:** `9b19f14` — Add downloadable JSONL scan results

## Architecture

The project is a local Flask interface for running a narrowly scoped Nuclei scan against the practice website. The user opens the scanner in a browser, enters a target URL, and submits the form. Flask validates that the target is an HTTP(S) origin in the configured allowlist. By default, only the local practice origins `http://127.0.0.1:8000` and `http://localhost:8000` are authorized. An invalid or unauthorized target is rejected before the scanner is started.

For an authorized target, Flask starts the Nuclei command-line program with the bundled `http-missing-security-headers.yaml` template. The template checks for four response headers: `X-Content-Type-Options`, `Content-Security-Policy`, `X-Frame-Options`, and `Referrer-Policy`. Nuclei writes JSON Lines (JSONL) results to a uniquely named file under `results/`. Flask reads and parses each non-empty JSONL line, then displays the findings in the browser. A successful scan with no findings is distinguished from a scanner failure; no findings do not prove that a website is secure.

## Limitation and improvement

Before the change, Nuclei output was saved on disk, but the browser provided no way to retrieve the raw JSONL. I added a **Download JSONL results** link after a successful scan when an output file exists. Each scan receives a randomly generated ID. The download route accepts only a 32-character lowercase hexadecimal ID and serves the corresponding file from the results directory. This avoids accepting an arbitrary file path from a browser request. The downloaded content is the original Nuclei output, not a reconstruction of the displayed table.

## Tests and results

The automated tests use Flask's test client. In the normal case, a mocked Nuclei process writes a JSONL finding; the test checks that the results page exposes a download link and that downloading it returns the exact JSONL bytes as an attachment with the expected media type. In the failure case, malformed and unknown scan IDs return HTTP 404. The full unit suite passed: **11 tests, 0 failures**. Existing tests also cover target authorization, missing scanner, scanner errors, timeouts, JSONL parsing, and empty results. Pylance reported no syntax errors in the changed Python files, and `git diff --check` passed.

The suite can be run from the project directory on Windows after setting up the environment:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

In the validation environment, the pre-existing `venv` could not start because its configuration referred to a missing base Python executable. I ran the tests with Python 3.14 and the already-installed project dependencies. A separate live Nuclei scan was not verified: Windows Application Control blocked the executable, so the unit tests confirm the Flask/download behavior with a mocked scanner process, not that the local Nuclei binary can launch.

## Difficulty resolved and evidence

One setup difficulty was that the practice page lives in `practice-site/`, while the original README command served the project root. I updated the documented server command to serve `practice-site/` directly, so the practice website appears at `http://127.0.0.1:8000`.

The JSONL download also needed to be restricted to files produced by this application. Using a generated scan ID and rejecting other ID formats resolved that without exposing a general file-serving route.

Attach your three screenshots separately with the submission:

1. The practice website open at `http://127.0.0.1:8000`.
2. The scanner page before scanning, showing the authorized local target.
3. The completed scan results, including the JSONL download link.

Include evidence that both local services were running as well—either one screenshot with both terminal windows visible or separate terminal screenshots. Do not describe a mocked unit test as a live scan. Before capturing a live-results screenshot, use an official Nuclei executable approved by the computer administrator; do not bypass the Application Control block.
