# Sharing Dag's Dash

`python3 tools/build_app.py` (after `pip install pyinstaller pygame`) makes a program to
double-click, and a zip of it to send, in `dist/`. It builds for the kind of computer it runs on:

| Run it on | You get | Tried? |
|---|---|---|
| a Mac with Apple silicon | `Dags-Dash-mac-arm64.zip` | yes |
| an Intel Mac | `Dags-Dash-mac-x86_64.zip` | not yet |
| Windows | `Dags-Dash-windows-amd64.zip` | not yet |
| a Raspberry Pi or other Linux | `Dags-Dash-linux-….tar.gz` | not yet |

A Mac app built on Apple silicon doesn't run on an Intel Mac.

## What to tell a friend with a Mac
The app isn't registered with Apple (that takes a paid developer account), so the first time the
Mac says it can't check it:

1. Unzip it, and drag **Dags Dash** to Applications.
2. Double-click it, and close the warning.
3. Open **System Settings → Privacy & Security**, scroll down, and press **Open Anyway**.

After that it opens like any other app. Windows may show a blue "Windows protected your PC" box:
choose **More info → Run anyway**.

Saves live in the player's own account, not in the app, so a newer version keeps their progress.
