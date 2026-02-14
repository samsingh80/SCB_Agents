#!/bin/bash

# Deployment script for v1.0.128 - Consent Polling Debug Logging
# Adds extensive debug logging to polling loop to diagnose why consent not detected

echo "🚀 Starting deployment of v1.0.128 - Consent Polling Debug Logging"

# Build MTA
echo "📦 Building MTA archive..."
mbt build

# Deploy to Cloud Foundry
echo "☁️ Deploying to Cloud Foundry..."
cf deploy mta_archives/earningsai_1.0.128.mtar

echo "✅ Deployment complete!"
echo ""
echo "🔍 Debug logging added to polling loop:"
echo "  - Poll iteration counters"
echo "  - DB connection lifecycle logs"  
echo "  - Query result inspection"
echo "  - Consent status detection logs"
echo ""
echo "📋 Next steps:"
echo "  1. Upload a copyrighted document"
echo "  2. Submit consent choice (option 3 - local_ai)"
echo "  3. Check backend logs with: cf logs earningsai-backend --recent | grep POLL_DEBUG"
echo "  4. Analyze what get_consent_request() is returning"
echo "  5. Identify why consent_status is not changing from 'pending'"
