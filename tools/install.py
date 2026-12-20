"""Install one skill from the release tree without downloads, subprocesses or overwrites."""
import argparse
import shutil
import sys
from pathlib import Path

NAME = "review-with-jury"
SOURCE = Path(__file__).resolve().parents[1] / "skills" / NAME
FILES = (
    "SKILL.md", "LICENSE", "agents/openai.yaml", "references/assignments.md",
    "references/demo.csv", "references/evaluation.md", "references/routing.md",
    "references/scorecard.html", "scripts/billing.py", "scripts/meters.py", "scripts/clients.py", "scripts/playbook.py", "scripts/capabilities.py", "scripts/jury.py",
    "scripts/report.py", "scripts/scorecard.py", "scripts/settings.py", "scripts/telemetry.py", "scripts/judgments.py",
    "references/benchmark.md", "references/rates.html", "scripts/rates.py",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("codex", "antigravity", "claude"), default="codex")
    parser.add_argument("--directory", type=Path, help="Override the parent skills folder")
    parser.add_argument("--dry-run", action="store_true", help="Check and print destination only")
    args = parser.parse_args()
    parent = args.directory or Path.home() / (".claude" if args.host == "claude" else ".agents") / "skills"
    dest = parent.expanduser().resolve() / NAME
    for path in FILES:
        src = SOURCE / path
        if not src.is_file() or src.resolve() != src:
            sys.exit(f"Missing or linked source file: {path}")
    if dest.is_symlink():
        sys.exit("Refusing to follow an existing destination link.")
    if dest.exists():
        if all((dest / p).is_file() and (dest / p).resolve() == dest / p and
               (dest / p).read_bytes() == (SOURCE / p).read_bytes() for p in FILES):
            print(f"Already installed at {dest}")
            return
        sys.exit(f"A different copy exists at {dest}. Preserve or move it before upgrading.")
    if args.dry_run:
        print(f"Would install {len(FILES)} files at {dest}")
        return
    dest.mkdir(mode=0o700, parents=True)
    for path in FILES:
        target = dest / path
        target.parent.mkdir(exist_ok=True)
        with (SOURCE / path).open("rb") as src, target.open("xb") as out:
            shutil.copyfileobj(src, out)
    print(f"Installed {NAME} at {dest}")


if __name__ == "__main__":
    main()
