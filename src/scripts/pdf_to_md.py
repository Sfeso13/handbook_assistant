import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import HANDBOOK_PDF, PROCESSED_DATA_DIR


def pdf_to_markdown(pdf_path=HANDBOOK_PDF, output_dir=PROCESSED_DATA_DIR):
    # Imported lazily so the heavy ingestion dependencies are optional at runtime.
    from marker.converters.pdf import PdfConverter
    from marker.models import create_model_dict
    from marker.output import text_from_rendered

    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    converter = PdfConverter(
        artifact_dict=create_model_dict(),
    )
    rendered = converter(str(pdf_path))

    markdown, metadata, images = text_from_rendered(rendered)

    md_path = output_dir / f"{pdf_path.stem}.md"
    md_path.write_text(markdown, encoding="utf-8")

    images_dir = output_dir / "images"
    images_dir.mkdir(exist_ok=True)

    for name, image in images.items():
        image_path = images_dir / name
        image.save(image_path)

    return md_path


def main():
    md_path = pdf_to_markdown()
    print(f"Converted markdown written to {md_path}")


if __name__ == "__main__":
    main()
