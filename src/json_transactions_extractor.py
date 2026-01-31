import json
import os
import re

INPUT_FILE = os.path.join(os.path.dirname(__file__), '../output/Real Transaction Matrix_IC_transaction_volumes_cleaned.json')
OUTPUT_JSON1 = os.path.join(os.path.dirname(__file__), '../output/controlled_transaction.json')
OUTPUT_JSON2 = os.path.join(os.path.dirname(__file__), '../output/agreements.json')
OUTPUT_TRANSACTIONS = os.path.join(os.path.dirname(__file__), '../output/unique_transactions.json')

def extract_transaction_abbrv(contract):
    # Extracts the abbreviation from the Contract field
    # Finds the substring after the 3rd "." and takes the letters until next "." or "_"
    if not contract:
        return ''
    parts = contract.split('.')
    if len(parts) > 3:
        abbrv_part = parts[3]
        abbrv = re.match(r'([A-Za-z]+)', abbrv_part)
        if abbrv:
            return abbrv.group(1)
        return abbrv_part
    return ''

def main():
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    transactions_set = set()
    transactions = []
    json1 = {}
    json2 = {}

    # The actual transaction records are under the 'transactions' key
    entries = data.get('transactions', [])
    for entry in entries:
        transaction_type = entry.get('Transaction type', '')
        transaction_desc = entry.get('Transaction description', '')
        ic_provider = entry.get('IC Provider', '')
        ic_recipient = entry.get('IC Recipient', '')
        eur = entry.get('Transaction volume\n[EUR]', '')

        # Contract can be a dict or a list
        contracts = entry.get('Contract', [])
        if isinstance(contracts, dict):
            contracts = [contracts]
        elif not isinstance(contracts, list):
            contracts = []

        for contract in contracts:
            contract_str = contract.get('Contract', '')
            entity1 = contract.get('Entity 1', '')
            entity2 = contract.get('Entity 2', '')
            year_of_contract = contract.get('Year of Contract', '')
            transaction_abbrv = extract_transaction_abbrv(contract_str)

            # For transactions.json (unique transaction types only)
            if transaction_type not in transactions_set:
                transactions_set.add(transaction_type)
                transactions.append({
                    'Transaction Type': transaction_type,
                    'Transaction Description': transaction_desc,
                    'Transaction_abbrv': transaction_abbrv
                })

            # For json1
            key1 = (transaction_type, transaction_desc)
            json1.setdefault(key1, []).append({
                'IC Provider': ic_provider,
                'IC Recipient': ic_recipient,
                'EUR': eur
            })

            # For json2
            key2 = (transaction_type, transaction_desc)
            json2.setdefault(key2, []).append({
                'Contract': contract_str,
                'Transaction_abbrv': transaction_abbrv,
                'Entity 1': entity1,
                'Entity 2': entity2,
                'Year of Contract': year_of_contract
            })

    # Convert tuple keys to string for JSON serialization
    json1_out = [
        {
            'Transaction Type': k[0],
            'Transaction Description': k[1],
            'Transactions': v
        } for k, v in json1.items()
    ]
    json2_out = [
        {
            'Transaction Type': k[0],
            'Transaction Description': k[1],
            'Details': v
        } for k, v in json2.items()
    ]

    with open(OUTPUT_TRANSACTIONS, 'w', encoding='utf-8') as f:
        json.dump(transactions, f, indent=2, ensure_ascii=False)
    with open(OUTPUT_JSON1, 'w', encoding='utf-8') as f:
        json.dump(json1_out, f, indent=2, ensure_ascii=False)
    with open(OUTPUT_JSON2, 'w', encoding='utf-8') as f:
        json.dump(json2_out, f, indent=2, ensure_ascii=False)

if __name__ == '__main__':
    main()
