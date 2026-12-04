"""Build dist/smart-campus-checker.html: one file with the checker and the T1-T8 test run.

Email attachment filters often block .js files, so the web app is also shipped
as a single HTML file. Scripts are inline and allowed by CSP sha256 hashes.
"""

import base64
import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
WEB = ROOT / "web"
OUT = ROOT / "dist" / "smart-campus-checker.html"


def sha256(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode() + "'"


def main():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    tests_html = (WEB / "tests.html").read_text(encoding="utf-8")
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    contract = (ROOT / "shared" / "contract.json").read_text(encoding="utf-8").strip()
    scripts = [(WEB / name).read_text(encoding="utf-8") for name in ("rules.js", "app.js", "tests.js")]

    body = re.search(r"<body>(.*)</body>", index, re.S).group(1)
    body = re.sub(r"\s*<script src=\"[^\"]+\"></script>", "", body)
    body = body.replace('<p class="links"><a href="tests.html">Run the shared test cases T1-T8</a></p>',
                        '<p class="links"><a href="#tests">Shared test cases T1-T8 (below)</a></p>')

    tests_card = re.search(r"<section class=\"card\">(.*?)</section>", tests_html, re.S).group(1)
    tests_card = tests_card.replace('<p class="links"><a href="index.html">Back to the checker</a></p>', "")
    tests_section = (
        '\n  <main class="layout layout--single">\n'
        '    <section class="card" id="tests">\n'
        '      <h2>Shared test cases T1-T8 (code-based)</h2>\n'
        '      <p class="help">Inputs come from the embedded contract. Observed values are produced by the rule code in this file.</p>'
        + tests_card + "</section>\n  </main>\n"
    )

    style_hash = sha256(css)
    script_hashes = " ".join(sha256(s) for s in scripts)
    csp = (f"default-src 'none'; script-src {script_hashes}; style-src {style_hash}; "
           "img-src 'none'; base-uri 'none'; form-action 'none'")

    page = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<meta http-equiv=\"Content-Security-Policy\" content=\"{csp}\">\n"
        "<title>Room Availability Checker</title>\n"
        f"<style>{css}</style>\n</head>\n<body>{body}{tests_section}"
        f"<script type=\"application/json\" id=\"contract-data\">{contract}</script>\n"
        + "".join(f"<script>{s}</script>\n" for s in scripts)
        + "</body>\n</html>\n"
    )
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("written", OUT, len(page), "bytes")


if __name__ == "__main__":
    main()
