#!/usr/bin/env python3
"""
Checks all .app backend domains for their app version via the
hmis.hmis.utilities.utils.get_app_version API endpoint.
Reports any instances with a different version for manual review.
Generates both terminal output and an HTML report.
"""

import json
import sys
import concurrent.futures
import urllib.request
import ssl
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
TIMEOUT = 15
REPORT_FILE = "backend_version_report.html"


def check_domain(frontend_domain, backend_domain):
    """Call the backend API to get the app version."""
    url = f"https://{backend_domain}{API_PATH}"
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
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        message = data.get("message", {})
        version = message.get("version", "").strip() or "(empty)"
        release_notes_url = message.get("release_notes_url", "")

        return {
            "domain": frontend_domain,
            "backend": backend_domain,
            "version": version,
            "release_notes_url": release_notes_url,
            "error": None,
        }
    except Exception as e:
        return {
            "domain": frontend_domain,
            "backend": backend_domain,
            "version": None,
            "release_notes_url": None,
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
    <title>Tiberbu Backend Version Report</title>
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
        <h1>Tiberbu Backend Version Report</h1>
        <p class="subtitle">Backend app version check via hmis.hmis.utilities.utils.get_app_version</p>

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
                    <tr><th>Domain</th><th>Backend</th><th>Version</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in mismatched:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td>{r['version']}</td>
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
                    <tr><th>Domain</th><th>Backend</th><th>Error</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
        for r in errors:
            html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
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
                    <tr><th>Domain</th><th>Backend</th><th>Version</th><th>Status</th></tr>
                </thead>
                <tbody>
"""
    for r in matched:
        html += f"""                    <tr>
                        <td><a class="domain-link" href="https://{r['domain']}" target="_blank">{r['domain']}</a></td>
                        <td>{r['backend']}</td>
                        <td>{r['version']}</td>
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
    print(f"Checking {len(DOMAINS)} backend domains via get_app_version API...\n")

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {
            executor.submit(check_domain, frontend, backend): frontend
            for frontend, backend in DOMAINS.items()
        }
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda r: r["domain"])

    # Determine the most common version (expected version)
    versions = [r["version"] for r in results if r["version"] and r["version"] != "(empty)"]
    if not versions:
        print("ERROR: Could not get version from any domain.")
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
        print(f"  {'Domain':<40} {'Backend':<30} {'Version'}")
        print(f"  {'-'*40} {'-'*30} {'-'*15}")
        for r in mismatched:
            print(f"  {r['domain']:<40} {r['backend']:<30} {r['version']}")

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
            print(f"  {r['domain']:<40} {r['backend']:<30} {r['version']}")

    # Generate HTML report
    generate_html_report(matched, mismatched, errors, expected_version)
    print(f"\nHTML report saved to: {REPORT_FILE}")

    if mismatched or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
