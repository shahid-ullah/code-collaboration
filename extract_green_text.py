from docx import Document


def extract_green_highlighted_advanced(docx_path):
    """
    Extract green highlighted text using XML parsing for more accurate color detection.
    """
    doc = Document(docx_path)
    green_texts = []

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
                    # Green color values in Word
                    if color in ["green", "brightGreen"]:
                        if run.text.strip():
                            green_texts.append(run.text)

    return green_texts


# Usage
file_path = "template.docx"
results = extract_green_highlighted_advanced(file_path)
for text in results:
    print(text)
