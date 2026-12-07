"""Nuclei teaching scanner. Serve locally; scan only allowed origins."""
import json
import os
import re
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, render_template, request, send_from_directory

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "nuclei-templates" / "http-missing-security-headers.yaml"
RESULTS = ROOT / "results"
DEFAULT_ORIGINS = "http://127.0.0.1:8000,http://localhost:8000"
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096


def origin(value):
    if not value or len(value) > 2048 or any(c.isspace() or c == "\\" for c in value):
        raise ValueError("Use one HTTP(S) URL without spaces or backslashes.")
    try:
        u = urlsplit(value)
        if (u.scheme not in ("http", "https") or not u.hostname
                or u.username is not None or u.password is not None
                or u.fragment or "%" in u.netloc or u.hostname.endswith(".")):
            raise ValueError("Invalid HTTP(S) URL, credentials, or fragment.")
        return u.scheme, u.hostname.lower(), u.port or (443 if u.scheme == "https" else 80)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Invalid HTTP(S) target URL or port.") from exc


def validate_target(target):
    candidate = origin(target)
    allowed = set()
    entries = os.environ.get("ALLOWED_ORIGINS", DEFAULT_ORIGINS)
    for item in entries.split(","):
        item = item.strip()
        if not item:
            continue
        u = urlsplit(item)
        if u.path not in ("", "/") or u.query or u.fragment:
            raise ValueError("ALLOWED_ORIGINS must contain exact origins, not paths.")
        allowed.add(origin(item))
    if candidate not in allowed:
        raise ValueError("Target not authorized. Only scan explicitly allowed laboratory origins.")
    return target


def scan_target(target):
    if not TEMPLATE.is_file():
        raise RuntimeError("Bundled Nuclei template is missing.")
    RESULTS.mkdir(parents=True, exist_ok=True)
    scan_id = uuid.uuid4().hex
    output = RESULTS / ("scan_" + scan_id + ".jsonl")
    cmd = [
        os.environ.get("NUCLEI_BIN", "nuclei"), "-u", target,
        "-t", str(TEMPLATE), "-jsonl", "-o", str(output),
        "-c", "1", "-rl", "1", "-timeout", "10", "-retries", "0",
        "-silent", "-duc", "-ni", "-no-color", "-dr", "-no-stdin",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=45)
    except FileNotFoundError as exc:
        raise RuntimeError("Nuclei not found. Check PATH or NUCLEI_BIN.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Nuclei exceeded the 45-second scan limit.") from exc
    except OSError as exc:
        raise RuntimeError("Cannot start Nuclei: " + str(exc)) from exc

    message = (proc.stderr or "").strip()[:3000]
    if proc.returncode:
        raise RuntimeError("Nuclei failed (exit " + str(proc.returncode) + "): " + message)
    findings = []
    if output.is_file():
        try:
            with output.open(encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        finding = json.loads(line)
                        if not isinstance(finding, dict):
                            raise ValueError("JSONL item is not an object")
                        findings.append(finding)
        except (OSError, ValueError) as exc:
            raise RuntimeError("Invalid Nuclei JSONL output: " + str(exc)) from exc
    return findings, message, scan_id if output.is_file() else None


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/results/<scan_id>.jsonl")
def download_results(scan_id):
    if re.fullmatch(r"[a-f0-9]{32}", scan_id) is None:
        abort(404)
    filename = "scan_" + scan_id + ".jsonl"
    return send_from_directory(
        RESULTS,
        filename,
        mimetype="application/x-ndjson",
        as_attachment=True,
        download_name=filename,
    )


@app.post("/scan")
def scan():
    target = request.form.get("target", "").strip()
    try:
        validate_target(target)
    except ValueError as exc:
        return render_template("index.html", target=target, error=str(exc)), 400
    try:
        findings, stderr, scan_id = scan_target(target)
    except RuntimeError as exc:
        return render_template("index.html", target=target, error=str(exc)), 502
    return render_template("index.html", target=target, findings=findings,
                           stderr=stderr, scan_id=scan_id, completed=True)


if __name__ == "__main__":
    from waitress import serve
    serve(app, host="127.0.0.1", port=int(os.environ.get("PORT", "10000")))
