"""Build the static Syndrome website (landing page + live leaderboard) into web/.

    python scripts/media/build_site.py [--reports runs/validator/reports] [--out web]

Deploy with:  cd web && vercel deploy --prod
The site is plain HTML with no external assets, so any static host works.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from syndrome.reporting.leaderboard import load_reports, render  # noqa: E402
from syndrome.reporting.site import landing  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", type=Path, default=ROOT / "runs" / "validator" / "reports")
    ap.add_argument("--out", type=Path, default=ROOT / "web")
    args = ap.parse_args()
    reports = load_reports(args.reports) if args.reports.exists() else []
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    video = ROOT / "docs" / "demo" / "syndrome-demo.mp4"
    if video.exists():
        shutil.copyfile(video, out / "syndrome-demo.mp4")
    (out / "index.html").write_text(landing(reports, video.exists()))
    board = render(reports).replace(
        "<main>", "<main><p style='margin:0 0 16px'><a href='/' style='color:var(--acc)'>← Syndrome home</a></p>", 1)
    (out / "leaderboard.html").write_text(board)
    (out / "vercel.json").write_text('{\n  "cleanUrls": true\n}\n')
    (out / ".vercelignore").write_text(".env*\n.gitignore\n")
    print(f"site written to {out} ({len(reports)} epochs)")


if __name__ == "__main__":
    main()
