#!/bin/bash

# Deployment Script for v1.0.149
# CRITICAL FIX: Database connection leak in embedding process
# Root Cause: embedding_storer.py was acquiring DB connection but never releasing it
# Fix: Added finally block to guarantee connection.commit() + release_db_connection()

VERSION="1.0.149"
MTAR_FILE="earningsai-platform_${VERSION}.mtar"

echo "=========================================="
echo "DEPLOYMENT v${VERSION}"
echo "CRITICAL FIX: Database Connection Leak"
echo "=========================================="
echo ""
echo "Fix Details:"
echo "- Added finally block in embedding_storer.py"
echo "- Guarantees connection.commit() before release"
echo "- Guarantees release_db_connection(conn) call"
echo "- Added gc.collect() to free memory"
echo "- Prevents connection pool exhaustion"
echo ""
echo "User Pattern Fixed:"
echo "- Upload file → Create embeddings → Query"
echo "- Previously: Query would hang indefinitely at 'processing'"
echo "- Now: Connection released after embeddings, queries work"
echo ""

# Step 1: Clean previous build artifacts
echo "Step 1: Cleaning previous build artifacts..."
rm -rf mta_archives/ .che/ .gen/ earningsai-ui/dist/ earningsai-ui/node_modules/ earningsai-approuter/node_modules/
rm -f *.mtar
echo "✓ Cleanup complete"
echo ""

# Step 2: Build MTAR
echo "Step 2: Building MTAR file..."
mbt build -t ./
if [ $? -ne 0 ]; then
    echo "✗ Build failed!"
    exit 1
fi
echo "✓ Build complete: ${MTAR_FILE}"
echo ""

# Step 3: Deploy to Cloud Foundry
echo "Step 3: Deploying to Cloud Foundry..."
cf deploy ${MTAR_FILE}
if [ $? -ne 0 ]; then
    echo "✗ Deployment failed!"
    exit 1
fi
echo "✓ Deployment complete"
echo ""

# Step 4: Check application status
echo "Step 4: Checking application status..."
cf apps | grep earningsai
echo ""

# Step 5: Display logs command
echo "=========================================="
echo "DEPLOYMENT SUCCESSFUL - v${VERSION}"
echo "=========================================="
echo ""
echo "Monitor logs with:"
echo "  cf logs earningsai-backend --recent"
echo ""
echo "Test Workflow:"
echo "  1. Upload a file (e.g., PDF)"
echo "  2. Create embeddings (should complete without hanging)"
echo "  3. Ask a query (should work immediately, not hang)"
echo ""
echo "Expected Log Indicators:"
echo "  ✓ 'EmbStorer: 9.38 - Database connection released successfully'"
echo "  ✓ 'EmbStorer: 9.39 - Cleanup completed'"
echo ""
echo "If query hangs at 'processing', check logs for connection pool errors"
echo "=========================================="