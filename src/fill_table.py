from docx import Document
import json

doc = Document("data/Template.docx")


with open("output/Real Transaction Matrix_IC_transaction_volumes_cleaned.json", "r") as f:
    json_data = json.load(f)
    # Extract 'transactions' if present, else fallback to raw data
    if isinstance(json_data, dict) and "transactions" in json_data:
        data = json_data["transactions"]
    elif isinstance(json_data, list):
        data = json_data
    else:
        data = []

def normalize(text):
    return text.strip().lower()

for table in doc.tables:
    header_cells = table.rows[0].cells
    headers = [normalize(cell.text) for cell in header_cells]

    # Only reliable condition
    if headers and headers[-1] == "eur":
        supplier_idx = 0
        recipient_idx = 1
        eur_idx = len(headers) - 1

        # Remove all rows except header
        while len(table.rows) > 1:
            table._tbl.remove(table.rows[1]._tr)

        # Fill rows
        for entry in data:
            print(f"Entry type: {type(entry)}, value: {entry}")  # Debug line
            if isinstance(entry, dict):
                row = table.add_row().cells
                row[supplier_idx].text = str(entry.get("IC Provider", ""))
                row[recipient_idx].text = str(entry.get("IC Recipient", ""))
                row[eur_idx].text = str(entry.get("Transaction volume\n[EUR]", ""))
            else:
                print("Warning: entry is not a dict, skipping.")

# Save the updated document
doc.save("data/Template_filled.docx")

