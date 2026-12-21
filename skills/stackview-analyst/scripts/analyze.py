"""Run the shared offline analysis against this user's local activity ledger."""
import sys
from pathlib import Path

if __name__ == "__main__":
    scripts = Path(__file__).resolve().parents[2] / "review-with-jury" / "scripts"
    if not (scripts / "analyst.py").is_file():
        sys.exit("Install review-with-jury from the same Stackview checkout alongside this skill.")
    sys.path.insert(0, str(scripts))
    from analyst import main
    main()
