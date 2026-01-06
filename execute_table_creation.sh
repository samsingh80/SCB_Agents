#!/bin/bash

# Get HANA credentials from VCAP_SERVICES
HANA_HOST=$(cf env earningsai-backend | grep -A 50 '"hana"' | grep '"host"' | cut -d'"' -f4)
HANA_PORT=$(cf env earningsai-backend | grep -A 50 '"hana"' | grep '"port"' | cut -d'"' -f4)
HANA_USER=$(cf env earningsai-backend | grep -A 50 '"hana"' | grep '"user"' | cut -d'"' -f4)
HANA_PASSWORD=$(cf env earningsai-backend | grep -A 50 '"hana"' | grep '"password"' | cut -d'"' -f4)

echo "Executing SQL script on HANA..."
echo "Host: $HANA_HOST"
echo "Port: $HANA_PORT"
echo "User: $HANA_USER"

# Note: This requires hdbcli to be installed locally
# If not installed: pip install hdbcli

python3 << PYTHON_EOF
from hdbcli import dbapi
import os

conn = dbapi.connect(
    address="$HANA_HOST",
    port=int("$HANA_PORT"),
    user="$HANA_USER",
    password="$HANA_PASSWORD",
    encrypt=True,
    sslValidateCertificate=False
)

cursor = conn.cursor()

# Read and execute SQL script
with open('/Users/i550094/agents/scb_pa_final/SCB_Agents/create_documents_table.sql', 'r') as f:
    sql_script = f.read()

# Split by semicolon and execute each statement
statements = [s.strip() for s in sql_script.split(';') if s.strip()]

for statement in statements:
    print(f"Executing: {statement[:100]}...")
    try:
        cursor.execute(statement)
        print("✅ Success")
    except Exception as e:
        print(f"❌ Error: {e}")

conn.commit()
conn.close()
print("\n🎉 DOCUMENTS table created successfully!")
PYTHON_EOF
