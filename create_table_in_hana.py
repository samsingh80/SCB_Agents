"""
Create DOCUMENTS table in HANA Cloud database
Run this script locally to create the table using credentials from .env file
"""
import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/scripts')

from hdbcli import dbapi
import os
from dotenv import load_dotenv

# Load local environment variables
load_dotenv('/Users/i550094/agents/scb_pa_final/scripts/.env')

def create_documents_table():
    """Create DOCUMENTS table in HANA"""
    try:
        print("Connecting to HANA...")
        conn = dbapi.connect(
            address=os.getenv('HANA_HOST'),
            port=int(os.getenv('HANA_PORT', 443)),
            user=os.getenv('HANA_USER'),
            password=os.getenv('HANA_PASSWORD'),
            encrypt=True,
            sslValidateCertificate=False
        )
        cursor = conn.cursor()

        # Read SQL script
        script_path = '/Users/i550094/agents/scb_pa_final/SCB_Agents/create_documents_table.sql'
        print(f"Reading SQL script from {script_path}...")

        with open(script_path, 'r') as f:
            sql_script = f.read()

        # Split by semicolon and execute each statement
        statements = [s.strip() for s in sql_script.split(';') if s.strip() and not s.strip().startswith('--')]

        print(f"\nExecuting {len(statements)} SQL statements...\n")

        for i, statement in enumerate(statements, 1):
            # Show preview of statement
            preview = statement[:100].replace('\n', ' ')
            print(f"[{i}/{len(statements)}] {preview}...", end=' ')

            try:
                cursor.execute(statement)
                print("✅")
            except Exception as e:
                error_msg = str(e)
                if "already exists" in error_msg.lower() or "duplicate" in error_msg.lower():
                    print("⚠️  Already exists (skipping)")
                else:
                    print(f"❌ Error: {error_msg}")
                    raise

        conn.commit()
        print("\n" + "="*60)
        print("✅ SUCCESS: DOCUMENTS table created successfully!")
        print("="*60)

        # Verify table exists
        cursor.execute("""
            SELECT COUNT(*)
            FROM TABLES
            WHERE SCHEMA_NAME = 'EARNINGS_AI_ECOSYSTEM'
            AND TABLE_NAME = 'DOCUMENTS'
        """)
        table_exists = cursor.fetchone()[0]

        if table_exists:
            print("\n✅ Verification: DOCUMENTS table exists in EARNINGS_AI_ECOSYSTEM schema")

            # Show table structure
            cursor.execute("""
                SELECT COLUMN_NAME, DATA_TYPE_NAME, LENGTH, IS_NULLABLE
                FROM TABLE_COLUMNS
                WHERE SCHEMA_NAME = 'EARNINGS_AI_ECOSYSTEM'
                AND TABLE_NAME = 'DOCUMENTS'
                ORDER BY POSITION
            """)
            columns = cursor.fetchall()

            print("\nTable Structure:")
            print("-" * 80)
            print(f"{'Column':<30} {'Type':<20} {'Length':<10} {'Nullable':<10}")
            print("-" * 80)
            for col in columns:
                print(f"{col[0]:<30} {col[1]:<20} {str(col[2]):<10} {col[3]:<10}")
            print("-" * 80)
        else:
            print("\n❌ Verification failed: Table not found")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    create_documents_table()
