#!/bin/bash

# Deployment script for v1.0.148 - Consolidated Progress Messages + Worker Timeout Fix
# Date: 29/01/2026

echo "🚀 Starting deployment for v1.0.148..."
echo "📋 Changes:"
echo "  - Consolidated progress messages in Chat UI"
echo "  - Worker timeout fix (600s) from v1.0.147"
echo ""

# Navigate to project directory
cd ~/agents/scb_pa_final/SCB_Agents

# Clean previous build
echo "🧹 Cleaning previous build..."
rm -rf mta_archives/SCB_Agents_1.0.148.mtar

# Build MTAR
echo "📦 Building MTAR..."
mbt build -t ./

# Check if build succeeded
if [ ! -f "mta_archives/SCB_Agents_1.0.148.mtar" ]; then
    echo "❌ Build failed - MTAR file not found"
    exit 1
fi

echo "✅ Build successful!"
echo ""
echo "📊 MTAR Details:"
ls -lh mta_archives/SCB_Agents_1.0.148.mtar
echo ""

# Deploy to Cloud Foundry
echo "🌐 Deploying to Cloud Foundry..."
cf deploy mta_archives/SCB_Agents_1.0.148.mtar

# Check deployment status
if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Deployment successful!"
    echo ""
    echo "📋 Post-Deployment Checklist:"
    echo "  1. Clear browser cache (Ctrl+Shift+Del)"
    echo "  2. Test file upload with permanent storage"
    echo "  3. Verify consolidated progress message appears"
    echo "  4. Test query on newly embedded document"
    echo "  5. Check for 504 timeout issues"
    echo ""
    echo "🔍 Monitor live logs with:"
    echo "  cf logs earningsai-backend --recent"
    echo ""
else
    echo ""
    echo "❌ Deployment failed!"
    echo ""
    echo "🔍 Check logs with:"
    echo "  cf logs earningsai-backend --recent"
    echo ""
    exit 1
fi