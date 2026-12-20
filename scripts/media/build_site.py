"""Build the static Syndrome website (landing page + live leaderboard) into web/.

    python scripts/media/build_site.py [--reports runs/validator/reports] [--out web]

Deploy with:  cd web && vercel deploy --prod
The site is plain HTML with no external assets, so any static host works.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from syndrome.reporting.leaderboard import load_reports, render  # noqa: E402
from syndrome.reporting.site import LEADERBOARD_CSS, _built, footer, head, landing, nav, not_found  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", type=Path, default=ROOT / "runs" / "validator" / "reports")
    ap.add_argument("--out", type=Path, default=ROOT / "web")
    args = ap.parse_args()
    reports = load_reports(args.reports) if args.reports.exists() else []
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    demo = ROOT / "docs" / "demo"
    video = demo / "syndrome-demo.mp4"
    for asset, name in ((video, "syndrome-demo.mp4"), (demo / "poster.jpg", "poster.jpg"), (demo / "og.png", "og.png")):
        if asset.exists():
            shutil.copyfile(asset, out / name)
    (out / "index.html").write_text(landing(reports, video.exists()))
    board = render(reports,
                   page_head=head("Syndrome leaderboard", "Live Syndrome leaderboard: decoders scored against correlated "
                                  "PyMatching on fresh Stim simulations under hidden noise drift.", "/leaderboard"),
                   header=nav("leaderboard"), footer=footer(_built()), extra_css=LEADERBOARD_CSS)
    (out / "leaderboard.html").write_text(board)
    (out / "404.html").write_text(not_found())
    fonts = ROOT / "docs" / "site" / "fonts"
    (out / "fonts").mkdir(exist_ok=True)
    for f in fonts.glob("*.woff2"):
        shutil.copyfile(f, out / "fonts" / f.name)
    (out / "vercel.json").write_text(json.dumps({"cleanUrls": True, "headers": [
        {"source": "/fonts/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
        {"source": "/(.*)", "headers": [{"key": "X-Content-Type-Options", "value": "nosniff"},
                                        {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"}]}]}, indent=2))
    (out / ".vercelignore").write_text(".env*\n.gitignore\n")
    print(f"site written to {out} ({len(reports)} epochs)")


if __name__ == "__main__":
    main()
