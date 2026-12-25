"""Find the latest version of each app in apps.json and build a dashboard.

Run it with:  python check_versions.py
It needs Python 3.9 or later and no extra packages.
"""
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "versions.json"   # what we knew last time
SITE = ROOT / "_site"                    # the web page we build
CHANGES = ROOT / "changes.json"          # new versions, for send_email.py


def get_json(url):
    headers = {"User-Agent": "app-version-dashboard"}
    token = os.environ.get("GH_TOKEN")
    # Send the token to GitHub only, never to another site.
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


# Each function returns (version, link to the release page).
def from_chrome(app):
    data = get_json(
        "https://versionhistory.googleapis.com/v1/chrome/platforms/win/channels/stable/versions"
    )
    return data["versions"][0]["version"], "https://chromereleases.googleblog.com/"


def from_firefox(app):
    data = get_json("https://product-details.mozilla.org/1.0/firefox_versions.json")
    version = data["LATEST_FIREFOX_VERSION"]
    return version, f"https://www.mozilla.org/firefox/{version}/releasenotes/"


def from_github(app):
    data = get_json(f"https://api.github.com/repos/{app['repo']}/releases/latest")
    return data["tag_name"].removeprefix("v"), data["html_url"]


def from_jetbrains(app):
    code = app["code"]   # JetBrains product code, for example RD for Rider
    data = get_json(
        f"https://data.services.jetbrains.com/products/releases?code={code}&latest=true&type=release"
    )
    release = data[code][0]
    return release["version"], release.get("notesLink") or "https://www.jetbrains.com/"


SOURCES = {
    "chrome": from_chrome,
    "firefox": from_firefox,
    "github": from_github,
    "jetbrains": from_jetbrains,
}


def check(apps, old):
    """Return the new data and a list of apps that could not be checked."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    new, failed = {}, []
    for app in apps:
        name = app["name"]
        before = old.get(name)
        try:
            version, link = SOURCES[app["source"]](app)
        except Exception as error:
            print(f"FAILED   {name}: {error}")
            failed.append(name)
            if before:
                new[name] = before   # keep the last version we knew
            continue
        if before and before["version"] == version:
            print(f"same     {name} {version}")
            new[name] = before
        else:
            was = before["version"] if before else None
            print(f"CHANGED  {name} {was or '(new)'} -> {version}")
            new[name] = {"version": version, "previous": was, "seen": today, "link": link}
    return new, failed


def build_page(apps, data, failed):
    rows = ""
    for app in apps:
        name = app["name"]
        item = data.get(name)
        if item:
            link = html.escape(item["link"], quote=True)
            version = f'<a href="{link}">{html.escape(item["version"])}</a>'
            previous = html.escape(item["previous"] or "None recorded")
            seen = html.escape(item["seen"])
        else:
            version, previous, seen = "Unknown", "None recorded", "Never"
        note = ' <span class="bad">Check failed</span>' if name in failed else ""
        rows += (
            f"<tr><th>{html.escape(name)}{note}</th><td>{version}</td>"
            f"<td>{previous}</td><td>{seen}</td></tr>\n"
        )
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    SITE.mkdir(exist_ok=True)
    page = template.replace("{{ROWS}}", rows).replace("{{UPDATED}}", now)
    (SITE / "index.html").write_text(page, encoding="utf-8")


def main():
    apps = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))
    old = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    data, failed = check(apps, old)
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    # Apps that were only just added have no old version, so they are not news.
    changes = [
        {"name": name, **item}
        for name, item in data.items()
        if name in old and item["version"] != old[name]["version"]
    ]
    CHANGES.write_text(json.dumps(changes, indent=2) + "\n", encoding="utf-8")
    build_page(apps, data, failed)
    print("Dashboard written to _site/index.html")
    # One broken source is only a warning. If every source fails, stop the workflow.
    if apps and len(failed) == len(apps):
        sys.exit("Every check failed. The dashboard was not updated online.")


if __name__ == "__main__":
    main()
