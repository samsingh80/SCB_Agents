#!/bin/bash

# Deployment script for v1.0.146
# Fixed chat query 504 timeout - increased destination timeout to 600s for long-running queries

echo "=========================================="
echo "Deploying EarningsAI Platform v1.0.146"
echo "Fix: Destination timeout increased to 600s"
echo "=========================================="

# Clean previous build artifacts
echo "Cleaning previous build artifacts..."
rm -rf earningsai-ui/dist
rm -f *.mtar

# Build the MTA project
echo "Building MTA project..."
mbt build -p=cf

# Check if build was successful
if [ ! -f "mta_archives/earningsai-platform_1.0.146.mtar" ]; then
    echo "ERROR: Build failed - MTAR file not found"
    exit 1
fi

echo "Build successful - mta_archives/earningsai-platform_1.0.146.mtar created"

# Deploy to Cloud Foundry
echo "Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai-platform_1.0.146.mtar -f

echo "=========================================="
echo "Deployment v1.0.146 completed!"
echo "=========================================="