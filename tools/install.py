"""Install skills from the release tree without downloads, subprocesses or overwrites."""
import argparse
import shutil
import sys
from pathlib import Path

NAME = "review-with-jury"
SOURCE = Path(__file__).resolve().parents[1] / "skills" / NAME
FILES = (
    "references/analyst.js", "references/analyst.css", "scripts/analyst.py",
    "references/uPlot.iife.min.js", "references/uPlot.min.css", "references/uPlot.LICENSE", "references/allowances.js",
    "scripts/connections.py", "scripts/verification.py", "scripts/activity.py", "scripts/onboarding.py", "references/onboarding.md", "SKILL.md", "LICENSE", "agents/openai.yaml", "references/assignments.md",
    "references/demo.csv", "references/evaluation.md", "references/routing.md",
    "references/scorecard.html", "scripts/billing.py", "scripts/meters.py", "scripts/clients.py", "scripts/playbook.py", "scripts/capabilities.py", "scripts/jury.py",
    "scripts/report.py", "scripts/scorecard.py", "scripts/settings.py", "scripts/telemetry.py", "scripts/judgments.py",
    "references/benchmark.md", "references/rates.html", "references/stackview.svg", "scripts/rates.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("codex", "antigravity", "claude"), default="codex")
    parser.add_argument("--directory", type=Path, help="Override the parent skills folder")
    parser.add_argument("--dry-run", action="store_true", help="Check and print destination only")
    parser.add_argument("--with-router", action="store_true", help="Include the companion route-work skill")
    parser.add_argument("--with-analyst", action="store_true", help="Include Stackview Analyst")
    args = parser.parse_args()
    if args.with_router or not args.dry_run:
        found = [name for name,cmd in (("codex","codex"),("claude","claude"),("antigravity","agy"))
                 if shutil.which(cmd) and Path(shutil.which(cmd)).resolve().parent != Path.cwd().resolve()]
        print("CLI candidates on PATH (access unverified): "+(", ".join(found) or "none"))
    parent = args.directory or Path.home() / (".claude" if args.host == "claude" else ".agents") / "skills"
    packages = [(NAME, FILES)]
    if args.with_router:
        packages.append(("route-work", ("SKILL.md", "LICENSE", "agents/openai.yaml", "scripts/route.py")))
    if args.with_analyst:
        packages.append(("stackview-analyst", ("SKILL.md", "LICENSE", "agents/openai.yaml", "scripts/analyze.py")))
    for name, files in packages:
        install(parent, name, files, True, args.dry_run)
    if not args.dry_run:
        for name, files in packages:
            install(parent, name, files, False, True)


def install(parent, name, files, dry, verbose):
    source = SOURCE.parent / name
    dest = parent.expanduser().resolve() / name
    for path in files:
        src = source / path
        if not src.is_file() or src.resolve() != src:
            sys.exit(f"Missing or linked source file: {path}")
    if dest.is_symlink():
        sys.exit("Refusing to follow an existing destination link.")
    if dest.exists():
        if all((dest / p).is_file() and (dest / p).resolve() == dest / p and
               (dest / p).read_bytes() == (source / p).read_bytes() for p in files):
            if verbose: print(f"Already installed at {dest}")
            return
        sys.exit(f"A different copy exists at {dest}. Preserve or move it before upgrading.")
    if dry:
        if verbose: print(f"Would install {len(files)} files at {dest}")
        return
    dest.mkdir(mode=0o700, parents=True)
    for path in files:
        target = dest / path
        target.parent.mkdir(exist_ok=True)
        with (source / path).open("rb") as src, target.open("xb") as out:
            shutil.copyfileobj(src, out)
    print(f"Installed {name} at {dest}")


if __name__ == "__main__":
    main()
