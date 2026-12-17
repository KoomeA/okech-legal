"""Build static assets: compile Tailwind, then collect static files.

Used as the Vercel build command ([tool.vercel.scripts] in pyproject.toml)
and in CI. Run from the project root: `python scripts/build_assets.py`.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    ["manage.py", "tailwind", "build"],
    ["manage.py", "collectstatic", "--noinput"],
]


def main() -> int:
    for step in STEPS:
        print("$ python " + " ".join(step), flush=True)
        result = subprocess.run([sys.executable, *step], cwd=ROOT, check=False)  # noqa: S603 - fixed arguments
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
