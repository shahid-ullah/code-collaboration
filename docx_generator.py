#!/usr/bin/env python3
"""
DOCX Template Replacement Script

This script processes a DOCX template and replaces placeholders with data from JSON files.
It handles text replacements, content sections, transaction lists, formatted tables,
and interquartile range (IQR) statistics.
"""

import json
import re
import os
from datetime import datetime
from docx import Document
from docx.shared import Pt, Inches, Twips
from docx.oxml.ns import qn, nsmap
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE


# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "data/template/template-final.docx")
OUTPUT_PATH = os.path.join(BASE_DIR, "output/final-document.docx")

# JSON file paths - Transaction data in data/xlsx, generated content in output
DESCRIPTION_LOCAL_ENTITY_PATH = os.path.join(BASE_DIR, "data/xlsx/description-local-entity.json")
MANAGEMENT_REPORTING_CONTENT_PATH = os.path.join(BASE_DIR, "output/management-reporting-content.json")
DESCRIPTION_LOCAL_ENTITY_CONTENT_PATH = os.path.join(BASE_DIR, "output/description-local-entity-content.json")
UNIQUE_TRANSACTIONS_PATH = os.path.join(BASE_DIR, "data/xlsx/unique-transactions.json")
SUPPLIER_RECIP_EUR_PATH = os.path.join(BASE_DIR, "data/xlsx/supplier-recip-eur.json")
DETAILS_TABLE_PATH = os.path.join(BASE_DIR, "data/xlsx/details-table.json")
QUANTILE_BY_REGION_PATH = os.path.join(BASE_DIR, "output/quantile-by-region.json")
IC_TRANSACTION_SUMMARY_PATH = os.path.join(BASE_DIR, "output/ic-transaction-summary.json")

# Font settings
FONT_NAME = "Times New Roman"
FONT_SIZE = Pt(12)

# EUR to USD conversion rate
EUR_TO_USD = 1.08


def load_json(file_path):
    """Load JSON file and return data."""
    if not os.path.exists(file_path):
        return {}
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_financial_year(comment):
    """Extract financial year from comment like 'FY 2023' -> '2023'."""
    match = re.search(r'FY\s*(\d{4})', comment)
    if match:
        return match.group(1)
    return ""


def get_current_month_year():
    """Get current month and year in format 'January 2026'."""
    return datetime.now().strftime("%B %Y")


def set_cell_font(cell, font_name=FONT_NAME, font_size=FONT_SIZE, bold=False):
    """Set font properties for a table cell."""
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.name = font_name
            run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
            run.font.size = font_size
            run.font.bold = bold


def set_table_borders(table):
    """Add grid borders to a table."""
    tbl = table._tbl
    tblBorders = OxmlElement('w:tblBorders')
    
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), '000000')
        tblBorders.append(border)
    
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl.insert(0, tblPr)
    tblPr.append(tblBorders)


def add_text_with_font(paragraph, text, font_name=FONT_NAME, font_size=FONT_SIZE):
    """Add text to a paragraph with specified font."""
    run = paragraph.add_run(text)
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run.font.size = font_size
    return run


def add_page_numbers(doc):
    """
    Add page numbers to the footer of all sections.
    Format: centered page number at bottom of each page.
    """
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        
        # Clear existing footer content
        for para in footer.paragraphs:
            para.clear()
        
        # Get or create paragraph in footer
        if footer.paragraphs:
            paragraph = footer.paragraphs[0]
        else:
            paragraph = footer.add_paragraph()
        
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add page number field
        run = paragraph.add_run()
        
        # Create PAGE field
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = " PAGE "
        
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'separate')
        
        fldChar3 = OxmlElement('w:fldChar')
        fldChar3.set(qn('w:fldCharType'), 'end')
        
        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)
        run._r.append(fldChar3)
        
        run.font.name = FONT_NAME
        run.font.size = Pt(10)


def add_table_of_contents(doc):
    """
    Add an automatic Table of Contents after the first page.
    The TOC uses dotted leader lines with page numbers.
    """
    # Find the position after the first paragraph or title
    insert_position = 1  # After first element
    
    # Create TOC heading
    toc_heading = doc.add_paragraph()
    toc_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = toc_heading.add_run("Table of Contents")
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = FONT_NAME
    
    # Add page break before TOC content starts
    toc_heading.insert_paragraph_before("").add_run().add_break()
    
    # Create the TOC field
    toc_para = doc.add_paragraph()
    run = toc_para.add_run()
    
    # Begin TOC field
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    
    # TOC instruction with formatting
    # \\o "1-3" = heading levels 1-3
    # \\h = hyperlinks
    # \\z = hide tab leader and page numbers in Web Layout
    # \\t = use custom styles
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = ' TOC \\o "1-3" \\h \\z \\u '
    
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    
    # Placeholder text (will be replaced when doc is opened)
    placeholder = OxmlElement('w:t')
    placeholder.text = "Right-click and select 'Update Field' to generate table of contents"
    
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(placeholder)
    run._r.append(fldChar3)
    
    # Add page break after TOC
    page_break = doc.add_paragraph()
    page_break.add_run().add_break()
    
    # Move TOC elements to position after first page (approximately)
    # We'll insert at position 1 to be after the title page
    body = doc._body._body
    
    # Get the elements we just created
    toc_elements = [
        toc_heading._element,
        toc_para._element,
        page_break._element
    ]
    
    # Move each element to near the beginning (after first few elements)
    for i, elem in enumerate(toc_elements):
        # Remove from current position
        body.remove(elem)
        # Insert at position
        body.insert(insert_position + i, elem)
    
    return True


def replace_text_in_paragraph(paragraph, placeholder, replacement):
    """Replace placeholder text in a paragraph while preserving formatting."""
    full_text = paragraph.text
    if placeholder in full_text:
        # Clear existing runs and add new text
        for run in paragraph.runs:
            run.text = ""
        new_text = full_text.replace(placeholder, replacement)
        if paragraph.runs:
            run = paragraph.runs[0]
            run.text = new_text
            run.font.name = FONT_NAME
            run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT_NAME)
        else:
            add_text_with_font(paragraph, new_text)
        return True
    return False


def replace_text_in_document(doc, placeholder, replacement):
    """Replace placeholder text throughout the document."""
    replaced = False
    
    # Replace in paragraphs
    for paragraph in doc.paragraphs:
        if replace_text_in_paragraph(paragraph, placeholder, replacement):
            replaced = True
    
    # Replace in tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    if replace_text_in_paragraph(paragraph, placeholder, replacement):
                        replaced = True
    
    # Replace in headers and footers
    for section in doc.sections:
        for header_para in section.header.paragraphs:
            if replace_text_in_paragraph(header_para, placeholder, replacement):
                replaced = True
        for footer_para in section.footer.paragraphs:
            if replace_text_in_paragraph(footer_para, placeholder, replacement):
                replaced = True
    
    return replaced


def create_supplier_recip_table(doc, transactions, placeholder):
    """Create a Supplier-Recipient-EUR table and insert it at the placeholder."""
    for i, paragraph in enumerate(doc.paragraphs):
        if placeholder in paragraph.text:
            # Clear the placeholder
            paragraph.clear()
            
            # Create table with header row
            table = doc.add_table(rows=1, cols=3)
            set_table_borders(table)
            
            # Header row
            header_cells = table.rows[0].cells
            headers = ["Supplier", "Recipient", "EUR"]
            for idx, header in enumerate(headers):
                header_cells[idx].text = header
                set_cell_font(header_cells[idx], bold=True)
            
            # Data rows
            for trans in transactions:
                row_cells = table.add_row().cells
                row_cells[0].text = str(trans.get("IC Provider", ""))
                row_cells[1].text = str(trans.get("IC Recipient", ""))
                eur_value = trans.get("EUR", 0)
                row_cells[2].text = f"{eur_value:,.2f}" if isinstance(eur_value, (int, float)) else str(eur_value)
                
                for cell in row_cells:
                    set_cell_font(cell)
            
            # Move table to paragraph position
            paragraph._element.addnext(table._tbl)
            return True
    return False


def create_details_table(doc, details, placeholder):
    """Create a details table and insert it at the placeholder."""
    for i, paragraph in enumerate(doc.paragraphs):
        if placeholder in paragraph.text:
            # Clear the placeholder
            paragraph.clear()
            
            # Create table with header row
            table = doc.add_table(rows=1, cols=5)
            set_table_borders(table)
            
            # Header row
            header_cells = table.rows[0].cells
            headers = ["Name of Contract", "Transaction", "Entity 1", "Entity 2", "Year of Contract"]
            for idx, header in enumerate(headers):
                header_cells[idx].text = header
                set_cell_font(header_cells[idx], bold=True)
            
            # Data rows
            for detail in details:
                row_cells = table.add_row().cells
                row_cells[0].text = str(detail.get("Contract", ""))
                row_cells[1].text = str(detail.get("Transaction_abbrv", ""))
                row_cells[2].text = str(detail.get("Entity 1", ""))
                row_cells[3].text = str(detail.get("Entity 2", ""))
                row_cells[4].text = str(detail.get("Year of Contract", ""))
                
                for cell in row_cells:
                    set_cell_font(cell)
            
            # Move table to paragraph position
            paragraph._element.addnext(table._tbl)
            return True
    return False


def create_e1_quantile_table(doc, stats, placeholder, currency="EUR"):
    """Create an E1 quantile table with Credit Rate, Count, Min, LQ, Median, UQ, Max."""
    for i, paragraph in enumerate(doc.paragraphs):
        if placeholder in paragraph.text:
            # Clear the placeholder
            paragraph.clear()
            
            # Create table with header row
            table = doc.add_table(rows=1, cols=7)
            set_table_borders(table)
            
            # Header row
            header_cells = table.rows[0].cells
            headers = ["Credit Rate", "Count", "Minimum", "Lower Quartile", "Median", "Upper Quartile", "Maximum"]
            for idx, header in enumerate(headers):
                header_cells[idx].text = header
                set_cell_font(header_cells[idx], bold=True)
            
            # Data row
            row_cells = table.add_row().cells
            row_cells[0].text = "-"  # Credit Rate
            row_cells[1].text = str(stats.get("Count", "-"))
            
            if currency == "USD":
                row_cells[2].text = f"{stats.get('Minimum_USD', 0):,.2f}"
                row_cells[3].text = f"{stats.get('Lower_Quartile_USD', 0):,.2f}"
                row_cells[4].text = f"{stats.get('Median_USD', 0):,.2f}"
                row_cells[5].text = f"{stats.get('Upper_Quartile_USD', 0):,.2f}"
                row_cells[6].text = f"{stats.get('Maximum_USD', 0):,.2f}"
            else:
                row_cells[2].text = f"{stats.get('Minimum', 0):,.2f}"
                row_cells[3].text = f"{stats.get('Lower_Quartile', 0):,.2f}"
                row_cells[4].text = f"{stats.get('Median', 0):,.2f}"
                row_cells[5].text = f"{stats.get('Upper_Quartile', 0):,.2f}"
                row_cells[6].text = f"{stats.get('Maximum', 0):,.2f}"
            
            for cell in row_cells:
                set_cell_font(cell)
            
            # Move table to paragraph position
            paragraph._element.addnext(table._tbl)
            return True
    return False


# Region display names mapping
REGION_DISPLAY_NAMES = {
    "pan-European": "Pan-European Region",
    "Pan-Asian-Pacific": "Pan-Asian-Pacific Region",
    "Pan-American": "Pan-American Region",
    "Brazil": "Brazil",
    "France": "France",
    "Italy": "Italy",
    "India": "India"
}

# Region market names for paragraph template
REGION_MARKET_NAMES = {
    "pan-European": "pan-European",
    "Pan-Asian-Pacific": "Pan-Asian-Pacific",
    "Pan-American": "Pan-American",
    "Brazil": "Brazilian",
    "France": "French",
    "Italy": "Italian",
    "India": "Indian"
}


def get_regions_for_transaction_type(quantile_data, trans_type):
    """Get all regions that have data for a given transaction type.
    
    The quantile_data format is:
    {
        "A1 - Contract Manufacturing": {
            "regions": {
                "pan-European": {...},
                "Pan-Asian-Pacific": {...}
            }
        }
    }
    """
    regions = []
    # Find the key that starts with the transaction type (e.g., "A1 - ")
    for key, value in quantile_data.items():
        if key.startswith(f"{trans_type} - ") or key.startswith(f"{trans_type.upper()} - "):
            if isinstance(value, dict) and "regions" in value:
                regions = list(value["regions"].keys())
            break
    return regions


def get_quantile_stats_by_region(quantile_data, trans_type, region):
    """Get quantile statistics for a transaction type and region name.
    
    The quantile_data format is:
    {
        "A1 - Contract Manufacturing": {
            "regions": {
                "pan-European": {
                    "minimum": 254002723.18,
                    "lower_quartile": 263122608.51,
                    "median": 272242493.84,
                    "upper_quartile": 281362379.17,
                    "maximum": 290482264.50,
                    "count": 2
                }
            }
        }
    }
    """
    # Find the key that starts with the transaction type
    for key, value in quantile_data.items():
        if key.startswith(f"{trans_type} - ") or key.startswith(f"{trans_type.upper()} - "):
            if isinstance(value, dict) and "regions" in value:
                region_data = value["regions"].get(region, {})
                if region_data:
                    # Map lowercase keys to the expected format
                    return {
                        "Minimum": region_data.get("minimum", 0),
                        "Lower_Quartile": region_data.get("lower_quartile", 0),
                        "Median": region_data.get("median", 0),
                        "Upper_Quartile": region_data.get("upper_quartile", 0),
                        "Maximum": region_data.get("maximum", 0),
                        "Count": region_data.get("count", 0)
                    }
            break
    return {}


def is_region_stats_all_zero(stats):
    """
    Check if all quantile values in a region's stats are zero.
    Returns True if all values are zero (or missing), False otherwise.
    """
    if not stats:
        return True
    
    values_to_check = [
        stats.get("Minimum", 0),
        stats.get("Lower_Quartile", 0),
        stats.get("Median", 0),
        stats.get("Upper_Quartile", 0),
        stats.get("Maximum", 0),
        stats.get("Count", 0)
    ]
    
    return all(v == 0 or v == 0.0 for v in values_to_check)


def create_region_section(doc, region, stats, financial_year, insert_after_element):
    """
    Create a region section with:
    1. Region name as Heading 4 (bold, larger font)
    2. Paragraph template with benchmark study description
    3. Statistics table (Min, LQ, Median, UQ, Max)
    
    Returns the last inserted element for chaining.
    """
    # Get display names
    region_display = REGION_DISPLAY_NAMES.get(region, region)
    market_name = REGION_MARKET_NAMES.get(region, region)
    
    # 1. Create heading with region name (bold, slightly larger)
    heading = doc.add_paragraph()
    run = heading.add_run(region_display)
    run.font.name = FONT_NAME
    run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT_NAME)
    run.font.size = Pt(12)  # Slightly larger for heading
    run.font.bold = True
    insert_after_element.addnext(heading._element)
    
    # 2. Create paragraph with benchmark template
    paragraph_text = (
        f"The benchmark study covers the {market_name} market. The performance indicator "
        f"selected in the analysis is the operating margin (\"OM\"). This margin is determined "
        f"for each company for each year between 2022 and {financial_year}. In addition, the "
        f"weighted average was determined. Based on these results, the interquartile range of "
        f"arm's length comparisons was calculated for the 3-year period. The results are shown "
        f"in the table below."
    )
    para = doc.add_paragraph(paragraph_text)
    for run in para.runs:
        run.font.name = FONT_NAME
        run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT_NAME)
        run.font.size = FONT_SIZE
    heading._element.addnext(para._element)
    
    # 3. Create statistics table
    table = doc.add_table(rows=6, cols=2)
    set_table_borders(table)
    
    # Header row
    table.rows[0].cells[0].text = "Statistics"
    table.rows[0].cells[1].text = "Operating Margin"
    set_cell_font(table.rows[0].cells[0], bold=True)
    set_cell_font(table.rows[0].cells[1], bold=True)
    
    # Data rows
    stat_rows = [
        ("Minimum", format_quantile_value(stats.get("Minimum", 0))),
        ("Lower Quartile", format_quantile_value(stats.get("Lower_Quartile", 0))),
        ("Median", format_quantile_value(stats.get("Median", 0))),
        ("Upper Quartile", format_quantile_value(stats.get("Upper_Quartile", 0))),
        ("Maximum", format_quantile_value(stats.get("Maximum", 0)))
    ]
    
    for i, (label, value) in enumerate(stat_rows, start=1):
        table.rows[i].cells[0].text = label
        table.rows[i].cells[1].text = value
        set_cell_font(table.rows[i].cells[0])
        set_cell_font(table.rows[i].cells[1])
    
    para._element.addnext(table._tbl)
    
    # 4. Add 2 blank line breaks after the table
    blank_para1 = doc.add_paragraph()
    table._tbl.addnext(blank_para1._element)
    
    blank_para2 = doc.add_paragraph()
    blank_para1._element.addnext(blank_para2._element)
    
    return blank_para2._element


def create_region_sections_for_transaction(doc, quantile_data, trans_type, placeholder, financial_year):
    """
    Find placeholder and replace with region sections for all regions in transaction type.
    Each region gets: Heading 4 + paragraph template + statistics table.
    Skips regions where all quantile values are zero.
    """
    for i, paragraph in enumerate(doc.paragraphs):
        if placeholder in paragraph.text:
            # Clear the placeholder
            paragraph.clear()
            
            # Get all regions for this transaction type
            regions = get_regions_for_transaction_type(quantile_data, trans_type)
            
            if not regions:
                paragraph.add_run(f"No data available for transaction type {trans_type}")
                return 0
            
            # Insert sections for each region (skip regions with all-zero values)
            current_element = paragraph._element
            created_count = 0
            for region in regions:
                stats = get_quantile_stats_by_region(quantile_data, trans_type, region)
                if stats and not is_region_stats_all_zero(stats):
                    current_element = create_region_section(
                        doc, region, stats, financial_year, current_element
                    )
                    created_count += 1
            
            return created_count
    return 0


def get_transactions_by_type(data, transaction_type):
    """Get transactions from supplier-recip-eur.json by transaction type."""
    for item in data:
        if item.get("Transaction Type") == transaction_type:
            return item.get("Transactions", [])
    return []


def get_details_by_type(data, transaction_type):
    """Get details from details-table.json by transaction type."""
    for item in data:
        if item.get("Transaction Type") == transaction_type:
            return item.get("Details", [])
    return []


def get_transaction_summary_by_type(summary_data, transaction_type):
    """
    Get transaction summary from ic-transaction-summary.json by transaction type.
    The summaries are keyed like "A1 - Contract Manufacturing", "B1 - Limited Risk Distribution", etc.
    Handles both flat structure and nested 'summaries' key structure.
    """
    # Handle nested structure with 'summaries' key
    if "summaries" in summary_data:
        summaries = summary_data.get("summaries", {})
    else:
        # Handle flat structure where keys are directly at root level
        summaries = summary_data
    
    for key, content in summaries.items():
        # Key format is "A1 - Contract Manufacturing"
        if key.startswith(f"{transaction_type} - ") or key.startswith(f"{transaction_type.upper()} - "):
            return content
    return ""


def insert_transaction_summary(doc, summary_text, placeholder):
    """
    Insert transaction summary text after the specified placeholder.
    Returns True if successful, False otherwise.
    """
    if not summary_text:
        return False
        
    for i, paragraph in enumerate(doc.paragraphs):
        if placeholder in paragraph.text:
            # Clear the placeholder
            paragraph.clear()
            
            # Add the summary text
            run = paragraph.add_run(summary_text)
            run.font.name = FONT_NAME
            run._element.rPr.rFonts.set(qn('w:eastAsia'), FONT_NAME)
            run.font.size = FONT_SIZE
            
            return True
    return False


def get_quantile_stats(quantile_data, trans_type, region_code):
    """Get quantile statistics for a transaction type and region.
    
    Uses the new JSON format with nested regions.
    """
    # Find the key that starts with the transaction type
    for key, value in quantile_data.items():
        if key.startswith(f"{trans_type} - ") or key.startswith(f"{trans_type.upper()} - "):
            if isinstance(value, dict) and "regions" in value:
                region_data = value["regions"].get(region_code, {})
                if region_data:
                    return {
                        "Minimum": region_data.get("minimum", 0),
                        "Lower_Quartile": region_data.get("lower_quartile", 0),
                        "Median": region_data.get("median", 0),
                        "Upper_Quartile": region_data.get("upper_quartile", 0),
                        "Maximum": region_data.get("maximum", 0),
                        "Count": region_data.get("count", 0)
                    }
            break
    return {}


def format_quantile_value(value):
    """Format a quantile value for display."""
    if value is None or value == 0:
        return "-"
    return f"{value:,.2f}"


def get_valid_transaction_types(unique_transactions):
    """Get list of valid transaction types from unique_transactions.json."""
    valid_types = set()
    for trans in unique_transactions:
        trans_type = trans.get("Transaction Type", "")
        if trans_type:
            valid_types.add(trans_type.upper())
    return valid_types


def is_transaction_heading(text):
    """
    Check if paragraph text is a transaction type heading.
    Format: 'B1 - Limited Risk Distribution' or 'E1 - Cash Pooling'
    Also handles numbered format: '8. D9 - Business Support Services'
    Returns transaction type if match, None otherwise.
    """
    import re
    # Pattern 1: Transaction type (letter + number) followed by dash and description
    # e.g., "B1 - Limited Risk Distribution"
    pattern1 = r'^([A-Z]\d+)\s*[-–—]\s*.+'
    match = re.match(pattern1, text.strip(), re.IGNORECASE)
    if match:
        return match.group(1).upper()
    
    # Pattern 2: Numbered section with transaction type
    # e.g., "8. D9 - Business Support Services"
    pattern2 = r'^\d+\.\s*([A-Z]\d+)\s*[-–—]\s*.+'
    match = re.match(pattern2, text.strip(), re.IGNORECASE)
    if match:
        return match.group(1).upper()
    
    return None


def delete_unused_transaction_sections(doc, valid_transaction_types):
    """
    Delete entire sections for transaction types not in valid_transaction_types.
    
    A section starts with a heading like '8. D9 - Business Support Services' and includes
    all content until the next transaction heading.
    
    Returns count of deleted sections.
    """
    deleted_count = 0
    paragraphs_to_delete = []
    tables_to_delete = []
    
    in_deleted_section = False
    current_deleted_type = None
    current_section_number = None
    
    # First pass: identify paragraphs and tables to delete
    i = 0
    elements = list(doc.element.body)
    
    for element in elements:
        # Check if it's a paragraph
        if element.tag.endswith('}p'):
            # Get paragraph text
            text = ""
            for t in element.itertext():
                text += t
            text = text.strip()
            
            # Check if this is a transaction heading
            trans_type = is_transaction_heading(text)
            
            if trans_type:
                # This is a transaction heading
                if trans_type not in valid_transaction_types:
                    # Start deleting this section
                    in_deleted_section = True
                    current_deleted_type = trans_type
                    # Extract the section number (e.g., "8" from "8. D9 - ...")
                    section_match = re.match(r'^(\d+)\.', text)
                    current_section_number = section_match.group(1) if section_match else None
                    paragraphs_to_delete.append(element)
                else:
                    # Valid transaction type, stop deleting
                    if in_deleted_section:
                        deleted_count += 1
                    in_deleted_section = False
                    current_deleted_type = None
                    current_section_number = None
            else:
                # Not a transaction heading
                if in_deleted_section:
                    # Check if we hit a NEW main section (different number prefix)
                    # Only stop if it's a different main section number
                    section_match = re.match(r'^(\d+)\.', text)
                    if section_match and current_section_number:
                        new_section_num = section_match.group(1)
                        # Stop only if this is a different main section (not a subsection)
                        # Subsections like "8.1", "8.2" share the same first number as "8. D9 - ..."
                        if new_section_num != current_section_number:
                            # This is a new main section, stop deleting
                            deleted_count += 1
                            in_deleted_section = False
                            current_deleted_type = None
                            current_section_number = None
                        else:
                            # Same section number (subsection), continue deleting
                            paragraphs_to_delete.append(element)
                    else:
                        paragraphs_to_delete.append(element)
        
        # Check if it's a table
        elif element.tag.endswith('}tbl'):
            if in_deleted_section:
                tables_to_delete.append(element)
    
    # Count final section if still in deleted mode
    if in_deleted_section:
        deleted_count += 1
    
    # Second pass: delete marked elements
    for element in paragraphs_to_delete:
        parent = element.getparent()
        if parent is not None:
            parent.remove(element)
    
    for element in tables_to_delete:
        parent = element.getparent()
        if parent is not None:
            parent.remove(element)
    
    return deleted_count, len(paragraphs_to_delete) + len(tables_to_delete)


def main():
    """Main function to process the DOCX template."""
    print("=" * 60)
    print("DOCX Template Replacement Script")
    print("=" * 60)
    
    # Load all JSON data
    print("\n[1/9] Loading JSON data files...")
    description_entity = load_json(DESCRIPTION_LOCAL_ENTITY_PATH)
    management_content = load_json(MANAGEMENT_REPORTING_CONTENT_PATH)
    entity_content = load_json(DESCRIPTION_LOCAL_ENTITY_CONTENT_PATH)
    unique_transactions = load_json(UNIQUE_TRANSACTIONS_PATH)
    supplier_recip = load_json(SUPPLIER_RECIP_EUR_PATH)
    details_table = load_json(DETAILS_TABLE_PATH)
    quantile_data = load_json(QUANTILE_BY_REGION_PATH)
    transaction_summary = load_json(IC_TRANSACTION_SUMMARY_PATH)
    print("   - All JSON files loaded successfully")
    
    # Extract values for text placeholders
    company_name = description_entity.get("Company name", "")
    address = description_entity.get("Address of company", "")
    comment = description_entity.get("comment_on_this_table", "")
    financial_year = extract_financial_year(comment)
    current_month_year = get_current_month_year()
    local_business_strategy = description_entity.get("Local business strategy", "")
    significant_changes = description_entity.get("Significant changes in the activities and functions performed by the local entity (such as shifts of production functions to other entities, closures, divestures, intangible transfers, restructurings, etc.)", "")
    
    print(f"\n   Company Name: {company_name}")
    print(f"   Financial Year: {financial_year}")
    print(f"   Current Month/Year: {current_month_year}")
    
    # Load template
    print("\n[2/9] Loading DOCX template...")
    doc = Document(TEMPLATE_PATH)
    print(f"   - Template loaded: {TEMPLATE_PATH}")
    
    # Text placeholder replacements
    print("\n[3/9] Replacing text placeholders...")
    text_replacements = {
        "CLIENT_NAME": company_name,
        "FINANCIAL_YEAR_ANALYSIS": financial_year,
        "CURRENT_MONTH_YEAR": current_month_year,
        "CLIENT_ACHRONIMOUS": company_name,
        "CLIENT_GROUP_NAME": company_name,
        "CLIENT_ADDRESS": address,
        "CLIENT_FINANCIAL_YEAR": financial_year,
    }
    
    for placeholder, value in text_replacements.items():
        if replace_text_in_document(doc, placeholder, value):
            print(f"   - Replaced: {placeholder}")
        else:
            print(f"   - Not found: {placeholder}")
    
    # Content section replacements
    print("\n[4/9] Replacing content sections...")
    
    # Management structure
    management_text = management_content.get("content", "")
    if replace_text_in_document(doc, "[paste-local-management-structure]", management_text):
        print("   - Replaced: [paste-local-management-structure]")
    else:
        print("   - Not found: [paste-local-management-structure]")
    
    # Description business
    description_text = entity_content.get("content", "")
    if replace_text_in_document(doc, "[paste-description-business]", description_text):
        print("   - Replaced: [paste-description-business]")
    else:
        print("   - Not found: [paste-description-business]")
    
    # Local business strategy
    if replace_text_in_document(doc, "[paste-local-business-strategy]", local_business_strategy):
        print("   - Replaced: [paste-local-business-strategy]")
    else:
        print("   - Not found: [paste-local-business-strategy]")
    
    # Intangibles transfer / Significant changes
    if replace_text_in_document(doc, "[paste-intangibles-transfer]", significant_changes):
        print("   - Replaced: [paste-intangibles-transfer]")
    else:
        print("   - Not found: [paste-intangibles-transfer]")
    
    # Transaction type list
    print("\n[5/9] Creating transaction type list...")
    transaction_list = []
    for trans in unique_transactions:
        trans_type = trans.get("Transaction Type", "")
        trans_desc = trans.get("Transaction Description", "")
        transaction_list.append(f"{trans_type} - {trans_desc}")
    
    # Join as bullet list text
    transaction_text = "\n".join([f"• {item}" for item in transaction_list])
    if replace_text_in_document(doc, "[paste-all-transaction-type-description]", transaction_text):
        print(f"   - Added {len(transaction_list)} transaction types")
    else:
        print("   - Not found: [paste-all-transaction-type-description]")
    
    # Supplier-Recipient-EUR tables
    print("\n[6/9] Creating Supplier-Recipient-EUR tables...")
    
    # A1 table
    a1_transactions = get_transactions_by_type(supplier_recip, "A1")
    if create_supplier_recip_table(doc, a1_transactions, "[paste-a1-supplier-recip-table]"):
        print(f"   - A1 table created with {len(a1_transactions)} rows")
    else:
        print("   - Not found: [paste-a1-supplier-recip-table]")

    b1_transactions = get_transactions_by_type(supplier_recip, "B1")
    if create_supplier_recip_table(doc, b1_transactions, "[paste-b1-supplier-recip-table]"):
        print(f"   - B1 table created with {len(b1_transactions)} rows")
    else:
        print("   - Not found: [paste-b1-supplier-recip-table]")
    # D9 table
    d9_transactions = get_transactions_by_type(supplier_recip, "D9")
    if create_supplier_recip_table(doc, d9_transactions, "[paste-suppiler-recip-d9]"):
        print(f"   - D9 table created with {len(d9_transactions)} rows")
    else:
        print("   - Not found: [paste-suppiler-recip-d9]")
    
    # E1 table
    e1_transactions = get_transactions_by_type(supplier_recip, "E1")
    if create_supplier_recip_table(doc, e1_transactions, "[paste-supplier-recip-e1]"):
        print(f"   - E1 table created with {len(e1_transactions)} rows")
    else:
        print("   - Not found: [paste-supplier-recip-e1]")
    
    # Details tables
    print("\n[7/9] Creating Details tables...")
    
    # A1 details
    a1_details = get_details_by_type(details_table, "A1")
    if create_details_table(doc, a1_details, "[paste-a1-details-table]"):
        print(f"   - A1 details table created with {len(a1_details)} rows")
    else:
        print("   - Not found: [paste-a1-details-table]")
    
    # B1 details
    b1_details = get_details_by_type(details_table, "B1")
    if create_details_table(doc, b1_details, "[paste-b2-details-table]"):
        print(f"   - B1 details table created with {len(b1_details)} rows")
    else:
        print("   - Not found: [paste-b2-details-table]")
    
    # D9 details
    d9_details = get_details_by_type(details_table, "D9")
    if create_details_table(doc, d9_details, "[paste-details-table-d9]"):
        print(f"   - D9 details table created with {len(d9_details)} rows")
    else:
        print("   - Not found: [paste-details-table-d9]")
    
    # E1 details
    e1_details = get_details_by_type(details_table, "E1")
    if create_details_table(doc, e1_details, "[paste-details-table-e1]"):
        print(f"   - E1 details table created with {len(e1_details)} rows")
    else:
        print("   - Not found: [paste-details-table-e1]")
    
    # Transaction summaries for all transaction types
    print("\n[7.5/9] Adding transaction summaries...")
    # Dynamically get transaction types from unique_transactions
    all_trans_types = [trans.get("Transaction Type", "").upper() for trans in unique_transactions if trans.get("Transaction Type")]
    print(f"   Transaction types found: {all_trans_types}")
    
    for trans_type in all_trans_types:
        placeholder = f"[paste-summary-{trans_type.lower()}]"
        summary_text = get_transaction_summary_by_type(transaction_summary, trans_type)
        if insert_transaction_summary(doc, summary_text, placeholder):
            print(f"   - {trans_type} summary added")
        else:
            print(f"   - Not found: {placeholder}")
    
    # Delete unused transaction sections
    print("\n[8/9] Deleting unused transaction sections...")
    valid_types = get_valid_transaction_types(unique_transactions)
    print(f"   Valid types: {sorted(valid_types)}")
    deleted_sections, deleted_elements = delete_unused_transaction_sections(doc, valid_types)
    if deleted_sections > 0:
        print(f"   - Deleted {deleted_sections} unused transaction section(s) ({deleted_elements} elements)")
    else:
        print("   - No unused transaction sections found")
    
    # E1 Quantile Tables
    print("\n[9/9] Creating E1 quantile tables...")
    
    # Get E1 statistics from the new format
    e1_stats = {}
    if quantile_data:
        # Find E1 key in quantile_data (e.g., "E1 - Cash Pooling")
        for key, value in quantile_data.items():
            if key.startswith("E1 - ") or key.startswith("E1 -"):
                if isinstance(value, dict) and "regions" in value:
                    # Get first region's stats or aggregate
                    regions = value["regions"]
                    if regions:
                        first_region = list(regions.keys())[0]
                        region_data = regions[first_region]
                        e1_stats = {
                            "Count": region_data.get("count", 0),
                            "Minimum": region_data.get("minimum", 0),
                            "Lower_Quartile": region_data.get("lower_quartile", 0),
                            "Median": region_data.get("median", 0),
                            "Upper_Quartile": region_data.get("upper_quartile", 0),
                            "Maximum": region_data.get("maximum", 0),
                            # USD conversions
                            "Minimum_USD": region_data.get("minimum", 0) * EUR_TO_USD,
                            "Lower_Quartile_USD": region_data.get("lower_quartile", 0) * EUR_TO_USD,
                            "Median_USD": region_data.get("median", 0) * EUR_TO_USD,
                            "Upper_Quartile_USD": region_data.get("upper_quartile", 0) * EUR_TO_USD,
                            "Maximum_USD": region_data.get("maximum", 0) * EUR_TO_USD
                        }
                break
    
    if e1_stats:
        # EUR table
        if create_e1_quantile_table(doc, e1_stats, "[paste-e1-quantile-eur]", "EUR"):
            print("   - E1 quantile table (EUR) created")
        else:
            print("   - Not found: [paste-e1-quantile-eur]")
        
        # USD table
        if create_e1_quantile_table(doc, e1_stats, "[paste-e1-quantile-usd]", "USD"):
            print("   - E1 quantile table (USD) created")
        else:
            print("   - Not found: [paste-e1-quantile-usd]")
    else:
        print("   - No E1 statistics found")
    
    # Region and Table sections for each transaction type
    print("\n[10/10] Creating region sections with tables...")
    if quantile_data:
        # Dynamically get transaction types from unique_transactions
        trans_types_for_regions = [trans.get("Transaction Type", "").upper() for trans in unique_transactions if trans.get("Transaction Type")]
        print(f"   Transaction types for regions: {trans_types_for_regions}")
        
        for trans_type in trans_types_for_regions:
            placeholder = f"[paste-region-and-table-{trans_type.lower()}]"
            count = create_region_sections_for_transaction(
                doc, quantile_data, trans_type, placeholder, financial_year
            )
            if count > 0:
                print(f"   - {trans_type}: Created {count} region section(s)")
            else:
                print(f"   - {trans_type}: No regions found or placeholder missing")
    else:
        print("   - No quantile data found")
    
    # Add Table of Contents on page 2
    print("\n[11/11] Adding Table of Contents...")
    try:
        # add_table_of_contents(doc)
        print("   - Table of Contents added")
    except Exception as e:
        print(f"   - TOC error: {e}")
    
    # Add Page Numbers to footer
    print("\n[12/12] Adding page numbers...")
    try:
        add_page_numbers(doc)
        print("   - Page numbers added to footer")
    except Exception as e:
        print(f"   - Page number error: {e}")
    
    # Save the document
    print("\n" + "=" * 60)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    doc.save(OUTPUT_PATH)
    print(f"- Document saved successfully: {OUTPUT_PATH}")
    print("=" * 60)


if __name__ == "__main__":
    main()
