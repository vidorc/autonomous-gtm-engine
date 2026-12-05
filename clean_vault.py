import csv

VAULT_FILE = "master_leads.csv"

def main():
    print("🧹 Cleaning vault: Removing TBDs and invalid rows...")
    valid_rows = []
    
    try:
        with open(VAULT_FILE, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if header:
                valid_rows.append(header)
                
            for row in reader:
                # Check if row has at least 3 columns
                if len(row) >= 3:
                    email = row[2].strip().lower()
                    company = row[0].strip()
                    
                    # Rule 1: Must have an @ symbol
                    if "@" not in email:
                        continue
                    # Rule 2: Must not be TBD
                    if email == "tbd":
                        continue
                    # Rule 3: Company name shouldn't be ridiculously long (like RSS titles)
                    if len(company) > 50:
                        continue
                        
                    valid_rows.append(row)
                    
        with open(VAULT_FILE, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(valid_rows)
            
        print(f"✅ Vault cleaned. Remaining valid rows: {len(valid_rows) - 1}")
        
    except Exception as e:
        print(f"❌ Error cleaning vault: {e}")

if __name__ == "__main__":
    main()
