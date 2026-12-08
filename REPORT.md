# Nuclei Scanner Assessment Report

- **Fork:** https://github.com/shiumahmedsowad-ui/nuclei-scanner
- **Branch:** `improvement-severity-download`
- **Implementation commit:** `9b19f14` — Add downloadable JSONL scan results

## Architecture

The project is a local Flask interface for running a narrowly scoped Nuclei scan against the practice website. The user opens the scanner in a browser, enters a target URL, and submits the form. Flask validates that the target is an HTTP(S) origin in the configured allowlist. By default, only the local practice origins `http://127.0.0.1:8000` and `http://localhost:8000` are authorized. An invalid or unauthorized target is rejected before the scanner is started.

For an authorized target, Flask starts the Nuclei command-line program with the bundled `http-missing-security-headers.yaml` template. The template checks for four response headers: `X-Content-Type-Options`, `Content-Security-Policy`, `X-Frame-Options`, and `Referrer-Policy`. Nuclei writes JSON Lines (JSONL) results to a uniquely named file under `results/`. Flask reads and parses each non-empty JSONL line, then displays the findings in the browser. A successful scan with no findings is distinguished from a scanner failure; no findings do not prove that a website is secure.

## Limitation and improvement

Before the change, Nuclei output was saved on disk, but the browser provided no way to retrieve the raw JSONL. I added a **Download JSONL results** link after a successful scan when an output file exists. Each scan receives a randomly generated ID. The download route accepts only a 32-character lowercase hexadecimal ID and serves the corresponding file from the results directory. This avoids accepting an arbitrary file path from a browser request. The downloaded content is the original Nuclei output, not a reconstruction of the displayed table.

## Tests and results

The automated tests use Flask's test client. In the normal case, a mocked Nuclei process writes a JSONL finding; the test checks that the results page exposes a download link and that downloading it returns the exact JSONL bytes as an attachment with the expected media type. In the failure case, malformed and unknown scan IDs return HTTP 404. The full unit suite passed: **11 tests, 0 failures**. The real-scanner integration smoke test also passed all three checks: missing headers were detected on a loopback test server, a server with the headers produced no findings, and an unauthorized external target was blocked. The logs are in `evidence/tests.log`.

The suite can be run from the project directory on Windows after setting up the environment:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For the browser demonstration, Nuclei v3.11.1 was invoked through `NUCLEI_BIN`. The local practice site returned HTTP 200 and the live scan produced four informational missing-header findings. The browser's JSONL download returned HTTP 200 and matched the saved 14,426-byte output. Submitting `https://example.com/` to the Flask form returned HTTP 400 before Nuclei ran. These results and the JSONL file are saved in `evidence/`.

## Difficulty resolved and evidence

One setup difficulty was that the practice page lives in `practice-site/`, while the original README command served the project root. I updated the documented server command to serve `practice-site/` directly, so the practice website appears at `http://127.0.0.1:8000`. During final evidence capture, the default ports were already occupied; I used loopback-only ports 18080 (practice site) and 18081 (Flask) and restricted `ALLOWED_ORIGINS` to the local practice origin.

Nuclei was not available as a `PATH` command, so the final run set `NUCLEI_BIN` to the installed executable's explicit path. This allowed the local scan to run without changing or bypassing Windows application-control settings. The JSONL download also needed to be restricted to files produced by this application; using a generated scan ID and rejecting other ID formats resolved that without exposing a general file-serving route.

The organized evidence files are:

- `evidence/01-practice-site.png` — local practice page.
- `evidence/02-scanner-before.png` — scanner form before the scan.
- `evidence/03-scan-results.png` — live findings and JSONL download link.
- `evidence/04-validation-error.png` — unauthorized-target validation error.
- `evidence/scan-results.jsonl` — raw output from the local practice scan.
- `evidence/tests.log` and `evidence/runtime-verification.txt` — sanitized test and service checks.

The runtime log records both local services returning HTTP 200. Only loopback practice targets were scanned.
