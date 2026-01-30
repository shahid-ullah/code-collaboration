from docx import Document
from docx.enum.text import WD_COLOR_INDEX


def extract_yellow_highlighted_text(docx_path):
    """
    Extract all text with yellow highlighting from a Word document.

    Args:
        docx_path: Path to the .docx file

    Returns:
        List of text strings that have yellow highlighting
    """
    doc = Document(docx_path)
    yellow_texts = []

    # Process paragraphs
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            # Check if the run has yellow highlighting
            if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                if run.text.strip():  # Only add non-empty text
                    yellow_texts.append(run.text)

    # Process tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                            if run.text.strip():
                                yellow_texts.append(run.text)

    return yellow_texts


def extract_yellow_highlighted_blocks(docx_path):
    """
    Extract text blocks with yellow highlighting, preserving context.
    Groups consecutive yellow-highlighted runs into blocks.

    Args:
        docx_path: Path to the .docx file

    Returns:
        List of text blocks (paragraphs/sentences) with yellow highlighting
    """
    doc = Document(docx_path)
    yellow_blocks = []

    # Process paragraphs
    for paragraph in doc.paragraphs:
        block_text = []
        for run in paragraph.runs:
            if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                block_text.append(run.text)

        if block_text:
            yellow_blocks.append("".join(block_text))

    # Process tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    block_text = []
                    for run in paragraph.runs:
                        if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                            block_text.append(run.text)

                    if block_text:
                        yellow_blocks.append("".join(block_text))

    return yellow_blocks


def extract_yellow_highlighted_advanced(docx_path):
    """
    Extract yellow highlighted text using XML parsing for more accurate color detection.
    """
    doc = Document(docx_path)
    yellow_texts = []

    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            # Check highlight color using XML
            if run._element.rPr is not None:
                highlight = run._element.rPr.find(
                    ".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}highlight"
                )
                if highlight is not None:
                    color = highlight.get(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"
                    )
                    # Yellow color value in Word
                    if color == "yellow":
                        if run.text.strip():
                            yellow_texts.append(run.text)

    return yellow_texts


def save_yellow_highlights_to_file(docx_path, output_path):
    """
    Extract yellow highlighted text and save to a text file.
    """
    yellow_blocks = extract_yellow_highlighted_blocks(docx_path)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("Yellow Highlighted Text Blocks\n")
        f.write("=" * 50 + "\n\n")

        for i, block in enumerate(yellow_blocks, 1):
            f.write(f"Block {i}:\n")
            f.write(f"{block}\n\n")
            f.write("-" * 50 + "\n\n")

    print(f"Results saved to {output_path}")


# Example usage
if __name__ == "__main__":
    file_path = "template.docx"

    # Method 1: Get individual highlighted runs
    print("=== Individual Yellow Highlighted Text ===")
    yellow_runs = extract_yellow_highlighted_text(file_path)
    for i, text in enumerate(yellow_runs, 1):
        print(f"{i}. {text}")

    print(f"\nTotal: {len(yellow_runs)} highlighted runs\n")

    # Method 2: Get text blocks (grouped by paragraph)
    print("=== Yellow Highlighted Text Blocks ===")
    yellow_blocks = extract_yellow_highlighted_blocks(file_path)
    for i, block in enumerate(yellow_blocks, 1):
        print(f"{i}. {block}")

    print(f"\nTotal: {len(yellow_blocks)} highlighted blocks\n")

    # Method 3: Save to file
    save_yellow_highlights_to_file(file_path, "yellow_highlights.txt")
