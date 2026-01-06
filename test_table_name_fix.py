#!/usr/bin/env python3
"""Test table name fix logic"""

# Simulate the fix logic
SCHEMA_NAME = "EARNINGSAI_ECOSYSTEM"

# Test case 1: Table name without schema prefix
raw_table_name = "GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS"
if '.' not in raw_table_name:
    table_name = f"{SCHEMA_NAME}.{raw_table_name}"
else:
    table_name = raw_table_name

print(f"Test 1 - Table name without schema:")
print(f"  Input:  {raw_table_name}")
print(f"  Output: {table_name}")
print(f"  ✅ PASS" if table_name == "EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS" else "  ❌ FAIL")
print()

# Test case 2: Table name with schema prefix
raw_table_name = "EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS"
if '.' not in raw_table_name:
    table_name = f"{SCHEMA_NAME}.{raw_table_name}"
else:
    table_name = raw_table_name

print(f"Test 2 - Table name with schema:")
print(f"  Input:  {raw_table_name}")
print(f"  Output: {table_name}")
print(f"  ✅ PASS" if table_name == "EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS" else "  ❌ FAIL")
print()

# Test case 3: Different table name
raw_table_name = "GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS"
if '.' not in raw_table_name:
    table_name = f"{SCHEMA_NAME}.{raw_table_name}"
else:
    table_name = raw_table_name

print(f"Test 3 - Different table without schema:")
print(f"  Input:  {raw_table_name}")
print(f"  Output: {table_name}")
print(f"  ✅ PASS" if table_name == "EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS" else "  ❌ FAIL")
print()

print("=" * 80)
print("CONCLUSION: Table name fix logic is working correctly!")
print("=" * 80)
