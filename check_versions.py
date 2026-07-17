#!/usr/bin/env python3
"""
Checks all .health domains for their app version via /version.tag endpoint.
Reports any instances with a different version for manual review.
Generates both terminal output and an HTML report.
"""

import json
import sys
import concurrent.futures
import urllib.request
import ssl
from datetime import datetime, timezone

DOMAINS = [
    # UAT / Special
    "hmis-uat.tiberbu.health",
    "mombasa-uat.tiberbu.health",
    "training.tiberbu.health",
    # Production
    "mombasa.tiberbu.health",
    "nairobi.tiberbu.health",
    "embu.tiberbu.health",
    "kirinyaga.tiberbu.health",
    "nandi.tiberbu.health",
    "elgeyo-marakwet.tiberbu.health",
    "migori.tiberbu.health",
    "makueni.tiberbu.health",
    "samburu.tiberbu.health",
    "taita-taveta.tiberbu.health",
    "nyandarua.tiberbu.health",
    "kajiado.tiberbu.health",
    "meru.tiberbu.health",
    "kericho.tiberbu.health",
    "garissa.tiberbu.health",
    "bungoma.tiberbu.health",
    "kakamega.tiberbu.health",
    "wajir.tiberbu.health",
    "tharaka-nithi.tiberbu.health",
    "nakuru.tiberbu.health",
    "uasin-gishu.tiberbu.health",
    "trans-nzoia.tiberbu.health",
    "turkana.tiberbu.health",
    "bomet.tiberbu.health",
    "laikipia.tiberbu.health",
    "busia.tiberbu.health",
    "lamu.tiberbu.health",
    "nyeri.tiberbu.health",
    "vihiga.tiberbu.health",
    "kisumu.tiberbu.health",
    "baringo.tiberbu.health",
    "mandera.tiberbu.health",
    "tana-river.tiberbu.health",
    "nyamira.tiberbu.health",
    "narok.tiberbu.health",
    "kiambu.tiberbu.health",
    "kitui.tiberbu.health",
    "kisii.tiberbu.health",
    "kwale.tiberbu.health",
    "isiolo.tiberbu.health",
    "marsabit.tiberbu.health",
    "west-pokot.tiberbu.health",
    "machakos.tiberbu.health",
    # DR (Disaster Recovery)
    "mombasa-dr.tiberbu.health",
    "nairobi-dr.tiberbu.health",
    "embu-dr.tiberbu.health",
    "kirinyaga-dr.tiberbu.health",
    "nandi-dr.tiberbu.health",
    "elgeyo-marakwet-dr.tiberbu.health",
    "migori-dr.tiberbu.health",
    "makueni-dr.tiberbu.health",
    "samburu-dr.tiberbu.health",
    "taita-taveta-dr.tiberbu.health",
    "nyandarua-dr.tiberbu.health",
    "kajiado-dr.tiberbu.health",
    "meru-dr.tiberbu.health",
    "kericho-dr.tiberbu.health",
    "garissa-dr.tiberbu.health",
    "bungoma-dr.tiberbu.health",
    "kakamega-dr.tiberbu.health",
    "wajir-dr.tiberbu.health",
    "tharaka-nithi-dr.tiberbu.health",
    "nakuru-dr.tiberbu.health",
    "uasin-gishu-dr.tiberbu.health",
    "trans-nzoia-dr.tiberbu.health",
    "turkana-dr.tiberbu.health",
    "bomet-dr.tiberbu.health",
    "laikipia-dr.tiberbu.health",
    "busia-dr.tiberbu.health",
    "lamu-dr.tiberbu.health",
    "nyeri-dr.tiberbu.health",
    "vihiga-dr.tiberbu.health",
    "kisumu-dr.tiberbu.health",
    "baringo-dr.tiberbu.health",
    "mandera-dr.tiberbu.health",
    "tana-river-dr.tiberbu.health",
    "nyamira-dr.tiberbu.health",
    "narok-dr.tiberbu.health",
    "kiambu-dr.tiberbu.health",
    "kitui-dr.tiberbu.health",
    "kisii-dr.tiberbu.health",
    "kwale-dr.tiberbu.health",
    "isiolo-dr.tiberbu.health",
    "marsabit-dr.tiberbu.health",
    "west-pokot-dr.tiberbu.health",
    "machakos-dr.tiberbu.health",
    # Private / Careverse
    "hmis-private.tiberbu.health",
    "reliable.careverse.health",
]

TIMEOUT = 15
REPORT_FILE = "version_report.html"


def check_domain(domain):
    """Fetch /version.tag from a domain and return version info."""
    url = f"https://{domain}/version.tag"
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "VersionChecker/1.0"})
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        version = data.get("version", "unknown")
        build_date = data.get("buildDate", "unknown")
        branch = data.get("branch", "unknown")
        commit = data.get("commit", "unknown")[:8]

        return {
            "domain": domain,
            "version": version,
            "buildDate": build_date,
            "branch": branch,
            "commit": commit,
            "error": None,
        }
    except Exception as e:
        return {
            "domain": domain,
            "version": None,
            "buildDate": None,
            "branch": None,
            "commit": None,
            "error": str(e),
        }


def generate_html_report(matched, mismatched, errors, expected_version):
    """Generate an HTML report file."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    total = len(matched) + len(mismatched) + len(errors)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tiberbu Version Report</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; color: #333; padding: 2rem; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{ color: #0270bd; margin-bottom: 0.5rem; }}
        .subtitle {{ color: #666; margin-bottom: 2rem; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }}
        .card {{ background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .card h3 {{ font-size: 0.85rem; text-transform: uppercase; color: #666; margin-bottom: 0.5rem; }}
        .card .number {{ font-size: 2rem; font-weight: bold; }}
        .card.ok .number {{ color: #22c55e; }}
        .card.mismatch .number {{ color: #f59e0b; }}
        .card.error .number {{ color: #ef4444; }}
        .card.total .number {{ color: #0270bd; }}
        .section {{ background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 1.5rem; }}
        .section h2 {{ margin-bottom: 1rem; font-size: 1.1rem; }}
        .section h2.mismatch {{ color: #f59e0b; }}
        .section h2.error {{ color: #ef4444; }}
        .section h2.ok {{ color: #22c55e; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th {{ text-align: left; padding: 0.75rem; background: #f8fafc; border-bottom: 2px solid #e2e8f0; font-size: 0.8rem; text-transform: uppercase; color: #666; }}
        td {{ padding: 0.75rem; border-bottom: 1px solid #e2e8f0; font-size: 0.9rem; }}
        tr:hover td {{ background: #f8fafc; }}
        .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
        .badge-ok {{ background: #dcfce7; color: #166534; }}
        .badge-mismatch {{ background: #fef3c7; color: #92400e; }}
        .badge-error {{ background: #fee2e2; color: #991b1b; }}
        .domain-link {{ color: #0270bd; text-decoration: none; }}
        .domain-link:hover {{ text-decoration: underline; }}
        .meta {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; padding: 1rem; background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .meta span {{ font-size: 0.85rem; color: #666; }}
        .expected {{ font-weight: 600; color: #0270bd; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Tiberbu Version Report</h1>
        <p class="subtitle">Automated version consistency check across all instances</p>

        <div class="meta">
            <span>Generated: <strong>{now}</strong></span>
            <span>Expected Version: <span class="expected">{expected_version}</span></span>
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
                    <tr><th>Domain</th><th>Version</th><th>Build Date</th><th>Branch</th><th>Commit</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in mismatched:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['version']}</td>
                        <td>{r['buildDate']}</td>
                        <td>{r['branch']}</td>
                        <td><code>{r['commit']}</code></td>
                        <td><span class="badge badge-mismatch">Mismatch</span></td>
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
                    <tr><th>Domain</th><th>Error</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in errors:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['error']}</td>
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
                    <tr><th>Domain</th><th>Version</th><th>Build Date</th><th>Branch</th><th>Commit</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
    for r in matched:
        html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['version']}</td>
                        <td>{r['buildDate']}</td>
                        <td>{r['branch']}</td>
                        <td><code>{r['commit']}</code></td>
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


def main():
    print(f"Checking {len(DOMAINS)} domains via /version.tag...\n")

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(check_domain, d): d for d in DOMAINS}
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda r: r["domain"])

    # Determine the most common version (expected version)
    versions = [r["version"] for r in results if r["version"]]
    if not versions:
        print("ERROR: Could not reach any domains.")
        sys.exit(1)

    expected_version = max(set(versions), key=versions.count)
    print(f"Expected version (most common): {expected_version}")

    mismatched = []
    errors = []
    matched = []

    for r in results:
        if r["error"]:
            errors.append(r)
        elif r["version"] != expected_version:
            mismatched.append(r)
        else:
            matched.append(r)

    # Terminal output
    print("=" * 70)
    print(f"RESULTS: {len(matched)} OK | {len(mismatched)} MISMATCHED | {len(errors)} ERRORS")
    print("=" * 70)

    if mismatched:
        print(f"\n{'!'*70}")
        print("VERSION MISMATCH (needs manual review):")
        print(f"{'!'*70}")
        print(f"  {'Domain':<40} {'Version':<12} {'Build Date':<22} {'Branch'}")
        print(f"  {'-'*40} {'-'*12} {'-'*22} {'-'*20}")
        for r in mismatched:
            print(f"  {r['domain']:<40} {r['version']:<12} {r['buildDate']:<22} {r['branch']}")

    if errors:
        print(f"\n{'-'*70}")
        print("DOMAINS WITH ERRORS (could not check):")
        print(f"{'-'*70}")
        for r in errors:
            print(f"  {r['domain']:<40} -> {r['error']}")

    if matched:
        print(f"\n{'-'*70}")
        print(f"DOMAINS ON CORRECT VERSION ({expected_version}):")
        print(f"{'-'*70}")
        for r in matched:
            print(f"  {r['domain']:<40} v{r['version']}  {r['buildDate']}")

    # Generate HTML report
    generate_html_report(matched, mismatched, errors, expected_version)
    print(f"\nHTML report saved to: {REPORT_FILE}")

    if mismatched or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
