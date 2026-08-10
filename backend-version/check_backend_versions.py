#!/usr/bin/env python3
"""
Checks all .app backend domains for their app version via the
hmis.hmis.utilities.utils.get_app_version API endpoint.
Reports any instances with a different version for manual review.
Generates both terminal output and an HTML report.
"""

import argparse
import json
import sys
import time
import concurrent.futures
import urllib.request
import urllib.error
import ssl
import socket
from datetime import datetime, timezone

# Maps .health frontend domain to .app backend domain
DOMAINS = {
    # UAT / Special
    "hmis-uat.tiberbu.health": "hmis-uat.tiberbu.app",
    "mombasa-uat.tiberbu.health": "mombasa-uat.tiberbu.app",
    "training.tiberbu.health": "training.tiberbu.app",
    # Production
    "mombasa.tiberbu.health": "mombasa.tiberbu.app",
    "nairobi.tiberbu.health": "nairobi.tiberbu.app",
    "embu.tiberbu.health": "embu.tiberbu.app",
    "kirinyaga.tiberbu.health": "kirinyaga.tiberbu.app",
    "nandi.tiberbu.health": "nandi.tiberbu.app",
    "elgeyo-marakwet.tiberbu.health": "elgeyo-marakwet.tiberbu.app",
    "migori.tiberbu.health": "migori.tiberbu.app",
    "makueni.tiberbu.health": "makueni.tiberbu.app",
    "samburu.tiberbu.health": "samburu.tiberbu.app",
    "taita-taveta.tiberbu.health": "taita-taveta.tiberbu.app",
    "nyandarua.tiberbu.health": "nyandarua.tiberbu.app",
    "kajiado.tiberbu.health": "kajiado.tiberbu.app",
    "meru.tiberbu.health": "meru.tiberbu.app",
    "kericho.tiberbu.health": "kericho.tiberbu.app",
    "garissa.tiberbu.health": "garissa.tiberbu.app",
    "bungoma.tiberbu.health": "bungoma.tiberbu.app",
    "kakamega.tiberbu.health": "kakamega.tiberbu.app",
    "wajir.tiberbu.health": "wajir.tiberbu.app",
    "tharaka-nithi.tiberbu.health": "tharaka-nithi.tiberbu.app",
    "nakuru.tiberbu.health": "nakuru.tiberbu.app",
    "uasin-gishu.tiberbu.health": "uasin-gishu.tiberbu.app",
    "trans-nzoia.tiberbu.health": "trans-nzoia.tiberbu.app",
    "turkana.tiberbu.health": "turkana.tiberbu.app",
    "bomet.tiberbu.health": "bomet.tiberbu.app",
    "laikipia.tiberbu.health": "laikipia.tiberbu.app",
    "busia.tiberbu.health": "busia.tiberbu.app",
    "lamu.tiberbu.health": "lamu.tiberbu.app",
    "nyeri.tiberbu.health": "nyeri.tiberbu.app",
    "vihiga.tiberbu.health": "vihiga.tiberbu.app",
    "kisumu.tiberbu.health": "kisumu.tiberbu.app",
    "baringo.tiberbu.health": "baringo.tiberbu.app",
    "mandera.tiberbu.health": "mandera.tiberbu.app",
    "tana-river.tiberbu.health": "tana-river.tiberbu.app",
    "nyamira.tiberbu.health": "nyamira.tiberbu.app",
    "narok.tiberbu.health": "narok.tiberbu.app",
    "kiambu.tiberbu.health": "kiambu.tiberbu.app",
    "kitui.tiberbu.health": "kitui.tiberbu.app",
    "kisii.tiberbu.health": "kisii.tiberbu.app",
    "kwale.tiberbu.health": "kwale.tiberbu.app",
    "isiolo.tiberbu.health": "isiolo.tiberbu.app",
    "marsabit.tiberbu.health": "marsabit.tiberbu.app",
    "west-pokot.tiberbu.health": "west-pokot.tiberbu.app",
    "machakos.tiberbu.health": "machakos.tiberbu.app",
    # DR (Disaster Recovery)
    "mombasa-dr.tiberbu.health": "mombasa-dr.tiberbu.app",
    "nairobi-dr.tiberbu.health": "nairobi-dr.tiberbu.app",
    "embu-dr.tiberbu.health": "embu-dr.tiberbu.app",
    "kirinyaga-dr.tiberbu.health": "kirinyaga-dr.tiberbu.app",
    "nandi-dr.tiberbu.health": "nandi-dr.tiberbu.app",
    "elgeyo-marakwet-dr.tiberbu.health": "elgeyo-marakwet-dr.tiberbu.app",
    "migori-dr.tiberbu.health": "migori-dr.tiberbu.app",
    "makueni-dr.tiberbu.health": "makueni-dr.tiberbu.app",
    "samburu-dr.tiberbu.health": "samburu-dr.tiberbu.app",
    "taita-taveta-dr.tiberbu.health": "taita-taveta-dr.tiberbu.app",
    "nyandarua-dr.tiberbu.health": "nyandarua-dr.tiberbu.app",
    "kajiado-dr.tiberbu.health": "kajiado-dr.tiberbu.app",
    "meru-dr.tiberbu.health": "meru-dr.tiberbu.app",
    "kericho-dr.tiberbu.health": "kericho-dr.tiberbu.app",
    "garissa-dr.tiberbu.health": "garissa-dr.tiberbu.app",
    "bungoma-dr.tiberbu.health": "bungoma-dr.tiberbu.app",
    "kakamega-dr.tiberbu.health": "kakamega-dr.tiberbu.app",
    "wajir-dr.tiberbu.health": "wajir-dr.tiberbu.app",
    "tharaka-nithi-dr.tiberbu.health": "tharaka-nithi-dr.tiberbu.app",
    "nakuru-dr.tiberbu.health": "nakuru-dr.tiberbu.app",
    "uasin-gishu-dr.tiberbu.health": "uasin-gishu-dr.tiberbu.app",
    "trans-nzoia-dr.tiberbu.health": "trans-nzoia-dr.tiberbu.app",
    "turkana-dr.tiberbu.health": "turkana-dr.tiberbu.app",
    "bomet-dr.tiberbu.health": "bomet-dr.tiberbu.app",
    "laikipia-dr.tiberbu.health": "laikipia-dr.tiberbu.app",
    "busia-dr.tiberbu.health": "busia-dr.tiberbu.app",
    "lamu-dr.tiberbu.health": "lamu-dr.tiberbu.app",
    "nyeri-dr.tiberbu.health": "nyeri-dr.tiberbu.app",
    "vihiga-dr.tiberbu.health": "vihiga-dr.tiberbu.app",
    "kisumu-dr.tiberbu.health": "kisumu-dr.tiberbu.app",
    "baringo-dr.tiberbu.health": "baringo-dr.tiberbu.app",
    "mandera-dr.tiberbu.health": "mandera-dr.tiberbu.app",
    "tana-river-dr.tiberbu.health": "tana-river-dr.tiberbu.app",
    "nyamira-dr.tiberbu.health": "nyamira-dr.tiberbu.app",
    "narok-dr.tiberbu.health": "narok-dr.tiberbu.app",
    "kiambu-dr.tiberbu.health": "kiambu-dr.tiberbu.app",
    "kitui-dr.tiberbu.health": "kitui-dr.tiberbu.app",
    "kisii-dr.tiberbu.health": "kisii-dr.tiberbu.app",
    "kwale-dr.tiberbu.health": "kwale-dr.tiberbu.app",
    "isiolo-dr.tiberbu.health": "isiolo-dr.tiberbu.app",
    "marsabit-dr.tiberbu.health": "marsabit-dr.tiberbu.app",
    "west-pokot-dr.tiberbu.health": "west-pokot-dr.tiberbu.app",
    "machakos-dr.tiberbu.health": "machakos-dr.tiberbu.app",
    # Private / Careverse
    "hmis-private.tiberbu.health": "hmis-private.tiberbu.app",
    "reliable.careverse.health": "reliable.careverse.app",
}

API_PATH = "/api/method/hmis.hmis.utilities.utils.get_app_version"
DEFAULT_TIMEOUT = 15
DEFAULT_WORKERS = 10
DEFAULT_RETRIES = 3
REPORT_FILE = "backend_version_report.html"
HISTORY_FILE = "backend_version_report_previous.json"


def categorize_error(exception):
    """Categorize an exception into a human-readable error type."""
    error_cls = type(exception).__name__
    error_str = str(exception)

    if isinstance(exception, urllib.error.HTTPError):
        return f"HTTP {exception.code}: {exception.reason}"
    if isinstance(exception, urllib.error.URLError):
        if "timed out" in error_str.lower():
            return "Timeout (transient)"
        if "certificate" in error_str.lower() or "SSL" in error_str:
            return "SSL/TLS Certificate Error"
        if "Name or service not known" in error_str or "getaddrinfo" in error_str:
            return "DNS Resolution Failure"
        if "Connection refused" in error_str:
            return "Connection Refused"
        if "reset" in error_str.lower():
            return "Connection Reset"
        return f"Connection Error: {error_str}"
    if isinstance(exception, socket.timeout):
        return "Timeout (transient)"
    if isinstance(exception, json.JSONDecodeError):
        return "Invalid JSON Response"
    if isinstance(exception, ssl.SSLError):
        return "SSL/TLS Certificate Error"
    return f"{error_cls}: {error_str}"


def check_domain(frontend_domain, backend_domain, timeout=DEFAULT_TIMEOUT, retries=DEFAULT_RETRIES):
    """Call the backend API to get the app version, with retry support."""
    url = f"https://{backend_domain}{API_PATH}"
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            ctx = ssl.create_default_context()
            req = urllib.request.Request(
                url,
                data=b"{}",
                headers={
                    "User-Agent": "VersionChecker/1.0",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            message = data.get("message", {})
            version = message.get("version", "").strip() or "(empty)"
            release_date = message.get("date")
            release_notes_url = message.get("release_notes_url")
            release_notes_pdf_url = message.get("release_notes_pdf_url")

            return {
                "domain": frontend_domain,
                "backend": backend_domain,
                "version": version,
                "release_date": release_date,
                "release_notes_url": release_notes_url,
                "release_notes_pdf_url": release_notes_pdf_url,
                "error": None,
                "error_category": None,
            }
        except Exception as e:
            last_error = e
            if attempt < retries:
                delay = 2 ** (attempt - 1)
                time.sleep(delay)

    return {
        "domain": frontend_domain,
        "backend": backend_domain,
        "version": None,
        "release_date": None,
        "release_notes_url": None,
        "release_notes_pdf_url": None,
        "error": str(last_error),
        "error_category": categorize_error(last_error),
    }


def generate_html_report(matched, mismatched, not_reporting, errors, expected_version, started_at, finished_at):
    """Generate an HTML report file."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    total = len(matched) + len(mismatched) + len(not_reporting) + len(errors)
    duration_seconds = (finished_at - started_at).total_seconds()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tiberbu Backend Version Report</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; color: #333; padding: 2rem; }}
        .container {{ max-width: 1300px; margin: 0 auto; }}
        h1 {{ color: #0270bd; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #666; margin-bottom: 2rem; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
        .card {{ background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .card h3 {{ font-size: 0.85rem; text-transform: uppercase; color: #666; margin-bottom: 0.5rem; }}
        .card .number {{ font-size: 2rem; font-weight: bold; }}
        .card.ok .number {{ color: #22c55e; }}
        .card.mismatch .number {{ color: #f59e0b; }}
        .card.not-reporting .number {{ color: #8b5cf6; }}
        .card.error .number {{ color: #ef4444; }}
        .card.total .number {{ color: #0270bd; }}
        .section {{ background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 1.5rem; }}
        .section h2 {{ margin-bottom: 1rem; font-size: 1.1rem; }}
        .section h2.mismatch {{ color: #f59e0b; }}
        .section h2.not-reporting {{ color: #8b5cf6; }}
        .section h2.error {{ color: #ef4444; }}
        .section h2.ok {{ color: #22c55e; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th {{ text-align: left; padding: 0.75rem; background: #f8fafc; border-bottom: 2px solid #e2e8f0; font-size: 0.8rem; text-transform: uppercase; color: #666; }}
        td {{ padding: 0.75rem; border-bottom: 1px solid #e2e8f0; font-size: 0.9rem; }}
        tr:hover td {{ background: #f8fafc; }}
        .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
        .badge-ok {{ background: #dcfce7; color: #166534; }}
        .badge-mismatch {{ background: #fef3c7; color: #92400e; }}
        .badge-not-reporting {{ background: #ede9fe; color: #5b21b6; }}
        .badge-error {{ background: #fee2e2; color: #991b1b; }}
        .domain-link {{ color: #0270bd; text-decoration: none; }}
        .domain-link:hover {{ text-decoration: underline; }}
        .meta {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; padding: 1rem; background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); flex-wrap: wrap; gap: 0.5rem; }}
        .meta span {{ font-size: 0.85rem; color: #666; }}
        .expected {{ font-weight: 600; color: #0270bd; }}
        .error-category {{ font-size: 0.75rem; color: #999; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Tiberbu Backend Version Report</h1>
        <p class="subtitle">Backend app version check via hmis.hmis.utilities.utils.get_app_version</p>

        <div class="meta">
            <span>Generated: <strong>{now}</strong></span>
            <span>Expected Version: <span class="expected">{expected_version}</span></span>
            <span>Duration: <strong>{duration_seconds:.1f}s</strong></span>
        </div>

        <div class="summary">
            <div class="card total">
                <h3>Total Domains</h3>
                <div class="number">{total}</div>
            </div>
            <div class="card ok">
                <h3>On Version</h3>
                <div class="number">{len(matched)}</div>
            </div>
            <div class="card mismatch">
                <h3>Mismatched</h3>
                <div class="number">{len(mismatched)}</div>
            </div>
            <div class="card not-reporting">
                <h3>Not Reporting</h3>
                <div class="number">{len(not_reporting)}</div>
            </div>
            <div class="card error">
                <h3>Errors</h3>
                <div class="number">{len(errors)}</div>
            </div>
        </div>
"""

    if mismatched:
        html += """        <div class="section">
            <h2 class="mismatch">Version Mismatch (Needs Manual Review)</h2>
            <table>
                <thead>
                    <tr><th>Domain</th><th>Backend</th><th>Version</th><th>Release Date</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in mismatched:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td>{r['version']}</td>
                        <td>{r.get('release_date', '') or ''}</td>
                        <td><span class="badge badge-mismatch">Mismatch</span></td>
                    </tr>
"""
        html += """                </tbody>
            </table>
        </div>
"""

    if not_reporting:
        html += """        <div class="section">
            <h2 class="not-reporting">Not Reporting (Version Not Available)</h2>
            <table>
                <thead>
                    <tr><th>Domain</th><th>Backend</th><th>Version</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in not_reporting:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td><code>{r['version']}</code></td>
                        <td><span class="badge badge-not-reporting">Not Reporting</span></td>
                    </tr>
"""
        html += """                </tbody>
            </table>
        </div>
"""

    if errors:
        html += """        <div class="section">
            <h2 class="error">Errors (Could Not Check)</h2>
            <table>
                <thead>
                    <tr><th>Domain</th><th>Backend</th><th>Error</th><th>Category</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in errors:
            category = r.get("error_category", "Unknown")
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td>{r['error']}</td>
                        <td><span class="error-category">{category}</span></td>
                        <td><span class="badge badge-error">Error</span></td>
                    </tr>
"""
        html += """                </tbody>
            </table>
        </div>
"""

    html += """        <div class="section">
            <h2 class="ok">Domains On Correct Version</h2>
            <table>
                <thead>
                    <tr><th>Domain</th><th>Backend</th><th>Version</th><th>Release Date</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
    for r in matched:
        html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td>{r['version']}</td>
                        <td>{r.get('release_date', '') or ''}</td>
                        <td><span class="badge badge-ok">OK</span></td>
                    </tr>
"""
    html += """                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""

    with open(REPORT_FILE, "w") as f:
        f.write(html)


def save_history(results, expected_version, started_at, finished_at):
    """Save the current results as JSON for diffing in the next run."""
    history = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "expected_version": expected_version,
        "duration_seconds": (finished_at - started_at).total_seconds(),
        "results": {r["domain"]: r for r in results},
    }
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2, default=str)


def load_history():
    """Load previous run results if available."""
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def diff_history(results, previous):
    """Compare current results against previous run and print changes."""
    if not previous or "results" not in previous:
        return

    prev_results = previous["results"]
    prev_ts = previous.get("timestamp", "unknown")

    status_map = {}
    for r in results:
        domain = r["domain"]
        if r["error"]:
            status_map[domain] = "error"
        elif r["version"] is None or r["version"] == "(empty)":
            status_map[domain] = "not_reporting"
        else:
            status_map[domain] = r["version"]

    prev_status_map = {}
    for domain, pr in prev_results.items():
        if pr.get("error"):
            prev_status_map[domain] = "error"
        elif pr.get("version") is None or pr.get("version") == "(empty)":
            prev_status_map[domain] = "not_reporting"
        else:
            prev_status_map[domain] = pr.get("version")

    new_errors = []
    resolved_errors = []
    version_changes = []
    newly_not_reporting = []
    started_reporting = []

    for domain, status in status_map.items():
        prev_status = prev_status_map.get(domain)
        if prev_status is None:
            continue
        if status == "error" and prev_status != "error":
            new_errors.append(domain)
        elif status != "error" and prev_status == "error":
            resolved_errors.append(domain)
        elif status == "not_reporting" and prev_status != "not_reporting" and prev_status != "error":
            newly_not_reporting.append(domain)
        elif status != "not_reporting" and prev_status == "not_reporting" and status != "error":
            started_reporting.append(domain)
        elif status != prev_status and status != "error" and status != "not_reporting" and prev_status not in ("error", "not_reporting"):
            version_changes.append((domain, prev_status, status))

    print(f"\n{'=' * 70}")
    print(f"CHANGES FROM PREVIOUS RUN ({prev_ts})")
    print(f"{'=' * 70}")

    if new_errors:
        print(f"\n  NEW ERRORS ({len(new_errors)}):")
        for d in sorted(new_errors):
            print(f"    - {d}")
    if resolved_errors:
        print(f"\n  RESOLVED ERRORS ({len(resolved_errors)}):")
        for d in sorted(resolved_errors):
            print(f"    - {d}")
    if newly_not_reporting:
        print(f"\n  STOPPED REPORTING ({len(newly_not_reporting)}):")
        for d in sorted(newly_not_reporting):
            print(f"    - {d}")
    if started_reporting:
        print(f"\n  STARTED REPORTING ({len(started_reporting)}):")
        for d in sorted(started_reporting):
            print(f"    - {d}")
    if version_changes:
        print(f"\n  VERSION CHANGED ({len(version_changes)}):")
        for d, old_v, new_v in sorted(version_changes):
            print(f"    - {d}: {old_v} → {new_v}")

    if not any([new_errors, resolved_errors, version_changes, newly_not_reporting, started_reporting]):
        print("\n  No changes detected since previous run.")


def print_terminal_report(matched, mismatched, not_reporting, errors, expected_version, duration_seconds):
    """Print the terminal summary report."""
    print("=" * 70)
    print(f"RESULTS: {len(matched)} OK | {len(mismatched)} MISMATCHED | "
          f"{len(not_reporting)} NOT REPORTING | {len(errors)} ERRORS")
    print(f"Duration: {duration_seconds:.1f}s")
    print("=" * 70)

    if mismatched:
        print(f"\n{'!' * 70}")
        print("VERSION MISMATCH (needs manual review):")
        print(f"{'!' * 70}")
        print(f"  {'Domain':<40} {'Backend':<30} {'Version'}")
        print(f"  {'-' * 40} {'-' * 30} {'-' * 15}")
        for r in mismatched:
            print(f"  {r['domain']:<40} {r['backend']:<30} {r['version']}")

    if not_reporting:
        print(f"\n{'-' * 70}")
        print("NOT REPORTING (version not available from endpoint):")
        print(f"{'-' * 70}")
        for r in not_reporting:
            print(f"  {r['domain']:<40} {r['backend']:<30} version returned: {r['version']}")

    if errors:
        print(f"\n{'-' * 70}")
        print("DOMAINS WITH ERRORS (could not check):")
        print(f"{'-' * 70}")
        for r in errors:
            category = r.get("error_category", "Unknown")
            print(f"  {r['domain']:<40} -> [{category}] {r['error']}")

    if matched:
        print(f"\n{'-' * 70}")
        print(f"DOMAINS ON CORRECT VERSION ({expected_version}):")
        print(f"{'-' * 70}")
        for r in matched:
            print(f"  {r['domain']:<40} {r['backend']:<30} {r['version']}")


def main():
    parser = argparse.ArgumentParser(
        description="Check backend version consistency across Tiberbu HMIS instances."
    )
    parser.add_argument(
        "--expected", "-e",
        help="Explicit expected backend version to compare against (skips auto-detection).",
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Timeout in seconds per request (default: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--workers", "-w",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Number of concurrent workers (default: {DEFAULT_WORKERS}).",
    )
    parser.add_argument(
        "--retries", "-r",
        type=int,
        default=DEFAULT_RETRIES,
        help=f"Number of retry attempts per domain (default: {DEFAULT_RETRIES}).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON to stdout (suppresses terminal report).",
    )
    parser.add_argument(
        "--json-file",
        help="Write JSON results to the specified file path.",
    )
    parser.add_argument(
        "--no-html",
        action="store_true",
        help="Skip generating the HTML report.",
    )
    args = parser.parse_args()

    print(f"Checking {len(DOMAINS)} backend domains via get_app_version API "
          f"(workers={args.workers}, timeout={args.timeout}s, retries={args.retries})...\n")

    started_at = datetime.now(timezone.utc)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(check_domain, frontend, backend, args.timeout, args.retries): frontend
            for frontend, backend in DOMAINS.items()
        }
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    finished_at = datetime.now(timezone.utc)
    duration_seconds = (finished_at - started_at).total_seconds()

    results.sort(key=lambda r: r["domain"])

    # Determine expected version
    if args.expected:
        expected_version = args.expected
        if not args.json:
            print(f"Using explicit expected version: {expected_version}")
    else:
        valid_versions = [
            r["version"]
            for r in results
            if r["version"] and r["version"] != "(empty)" and not r["error"]
        ]
        if not valid_versions:
            print("ERROR: Could not get version from any domain.")
            sys.exit(1)
        expected_version = max(set(valid_versions), key=valid_versions.count)
        if not args.json:
            print(f"Expected version (most common of {len(valid_versions)} reporting): {expected_version}")

    # Categorize results into 4 categories
    matched = []
    mismatched = []
    not_reporting = []
    errors = []

    for r in results:
        if r["error"]:
            errors.append(r)
        elif r["version"] is None or r["version"] == "(empty)" or r["version"].strip() == "":
            not_reporting.append(r)
        elif r["version"] != expected_version:
            mismatched.append(r)
        else:
            matched.append(r)

    # Output
    if args.json:
        output = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "expected_version": expected_version,
            "explicit_expected": bool(args.expected),
            "duration_seconds": duration_seconds,
            "total": len(results),
            "matched": len(matched),
            "mismatched": len(mismatched),
            "not_reporting": len(not_reporting),
            "errors": len(errors),
            "matched_domains": matched,
            "mismatched_domains": mismatched,
            "not_reporting_domains": not_reporting,
            "error_domains": errors,
        }
        print(json.dumps(output, indent=2, default=str))
        if args.json_file:
            with open(args.json_file, "w") as f:
                json.dump(output, f, indent=2, default=str)
    else:
        print_terminal_report(matched, mismatched, not_reporting, errors, expected_version, duration_seconds)

    # Generate HTML report
    if not args.no_html:
        generate_html_report(matched, mismatched, not_reporting, errors, expected_version, started_at, finished_at)
        if not args.json:
            print(f"\nHTML report saved to: {REPORT_FILE}")

    # Diff against previous run
    if not args.json:
        previous = load_history()
        diff_history(results, previous)

    # Save history for next run's diff
    save_history(results, expected_version, started_at, finished_at)

    # Exit with non-zero if issues found
    if mismatched or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()