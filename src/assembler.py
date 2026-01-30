from docx import Document
from docx.shared import RGBColor
from docx.enum.text import WD_COLOR_INDEX
import re

class DocumentAssembler:
    """Agent 3: Assembles final document with deterministic values and AI summaries"""
    
    def __init__(self, template_path):
        self.doc = Document(template_path)

    def populate(self, mappings):
        """
        Replaces placeholders in paragraphs and tables.
        - Green highlighted = deterministic values (preserves green highlight)
        - Blue highlighted = AI summaries (preserves blue highlight)
        """
        # Process all paragraphs
        for p in self.doc.paragraphs:
            self._replace_in_paragraph(p, mappings)
            
        # Process all tables
        for table in self.doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        self._replace_in_paragraph(p, mappings)

    def _replace_in_paragraph(self, paragraph, mappings):
        """Replace placeholders in a paragraph while preserving formatting"""
        
        # Handle green highlighted (deterministic) replacements
        self._replace_highlighted_text(paragraph, mappings, is_green=True)
        
        # Handle blue highlighted (AI summary) replacements
        self._replace_highlighted_text(paragraph, mappings, is_green=False)
    
    def _replace_highlighted_text(self, paragraph, mappings, is_green=True):
        """
        Generic method to replace highlighted text while preserving all formatting
        """
        # Collect all runs with their formatting
        runs_info = []
        for idx, run in enumerate(paragraph.runs):
            is_target_highlight = (
                self._is_green_highlighted(run) if is_green 
                else self._is_blue_highlighted(run)
            )
            
            if is_target_highlight:
                runs_info.append({
                    'index': idx,
                    'run': run,
                    'text': run.text,
                    'highlight': run.font.highlight_color,
                    'bold': run.font.bold,
                    'italic': run.font.italic,
                    'underline': run.font.underline,
                    'font_name': run.font.name,
                    'font_size': run.font.size,
                    'color': run.font.color.rgb if run.font.color.rgb else None
                })
        
        # Process replacements
        for run_info in runs_info:
            original_text = run_info['text']
            new_text = original_text
            
            # Try each mapping
            for key, value in mappings.items():
                # For green highlights, match placeholders
                if is_green:
                    new_text = new_text.replace(f"{{{key}}}", str(value))
                    new_text = new_text.replace(key, str(value))
                # For blue highlights, match section headings
                else:
                    heading_mappings = {
                        "Local management structure": "LOCAL_MANAGEMENT_STRUCTURE",
                        "Description of": "BUSINESS_DESCRIPTION",
                        "Local business strategy": "LOCAL_BUSINESS_STRATEGY",
                        "Business restructurings or intangibles transfers": "BUSINESS_RESTRUCTURINGS"
                    }
                    
                    for heading, mapping_key in heading_mappings.items():
                        if heading.lower() in paragraph.text.lower() and mapping_key == key:
                            # Replace entire blue highlighted text with AI summary
                            new_text = str(value)
                            break
            
            # If text changed, update the run with preserved formatting
            if new_text != original_text:
                run = run_info['run']
                run.text = new_text
                
                # Restore all formatting
                run.font.highlight_color = run_info['highlight']
                run.font.bold = run_info['bold']
                run.font.italic = run_info['italic']
                run.font.underline = run_info['underline']
                
                if run_info['font_name']:
                    run.font.name = run_info['font_name']
                if run_info['font_size']:
                    run.font.size = run_info['font_size']
                if run_info['color']:
                    run.font.color.rgb = run_info['color']
    
    def _is_green_highlighted(self, run):
        """Check if a run has green highlight"""
        if run.font.highlight_color is not None:
            return run.font.highlight_color in [
                WD_COLOR_INDEX.BRIGHT_GREEN,
                WD_COLOR_INDEX.GREEN
            ]
        return False
    
    def _is_blue_highlighted(self, run):
        """Check if a run has blue highlight"""
        if run.font.highlight_color is not None:
            return run.font.highlight_color in [
                WD_COLOR_INDEX.BLUE,
                WD_COLOR_INDEX.TURQUOISE,
                WD_COLOR_INDEX.DARK_BLUE,
                WD_COLOR_INDEX.TEAL
            ]
        return False

    def save(self, output_name):
        """Save the populated document"""
        output_path = f"output/{output_name}.docx"
        self.doc.save(output_path)
        return output_path