from docx import Document
from docx.enum.text import WD_COLOR_INDEX


def extract_green_highlighted_text(docx_path):
    """
    Extract all text with green highlighting from a Word document.

    Args:
        docx_path: Path to the .docx file

    Returns:
        List of text strings that have green highlighting
    """
    doc = Document(docx_path)
    green_texts = []

    # Process paragraphs
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            # Check if the run has green highlighting
            if (
                run.font.highlight_color == WD_COLOR_INDEX.BRIGHT_GREEN
                or run.font.highlight_color == WD_COLOR_INDEX.GREEN
            ):
                if run.text.strip():  # Only add non-empty text
                    green_texts.append(run.text)

    # Process tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        if (
                            run.font.highlight_color == WD_COLOR_INDEX.BRIGHT_GREEN
                            or run.font.highlight_color == WD_COLOR_INDEX.GREEN
                        ):
                            if run.text.strip():
                                green_texts.append(run.text)

    return green_texts


def extract_green_highlighted_blocks(docx_path):
    """
    Extract text blocks with green highlighting, preserving context.
    Groups consecutive green-highlighted runs into blocks.

    Args:
        docx_path: Path to the .docx file

    Returns:
        List of text blocks (paragraphs/sentences) with green highlighting
    """
    doc = Document(docx_path)
    green_blocks = []

    # Process paragraphs
    for paragraph in doc.paragraphs:
        block_text = []
        for run in paragraph.runs:
            if (
                run.font.highlight_color == WD_COLOR_INDEX.BRIGHT_GREEN
                or run.font.highlight_color == WD_COLOR_INDEX.GREEN
            ):
                block_text.append(run.text)

        if block_text:
            green_blocks.append("".join(block_text))

    # Process tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    block_text = []
                    for run in paragraph.runs:
                        if (
                            run.font.highlight_color == WD_COLOR_INDEX.BRIGHT_GREEN
                            or run.font.highlight_color == WD_COLOR_INDEX.GREEN
                        ):
                            block_text.append(run.text)

                    if block_text:
                        green_blocks.append("".join(block_text))

    return green_blocks


# Example usage
if __name__ == "__main__":
    file_path = "template.docx"

    # Method 1: Get individual highlighted runs
    print("=== Individual Green Highlighted Text ===")
    green_runs = extract_green_highlighted_text(file_path)
    for i, text in enumerate(green_runs, 1):
        print(f"{i}. {text}")

    print(f"\nTotal: {len(green_runs)} highlighted runs\n")

    # Method 2: Get text blocks (grouped by paragraph)
    print("=== Green Highlighted Text Blocks ===")
    green_blocks = extract_green_highlighted_blocks(file_path)
    for i, block in enumerate(green_blocks, 1):
        print(f"{i}. {block}")

    print(f"\nTotal: {len(green_blocks)} highlighted blocks")
