"""CLI entry point. Run: python -m cli --jd <url-or-text> --resume <path-or-text>"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

from core.orchestrator import run_batch, run_pipeline


def _read(arg: str) -> str:
    p = Path(arg)
    if p.exists() and p.is_file() and p.suffix.lower() in {".txt", ".md"}:
        return p.read_text(encoding="utf-8")
    return arg


async def _amain() -> int:
    parser = argparse.ArgumentParser(description="Multi-Agent Job Application Engine")
    parser.add_argument("--jd", help="JD URL, text, or path to .txt/.md")
    parser.add_argument("--resume", required=True, help="Resume path (pdf/docx/txt) or text")
    parser.add_argument("--batch", help="Path to file with one JD URL per line")
    parser.add_argument("--max-concurrent", type=int, default=3)
    parser.add_argument("--output", "-o", help="Write JSON output to file (default: stdout)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    if args.batch:
        jds = [ln.strip() for ln in Path(args.batch).read_text().splitlines() if ln.strip()]
        results = await run_batch(jds, args.resume, max_concurrent=args.max_concurrent)
        out = [r.model_dump() for r in results]
    elif args.jd:
        pkg = await run_pipeline(_read(args.jd), args.resume)
        out = pkg.model_dump()
    else:
        parser.error("Provide --jd or --batch")
        return 2

    text = json.dumps(out, indent=2, ensure_ascii=False, default=str)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(text)
    return 0


def main() -> int:
    return asyncio.run(_amain())


if __name__ == "__main__":
    sys.exit(main())
