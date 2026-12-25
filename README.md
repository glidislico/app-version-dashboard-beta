# App version dashboard

Checks the latest version of a few apps every day and publishes a small web page.

| File | Job |
|---|---|
| `apps.json` | The list of apps to check |
| `check_versions.py` | Gets the versions and builds the page |
| `send_email.py` | Emails you when an app has a new version |
| `template.html` | How the page looks |
| `data/versions.json` | The last known versions, updated by the workflow |
| `.github/workflows/dashboard.yml` | Runs everything on GitHub |

## Run it on your computer

    python check_versions.py

Then open `_site/index.html`. On a Mac, use `python3`.

## Publish it

1. In **Settings > Pages**, set **Source** to **GitHub Actions**.
2. In the **Actions** tab, open **App version dashboard** and select **Run workflow**.

## Schedule and email

The workflow runs every day at 10:00 Paris time. To get an email when a version changes:

1. Create a [Gmail app password](https://myaccount.google.com/apppasswords). It needs 2-Step Verification.
2. In **Settings > Secrets and variables > Actions**, add two repository secrets:
   `MAIL_ADDRESS` (your Gmail address) and `MAIL_PASSWORD` (the app password).
3. To test it, select **Run workflow** and tick **Send a test email**.

## Add an app

If the app publishes releases on GitHub, add a line to `apps.json`:

    { "name": "PowerShell", "source": "github", "repo": "PowerShell/PowerShell" }

For a JetBrains app, use its product code (`RD` is Rider):

    { "name": "JetBrains Rider", "source": "jetbrains", "code": "RD" }

For anything else, add a small function in `check_versions.py` and list it in `SOURCES`.
