"""
Verify that the file was uploaded to HANA BLOB storage
"""
import sys
sys.path.insert(0, '/Users/i550094/agents/scb_pa_final/scripts')

from hdbcli import dbapi
import os
from dotenv import load_dotenv

load_dotenv('/Users/i550094/agents/scb_pa_final/scripts/.env')

def verify_blob_upload(doc_id):
    """Query HANA to verify BLOB was stored"""
    try:
        # Connect to HANA using local credentials
        conn = dbapi.connect(
            address=os.getenv('HANA_HOST'),
            port=int(os.getenv('HANA_PORT', 443)),
            user=os.getenv('HANA_USER'),
            password=os.getenv('HANA_PASSWORD'),
            encrypt=True,
            sslValidateCertificate=False
        )
        cursor = conn.cursor()

        query = """
            SELECT DOC_ID, FILENAME, FILE_TYPE, FILE_SIZE, STATUS, UPLOAD_DATE,
                   LENGTH(CONTENT) AS BLOB_SIZE, UPLOADED_BY
            FROM EARNINGSAI.DOCUMENTS
            WHERE DOC_ID = ?
        """

        cursor.execute(query, (doc_id,))
        result = cursor.fetchone()

        if result:
            print("\n" + "="*60)
            print("HANA BLOB STORAGE VERIFICATION")
            print("="*60)
            print(f"Document ID:    {result[0]}")
            print(f"Filename:       {result[1]}")
            print(f"File Type:      {result[2]}")
            print(f"File Size:      {result[3]} bytes")
            print(f"BLOB Size:      {result[6]} bytes")
            print(f"Status:         {result[4]}")
            print(f"Upload Date:    {result[5]}")
            print(f"Uploaded By:    {result[7]}")
            print("="*60)
            print("✅ SUCCESS: File is stored in HANA BLOB storage!")
            print("="*60)
        else:
            print(f"❌ FAILED: No document found with ID {doc_id}")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"❌ ERROR: {str(e)}")

if __name__ == "__main__":
    # Verify the uploaded file
    doc_id = "939a5f31-561f-40e8-b8d0-8801713d4bd9"
    verify_blob_upload(doc_id)
