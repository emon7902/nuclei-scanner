# Nuclei Scanner Assessment Report

**Configured GitHub remote (`origin`):** https://github.com/emon7902/nuclei-scanner

## Architecture

This project is a local Flask front end for a narrowly scoped Nuclei scan. The user opens the browser interface and submits a target URL. Flask validates that the URL is an HTTP(S) origin in the configured allowlist (`ALLOWED_ORIGINS`); by default, only the local practice site on `127.0.0.1:8000` and `localhost:8000` are allowed. Invalid or unauthorized targets are rejected before Nuclei is started.

For an authorized target, Flask starts the Nuclei command-line program with the bundled `http-missing-security-headers.yaml` template. The template checks whether four common response headers are present. Nuclei writes JSON Lines (JSONL) output to a uniquely named file under `results/`. Flask parses each non-empty JSONL line and renders the findings in the browser. A successful scan with no matches is shown separately from a scanner failure; no matches are not presented as proof that a site is secure.

## Limitation and improvement

Before this change, JSONL was saved on disk but the browser provided no way to retrieve the raw output. I added a **Download JSONL results** link after a successful scan when an output file exists. The link uses the randomly generated scan ID, and the download route accepts only a 32-character lowercase hexadecimal ID before serving a file from the results directory. This avoids accepting an arbitrary file path from the browser. The downloaded file is the original Nuclei JSONL output, not a reconstruction from the rendered table.

## Tests

The project tests use Flask's test client. The successful download test substitutes a controlled Nuclei process result that writes a JSONL finding, checks that the results page exposes a download link, and verifies the returned attachment's content and media type. The failure test checks that malformed and unknown scan IDs receive HTTP 404 responses. Existing tests also cover target allowlisting, scanner errors, timeouts, JSONL parsing, and empty results.

Run the suite from the project directory on Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

All 11 unit tests passed. The pre-existing `venv` in this workspace could not start because its configuration points to a missing base Python executable. I ran the tests with the available Python 3.14 interpreter and the dependencies already present in that environment; a fresh setup should follow the `.venv` instructions in the README.

## Difficulty resolved and verification note

The download endpoint needed to serve the exact file produced by a scan without turning the feature into a general file-serving route. Using a generated UUID and rejecting IDs outside the expected format keeps the route tied to scan output. The automated test suite can verify this behavior without contacting any external host.

The Nuclei executable present in this Windows environment was blocked by Application Control, so a real Nuclei scan and the `tests/integration_smoke.py` live-scanner check could not be verified here. The unit tests validate the Flask/Nuclei boundary with a mocked process; they do not prove that the local executable can launch. Before presenting live-scan screenshots, use an official Nuclei release approved by the computer's administrator, start the practice server and Flask app, then run the scan against `http://127.0.0.1:8000`.
