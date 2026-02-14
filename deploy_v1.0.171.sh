#!/bin/bash

# Deployment Script for v1.0.171 - SAP Joule A2A Integration
# Description: Deploys the Joule A2A JSON-RPC 2.0 endpoint

echo "=================================="
echo "Deploying v1.0.171"
echo "SAP Joule A2A Integration"
echo "=================================="
echo ""

# Check if MTAR exists
if [ ! -f "earningsai-platform_1.0.171.mtar" ]; then
    echo "ERROR: earningsai-platform_1.0.171.mtar not found!"
    exit 1
fi

echo "MTAR file found: earningsai-platform_1.0.171.mtar"
echo "Size: $(ls -lh earningsai-platform_1.0.171.mtar | awk '{print $5}')"
echo ""

# Deploy
echo "Starting deployment..."
cf deploy earningsai-platform_1.0.171.mtar -f

echo ""
echo "Deployment command executed!"
echo "=================================="