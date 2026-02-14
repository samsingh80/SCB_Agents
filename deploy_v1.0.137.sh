#!/bin/bash

# Deployment Script for v1.0.137
# Agent Directory UI Enhancement - Tree Table with Expandable Capabilities

echo "=========================================="
echo "Deploying v1.0.137"
echo "Agent Directory UI Enhancement"
echo "=========================================="

# Get current timestamp
TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")
echo "Deployment started at: $TIMESTAMP"

# Build MTA
echo ""
echo "Step 1: Building MTA archive..."
mbt build -t ./

if [ $? -ne 0 ]; then
    echo "ERROR: MTA build failed!"
    exit 1
fi

echo "✓ MTA build completed successfully"

# Get the generated mtar file
MTAR_FILE=$(ls -t *.mtar 2>/dev/null | head -1)

if [ -z "$MTAR_FILE" ]; then
    echo "ERROR: No MTAR file found!"
    exit 1
fi

echo "✓ Generated MTAR: $MTAR_FILE"

# Deploy to Cloud Foundry
echo ""
echo "Step 2: Deploying to Cloud Foundry..."
cf deploy "$MTAR_FILE"

if [ $? -ne 0 ]; then
    echo "ERROR: Cloud Foundry deployment failed!"
    exit 1
fi

echo "✓ Deployment completed successfully"

# Get deployment completion timestamp
END_TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")
echo ""
echo "=========================================="
echo "Deployment Summary for v1.0.137"
echo "=========================================="
echo "Started:  $TIMESTAMP"
echo "Finished: $END_TIMESTAMP"
echo ""
echo "Changes Deployed:"
echo "  • Enhanced Agent Directory with Tree Table UI"
echo "  • Expandable agent rows showing capabilities"
echo "  • Capability descriptions (1-2 lines each)"
echo "  • Icons for each capability type"
echo "  • Input/Output parameter information"
echo "  • Details dialog for capabilities"
echo "  • Improved information hierarchy"
echo ""
echo "Features:"
echo "  • Click agent row to expand/collapse capabilities"
echo "  • Click 'Details' on capability for full information"
echo "  • Click 'View Health' on agent to navigate to health page"
echo "  • All 11 capabilities now have descriptions"
echo "  • Maintains Registry Overview panel"
echo ""
echo "Technical Changes:"
echo "  • Controller: Added capability descriptions map"
echo "  • Controller: Tree table data transformation"
echo "  • Controller: Row selection handlers"
echo "  • View: Replaced List with TreeTable"
echo "  • View: Added expandable hierarchy"
echo "  • View: Capability detail rows"
echo "  • Backend: No changes (version bump only)"
echo ""
echo "Verify deployment:"
echo "  1. Navigate to Agent Directory"
echo "  2. Confirm 3 agents displayed in tree table"
echo "  3. Click expand arrow on any agent"
echo "  4. Verify capabilities show with descriptions"
echo "  5. Click 'Details' on any capability"
echo "  6. Confirm inputs/outputs displayed"
echo ""
echo "=========================================="
echo "Deployment v1.0.137 Complete!"
echo "=========================================="