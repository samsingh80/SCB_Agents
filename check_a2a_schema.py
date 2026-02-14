#!/usr/bin/env python3
"""
Check A2A Tables Schema in HANA Database
"""

import os
import sys
from hdbcli import dbapi

# Database configuration from environment
HANA_HOST = os.getenv(
    'HANA_HOST', 'b15ac1b4-4d0f-4d3c-8578-03d800e2b608.hana.trial-us10.hanacloud.ondemand.com')
HANA_PORT = int(os.getenv('HANA_PORT', '443'))
HANA_USER = os.getenv('HANA_USER', 'DBADMIN')
HANA_PASSWORD = os.getenv('HANA_PASSWORD', '')


def check_schema():
    """Check A2A tables schema"""

    if not HANA_PASSWORD:
        print("ERROR: HANA_PASSWORD environment variable not set")
        sys.exit(1)

    try:
        # Connect to HANA
        print(f"Connecting to HANA: {HANA_HOST}:{HANA_PORT}")
        conn = dbapi.connect(
            address=HANA_HOST,
            port=HANA_PORT,
            user=HANA_USER,
            password=HANA_PASSWORD,
            encrypt=True,
            sslValidateCertificate=False
        )

        cursor = conn.cursor()
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        print("\n" + "="*80)
        print("A2A TABLES SCHEMA CHECK")
        print("="*80)

        # Check if tables exist
        print("\n1. Checking if A2A tables exist...")
        cursor.execute("""
            SELECT TABLE_NAME, COMMENTS 
            FROM SYS.TABLES 
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM' 
            AND TABLE_NAME IN ('A2A_TASKS', 'A2A_MESSAGES')
            ORDER BY TABLE_NAME
        """)

        tables = cursor.fetchall()
        if tables:
            print(f"   Found {len(tables)} tables:")
            for table in tables:
                print(f"   - {table[0]}")
        else:
            print("   ❌ NO A2A TABLES FOUND!")
            print("   Tables need to be created.")
            cursor.close()
            conn.close()
            return False

        # Check A2A_TASKS structure
        print("\n2. A2A_TASKS table structure:")
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE_NAME, LENGTH, SCALE, IS_NULLABLE, DEFAULT_VALUE
            FROM SYS.TABLE_COLUMNS
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME = 'A2A_TASKS'
            ORDER BY POSITION
        """)

        columns = cursor.fetchall()
        print(f"   Found {len(columns)} columns:")

        has_updated_at = False
        for col in columns:
            col_name = col[0]
            col_type = col[1]
            nullable = 'NULL' if col[4] == 'TRUE' else 'NOT NULL'
            default = f", DEFAULT: {col[5]}" if col[5] else ""
            print(f"   - {col_name}: {col_type} {nullable}{default}")

            if col_name == 'UPDATED_AT':
                has_updated_at = True

        if not has_updated_at:
            print("\n   ❌ CRITICAL: UPDATED_AT column is MISSING!")
        else:
            print("\n   ✓ UPDATED_AT column exists")

        # Check A2A_MESSAGES structure
        print("\n3. A2A_MESSAGES table structure:")
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE_NAME, LENGTH, SCALE, IS_NULLABLE, DEFAULT_VALUE
            FROM SYS.TABLE_COLUMNS
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME = 'A2A_MESSAGES'
            ORDER BY POSITION
        """)

        columns = cursor.fetchall()
        print(f"   Found {len(columns)} columns:")

        has_updated_at_msg = False
        for col in columns:
            col_name = col[0]
            col_type = col[1]
            nullable = 'NULL' if col[4] == 'TRUE' else 'NOT NULL'
            default = f", DEFAULT: {col[5]}" if col[5] else ""
            print(f"   - {col_name}: {col_type} {nullable}{default}")

            if col_name == 'UPDATED_AT':
                has_updated_at_msg = True

        if not has_updated_at_msg:
            print("\n   ❌ CRITICAL: UPDATED_AT column is MISSING!")
        else:
            print("\n   ✓ UPDATED_AT column exists")

        # Check data counts
        print("\n4. Data in tables:")
        cursor.execute("SELECT COUNT(*) FROM EARNINGSAI_ECOSYSTEM.A2A_TASKS")
        task_count = cursor.fetchone()[0]
        print(f"   - A2A_TASKS: {task_count} rows")

        cursor.execute(
            "SELECT COUNT(*) FROM EARNINGSAI_ECOSYSTEM.A2A_MESSAGES")
        msg_count = cursor.fetchone()[0]
        print(f"   - A2A_MESSAGES: {msg_count} rows")

        # Check privileges
        print("\n5. Checking database privileges...")
        cursor.execute("""
            SELECT PRIVILEGE, IS_GRANTABLE 
            FROM SYS.GRANTED_PRIVILEGES 
            WHERE GRANTEE = ?
            AND OBJECT_NAME IN ('A2A_TASKS', 'A2A_MESSAGES')
            AND OBJECT_TYPE = 'TABLE'
            ORDER BY OBJECT_NAME, PRIVILEGE
        """, (HANA_USER,))

        privileges = cursor.fetchall()
        if privileges:
            print(f"   Found {len(privileges)} privileges for {HANA_USER}:")
            for priv in privileges:
                print(f"   - {priv[0]} (grantable: {priv[1]})")
        else:
            print(f"   ❌ NO PRIVILEGES FOUND for {HANA_USER}!")

        print("\n" + "="*80)
        print("DIAGNOSIS:")
        print("="*80)

        issues = []
        if not has_updated_at:
            issues.append("A2A_TASKS table missing UPDATED_AT column")
        if not has_updated_at_msg:
            issues.append("A2A_MESSAGES table missing UPDATED_AT column")
        if task_count == 0 and msg_count == 0:
            issues.append(
                "No data in A2A tables (expected if INSERT is failing)")
        if not privileges:
            issues.append(
                f"User {HANA_USER} has no explicit privileges on A2A tables")

        if issues:
            print("\n❌ ISSUES FOUND:")
            for i, issue in enumerate(issues, 1):
                print(f"{i}. {issue}")

            print("\n📋 RECOMMENDED ACTIONS:")
            if not has_updated_at or not has_updated_at_msg:
                print("1. Drop and recreate A2A tables with correct schema")
                print("   OR")
                print("   ALTER TABLE to add UPDATED_AT column")
            if not privileges:
                print("2. Grant INSERT, UPDATE, SELECT privileges to application user")
        else:
            print("\n✓ Schema looks correct")
            print("  Issue may be with application connection or runtime privileges")

        print("="*80 + "\n")

        cursor.close()
        conn.close()
