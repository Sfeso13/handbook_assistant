import argparse
import sys

from scripts.chunker import chunk_markdown
from scripts.config import (
    HANDBOOK_CHUNKED,
    HANDBOOK_CLEAN_MD,
    HANDBOOK_MD,
    HANDBOOK_PDF,
    PROCESSED_DATA_DIR,
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Build the handbook knowledge base (chunks + embeddings)."
    )
    parser.add_argument(
        "--from-pdf",
        action="store_true",
        help=(
            "Run the full ingestion pipeline from data/raw/handbook.pdf "
            "(requires requirements-ingest.txt)."
        ),
    )
    parser.add_argument(
        "--skip-embed",
        action="store_true",
        help="Only chunk the markdown; do not rebuild the embedding index.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.from_pdf:
        if not HANDBOOK_PDF.exists():
            print(f"PDF not found at {HANDBOOK_PDF}", file=sys.stderr)
            return 1

        print("####### STARTED PDF CONVERSION #######")
        # Imported lazily: the ingestion dependencies are optional at runtime.
        from scripts.pdf_to_md import pdf_to_markdown

        pdf_to_markdown(HANDBOOK_PDF, PROCESSED_DATA_DIR)
        print("####### FINISHED PDF CONVERSION #######")

        print("####### STARTED CLEANING #######")
        from scripts.clean_md import clean_file

        clean_file(HANDBOOK_MD, HANDBOOK_CLEAN_MD)
        print("####### FINISHED CLEANING #######")

    if not HANDBOOK_CLEAN_MD.exists():
        print(
            f"Cleaned markdown not found at {HANDBOOK_CLEAN_MD}. "
            "Run 'python3 src/prep_data.py --from-pdf' to generate it from the PDF.",
            file=sys.stderr,
        )
        return 1

    print("####### STARTED CHUNKING #######")
    chunks = chunk_markdown(HANDBOOK_CLEAN_MD, HANDBOOK_CHUNKED)
    print(f"Created {len(chunks)} chunks -> {HANDBOOK_CHUNKED}")
    print("####### FINISHED CHUNKING #######")

    if not args.skip_embed:
        from scripts.embedding import embed

        print("####### STARTED EMBEDDING #######")
        embed(chunks)
        print("####### FINISHED EMBEDDING #######")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
