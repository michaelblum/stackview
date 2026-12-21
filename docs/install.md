# Install Stackview

## For the installing agent

When asked to install Stackview, install both skills for the current user and host unless the user specifies otherwise.

1. Check for Python 3.10+ and identify the host directory in the table below. Check for existing copies before writing. Preserve local changes, settings and history on [upgrade](#upgrade-from-a-previous-version).
2. Download `stackview.zip` and `SHA256SUMS` from the same [latest stable release](https://github.com/michaelblum/stackview/releases/latest). Verify the archive’s SHA-256 digest against its entry before extracting into a temporary directory. Stop if it differs.
3. Place the two skill folders side by side in the host directory. Run the [offline demo and setup checks](#verify-and-open-the-editor) from the installed copy. Report detected providers and missing dependencies.
4. Open `dashboard` in the in-app browser if available. Leave provider usage probes and live assignments for a separate request. Verify skill discovery if possible, and mention if the host needs a new session.

## Analyst preview

The v0.8.2 downloads contain two skills. For the v0.9.0 preview, use a checkout containing `skills/stackview-analyst`. Preserve previous versions on upgrade. Install all three side by side with the commands below.

```sh
python3 tools/install.py --host codex --with-router --with-analyst --dry-run
python3 tools/install.py --host codex --with-router --with-analyst
```

Restart the local dashboard and open [Analyst](analyst.md). A new host session may be needed for skill discovery. Transcript review starts off.

## Manual install

Use Python 3.10 or newer. Choose **one** installation method. If you already have a copy, see [Upgrade](#upgrade-from-a-previous-version) first.

**ZIP installation**

- [Both skills with Stackview](https://github.com/michaelblum/stackview/releases/download/v0.8.2/stackview.zip) includes Review with Jury and Route Work.
- [Review with Jury + Stackview](https://github.com/michaelblum/stackview/releases/download/v0.8.2/review-with-jury.zip) is the standalone reviewer.

Check the download against [SHA256SUMS](https://github.com/michaelblum/stackview/releases/download/v0.8.2/SHA256SUMS) and extract one ZIP into the host directory below. Keep `review-with-jury` and `route-work` side by side. Each directory must directly contain its own `SKILL.md`. Route Work uses the matching reviewer's shared scripts. ZIPs contain the skills and their licenses. The repository installer ships in the source tree.

**Source installation** — From a checkout containing this version, preview the destinations and install. Omit `--with-router` for the standalone reviewer. The installer reports CLI candidates and refuses to overwrite different files.

```sh
python3 tools/install.py --host codex --with-router --dry-run
python3 tools/install.py --host codex --with-router
```

[Repository](https://github.com/michaelblum/stackview) · [Published releases](https://github.com/michaelblum/stackview/releases). [v0.8.2 source](https://github.com/michaelblum/stackview/archive/refs/tags/v0.8.2.zip) includes the installer, tests and documentation.

| Foreman app | Installer flag | Personal skills directory |
| --- | --- | --- |
| Codex | `--host codex` | `~/.agents/skills/` |
| Antigravity | `--host antigravity` | `~/.agents/skills/` |
| Claude Code | `--host claude` | `~/.claude/skills/` |

Codex and Antigravity share the same installation directory. Reload skill discovery or start a fresh conversation. [Try without installing](../PROMPT.md).

## Verify and open the editor

For Codex or Antigravity on macOS or Linux, run these commands from any directory. For Claude Code, replace `.agents` with `.claude`.

```sh
J="$HOME/.agents/skills/review-with-jury/scripts/jury.py"
python3 "$J" demo
python3 "$J" setup
python3 "$J" dashboard --usage
```

For Windows PowerShell, use the equivalent commands.

```powershell
$J = Join-Path $HOME ".agents/skills/review-with-jury/scripts/jury.py"
py -3 $J demo
py -3 $J setup
py -3 $J dashboard --usage
```

The demo uses synthetic data. Inspect the detected paths before using `--usage`, which reads available provider account windows. Omit it for a local history view. The editor opens a private local URL in the default browser. Keep the terminal open and press Ctrl+C to stop. Use `rates --no-browser` to print the URL without opening it. From a source checkout, use `python3 skills/review-with-jury/scripts/jury.py rates`. Open the editor through this command because Python supplies data to the HTML template.

## Upgrade from a previous version

The repository moved from `review-with-jury` to [`michaelblum/stackview`](https://github.com/michaelblum/stackview). The skill names and installation folders remain unchanged. In an existing clone, update the remote with `git remote set-url origin https://github.com/michaelblum/stackview.git`.

Older summaries without a category appear under **Unclassified**. Open a run in **Breakdown** to move it into Real work, Mock trials or Benchmarks. Your receipts stay intact.

Stop any running editor. Move the old `review-with-jury` folder and any matching `route-work` folder outside all skills directories for rollback, then install the new version and repeat the checks above. Keep your existing `~/.config/review-with-jury/` directory in place. The upgrade leaves profiles, playbook notes and private runs alone. Save to a separate `--billing FILE` if you need a profile compatible with an older reader that lacks the new rate fields.

## Try the demo

The demo runs a fictional booking review offline. It uses Python 3.10+ and needs no account or model calls.

From an extracted skill ZIP, run `python3 review-with-jury/scripts/jury.py demo`. From a source checkout, choose either command below.

```sh
python3 skills/review-with-jury/scripts/jury.py demo
python3 skills/review-with-jury/scripts/jury.py demo --format html --out report.html
```

Open `report.html` locally. On Windows, use `py -3` in place of `python3`.
