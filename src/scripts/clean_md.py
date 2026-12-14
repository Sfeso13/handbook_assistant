import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.config import HANDBOOK_CLEAN_MD, HANDBOOK_MD


def normalize_headers(md: str) -> str:
    out = []

    for raw_line in md.splitlines():
        line = raw_line.rstrip()

        header = re.match(r'^(#+)\s+(.*)', line)

        if header:
            hashes, title = header.groups()

            # Numeric main section
            if re.match(r'\*\*\d+\.\s+|\d+\.\s+', title):
                out.append(f"## {title}")

            # Alphabetic subsection
            elif re.match(r'\*\*[a-zA-Z]\.\s+|[a-zA-Z]\.\s+', title):
                out.append(f"### {title}")

            else:
                out.append(line)

        else:
            # Non-header numeric lines
            if re.match(r'^\d+\.\s+', line):
                out.append(f"## {line}")
            elif re.match(r'^[a-zA-Z]\.\s+', line):
                out.append(f"### {line}")
            else:
                out.append(line)

    return "\n".join(out)


def clean_markdown(text: str) -> str:
    # Remove extracted page-number images
    text = re.sub(
        r'\n*!?\[\]\(_page_\d+_Picture_\d+\.jpeg\)\n*',
        '\n',
        text
    )
    # Collapse excessive newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Normalize spacing
    text = text.strip() + "\n"

    # Normalize headers
    return normalize_headers(text)


def clean_file(input_path=HANDBOOK_MD, output_path=HANDBOOK_CLEAN_MD):
    input_path = Path(input_path)
    output_path = Path(output_path)
    text = input_path.read_text(encoding="utf-8")
    cleaned = clean_markdown(text)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(cleaned, encoding="utf-8")
    return output_path


def main():
    output = clean_file()
    print(f"Cleaned markdown written to {output}")


if __name__ == "__main__":
    main()
