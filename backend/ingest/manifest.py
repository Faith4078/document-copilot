import argparse
import asyncio
import json
from datetime import date
from pathlib import Path

from google import genai

from app.config import settings
from app.database.db import SessionLocal
from ingest.pipeline import FilingMetadata, ingest_filing

COMPANIES = {
    "AAPL": "Apple Inc.",
    "AMZN": "Amazon.com, Inc.",
    "GOOGL": "Alphabet Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
}


async def ingest_manifest(manifest_path: Path, *, expected_count: int = 25) -> int:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    filings = manifest["filings"]
    if len(filings) != expected_count:
        raise ValueError(f"Expected {expected_count} filings, found {len(filings)}")
    gemini = genai.Client(api_key=settings.gemini_api_key)
    try:
        async with SessionLocal() as session:
            for index, filing in enumerate(filings, start=1):
                ticker = filing["ticker"].upper()
                raw_path = manifest_path.parent / filing["local_path"]
                metadata = FilingMetadata(
                    ticker=ticker,
                    company=COMPANIES[ticker],
                    filing_type=filing["form"],
                    filing_date=date.fromisoformat(filing["filing_date"]),
                    fiscal_year=int((filing.get("report_date") or filing["filing_date"])[:4]),
                    accession_number=filing["accession_number"],
                    source_url=filing["source_url"],
                )
                raw = raw_path.read_text(encoding="utf-8", errors="replace")
                await ingest_filing(session, gemini, raw, metadata)
                print(f"[{index}/{expected_count}] Ingested {ticker} FY{metadata.fiscal_year}")
    finally:
        await gemini.aio.aclose()
    return len(filings)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest the complete SEC pilot manifest into Neon")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--expected-count", type=int, default=25)
    args = parser.parse_args()
    asyncio.run(ingest_manifest(args.manifest, expected_count=args.expected_count))


if __name__ == "__main__":
    main()
