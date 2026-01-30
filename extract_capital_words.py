import re

from docx import Document


def find_capital_words_with_underscore(docx_path):
    """
    Find all words in ALL_CAPS_WITH_UNDERSCORES format in a Word document.

    Args:
        docx_path: Path to the .docx file

    Returns:
        List of unique matches found
    """
    # Load the document
    doc = Document(docx_path)

    # Pattern to match words in ALL_CAPS with underscores
    # Matches words like: CONSTANT_NAME, MAX_VALUE, etc.
    pattern = r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b"

    matches = []

    # Search in all paragraphs
    for paragraph in doc.paragraphs:
        found = re.findall(pattern, paragraph.text)
        matches.extend(found)

    # Search in tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                found = re.findall(pattern, cell.text)
                matches.extend(found)

    # Return unique matches
    return list(set(matches))


# Example usage
if __name__ == "__main__":
    file_path = "template.docx"
    results = find_capital_words_with_underscore(file_path)

    print(f"Found {len(results)} unique capital words with underscores:")
    for word in sorted(results):
        print(f"  - {word}")
