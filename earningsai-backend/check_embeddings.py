"""Quick diagnostic script to check embedding status"""
import os
import sys
from hdbcli import dbapi

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db_connection import get_hana_connection

def check_embeddings():
    """Check embedding counts and sample data"""
    conn = None
    try:
        print("Connecting to HANA...")
        conn = get_hana_connection()
        cursor = conn.cursor()

        # Check transcripts
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS
        """)
        transcript_count = cursor.fetchone()[0]
        print(f"\n✓ Transcript embeddings: {transcript_count}")

        # Check non-transcripts
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
        """)
        non_transcript_count = cursor.fetchone()[0]
        print(f"✓ Non-transcript embeddings: {non_transcript_count}")

        # Check excel
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS
        """)
        excel_count = cursor.fetchone()[0]
        print(f"✓ Excel embeddings: {excel_count}")

        print(f"\nTotal embeddings: {transcript_count + non_transcript_count + excel_count}")

        # Sample data from non-transcripts (where we have data)
        if non_transcript_count > 0:
            cursor.execute("""
                SELECT DOC_ID, CHUNK_ID, SUBSTRING(CHUNK_TEXT, 1, 100) as TEXT_PREVIEW
                FROM EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS
                LIMIT 5
            """)
            print("\nSample embeddings:")
            for row in cursor.fetchall():
                print(f"  - DOC_ID: {row[0]}")
                print(f"    CHUNK_ID: {row[1]}")
                print(f"    TEXT: {row[2]}...")
                print()

        cursor.close()

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    check_embeddings()
