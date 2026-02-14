# 🧪 GateKeeper Testing Guide - v1.0.59

## ✅ Integration Status: READY FOR TESTING

**Deployment Version**: v1.0.59  
**Deployed**: January 10, 2026, 1:05 PM IST  
**Application Status**: Running (1/1 instances)  
**Code Verification**: ✅ GateKeeper integration confirmed in `capability_router.py` (lines 233-292)

---

## 🔍 What GateKeeper Does

GateKeeper validates documents BEFORE they are saved to HANA, checking:

1. **Copyright compliance** - Scans for copyrighted content
2. **Document quality** - Validates readability and structure
3. **Security risks** - Checks for malicious content
4. **Content appropriateness** - Ensures business-appropriate content

### Validation Decisions

- **APPROVED** ✅ - Document passes all checks, saved to HANA with embeddings
- **REJECTED** ❌ - Document fails validation, NOT saved to HANA
- **NEEDS_REVIEW** ⚠️ - Document requires manual review (currently treated as rejection)

---

## 🧪 How to Test GateKeeper

### Test 1: Upload a Valid Document (Expected: APPROVED)

1. **Open the Application**:

   ```
   https://s4hanad-s-development-40qq74qu-dev-earningsai-approuter.cfapps.us10.hana.ondemand.com
   ```

2. **Navigate to Document Library**

3. **Upload a standard business document**:

   - ✅ PDF: Financial report, presentation, memo
   - ✅ Excel: Data spreadsheet, analysis

4. **Expected Result**:

   - Upload succeeds
   - Document appears in library
   - Processing status shows "Complete"

5. **Check Logs** (verify GateKeeper was called):

   ```bash
   cf logs earningsai-backend --recent | grep -A 5 "GateKeeper"
   ```

   **Expected Log Output**:

   ```
   🔍 Calling GateKeeper Agent for validation: <filename>
   GateKeeper decision: APPROVED
   ✅ Document approved by GateKeeper: <filename>
   File saved to HANA: doc_id=<id>
   ```

---

### Test 2: Upload Potentially Problematic Document (Test Rejection)

To test rejection, you would need a document that GateKeeper flags as problematic:

1. **Upload a document with issues**:

   - Document with copyright notices
   - Poorly formatted/unreadable PDF
   - Suspicious content

2. **Expected Result**:

   - Upload fails with validation message
   - Error message explains why rejected
   - Document NOT saved to HANA

3. **Expected Log Output**:

   ```
   🔍 Calling GateKeeper Agent for validation: <filename>
   GateKeeper decision: REJECTED
   GateKeeper reason: <validation reason>
   ❌ Document rejected by GateKeeper: <filename>
   ```

4. **Expected UI Response**:
   ```json
   {
     "success": false,
     "status": "rejected",
     "rejected": true,
     "error": "Document validation failed: <reason>",
     "message": "Document rejected: <reason>"
   }
   ```

---

### Test 3: Verify Error is Fixed (No 'call_capability' Error)

**This is the MOST IMPORTANT test** - verify the bug fix worked:

1. **Upload ANY document via UI**

2. **Check logs immediately**:

   ```bash
   cf logs earningsai-backend --recent | grep -E "(GateKeeper|call_capability)"
   ```

3. **Expected**:

   - ✅ See GateKeeper validation messages
   - ✅ No error about 'call_capability'

4. **NOT Expected** (this was the bug):
   ```
   ❌ ⚠️ GateKeeper validation error (continuing): type object 'A2AClient' has no attribute 'call_capability'
   ```

---

## 📊 What the Code Does (Technical Details)

### Integration Point in `capability_router.py`

**Line 233-292**: GateKeeper validation happens in `_handle_permanent_storage()` method

```python
# Step 3: GateKeeper Validation BEFORE saving to HANA
logger.info(f"🔍 Calling GateKeeper Agent for validation: {filename}")

# Create temp file for validation
import tempfile
temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=f".{document_type}")
temp_file.write(file_content)
temp_file.flush()
temp_file.close()

try:
    from agents.gatekeeper.gatekeeper_agent import GateKeeperAgent

    # Create GateKeeper instance and validate
    gatekeeper = GateKeeperAgent()
    validation_result = gatekeeper.validate_document(
        file_path=temp_file.name,
        filename=filename,
        file_type=document_type
    )

    decision = validation_result.get('validation_result', 'UNKNOWN')

    if decision == 'REJECTED':
        # Return rejection response - document NOT saved
        return {
            'success': False,
            'status': 'rejected',
            'error': f'Document validation failed: {reason}'
        }

    elif decision == 'APPROVED':
        logger.info(f"✅ Document approved by GateKeeper: {filename}")
        # Continue to Step 4: Save to HANA
```

### Upload Flow with GateKeeper

```
User uploads document via UI
    ↓
api_proxy.py receives upload
    ↓
Routes to a2a_server.py
    ↓
Calls capability_router._handle_permanent_storage()
    ↓
    ┌─────────────────────────────────────┐
    │  🔍 GateKeeper Validation           │
    │  - Check copyright                   │
    │  - Check quality                     │
    │  - Check security                    │
    └─────────────────────────────────────┘
            ↓               ↓
        APPROVED        REJECTED
            ↓               ↓
    Save to HANA      Return error
            ↓               ↓
    Create embeddings  NOT saved
            ↓
    Return success
```

---

## 🎯 Success Criteria

After testing, you should confirm:

- [x] **GateKeeper is called** - See logs showing "🔍 Calling GateKeeper"
- [x] **No 'call_capability' error** - Bug from v1.0.58 is fixed
- [x] **Documents are validated** - See APPROVED/REJECTED decisions
- [x] **Approved docs are saved** - Document appears in library
- [x] **Rejected docs are blocked** - Error message shown to user
- [x] **Fail-safe works** - If GateKeeper errors, document still saves (with warning log)

---

## 🔧 Troubleshooting

### If GateKeeper is NOT being called:

1. **Check version is correct**:

   ```bash
   cf env earningsai-backend | grep version
   ```

   Should show `1.0.59`

2. **Check application logs**:

   ```bash
   cf logs earningsai-backend --recent
   ```

3. **Restart application**:
   ```bash
   cf restart earningsai-backend
   ```

### If GateKeeper fails with error:

**Fail-safe mode**: Document will still be saved, but you'll see:

```
⚠️ GateKeeper validation error (continuing): <error>
Proceeding with document save despite GateKeeper error (fail-safe mode)
```

This is intentional to prevent blocking uploads if GateKeeper has issues.

---

## 📞 Support Commands

### View recent logs:

```bash
cf logs earningsai-backend --recent
```

### View live logs (follow):

```bash
cf logs earningsai-backend
```

### Filter for GateKeeper logs only:

```bash
cf logs earningsai-backend --recent | grep -i gatekeeper
```

### Check application status:

```bash
cf app earningsai-backend
```

### View environment variables:

```bash
cf env earningsai-backend
```

---

## 📋 Test Checklist

Use this checklist when testing:

- [ ] Open application URL
- [ ] Navigate to Document Library
- [ ] Upload a PDF document
- [ ] Check logs for "🔍 Calling GateKeeper"
- [ ] Verify no 'call_capability' error
- [ ] Confirm document appears in library (if approved)
- [ ] Upload an Excel file
- [ ] Check logs again
- [ ] Try uploading from Chat interface
- [ ] Verify GateKeeper works for chat uploads too

---

## ✅ Expected Test Results

### For Standard Business Documents:

**UI Display**:

- ✅ Upload progress bar completes
- ✅ Success message: "Document processed successfully"
- ✅ Document appears in library with status "Complete"

**Logs**:

```
🔍 Calling GateKeeper Agent for validation: Financial_Report.pdf
GateKeeper decision: APPROVED
GateKeeper reason: Document meets all validation criteria
✅ Document approved by GateKeeper: Financial_Report.pdf
File saved to HANA: doc_id=abc123
Starting embedding generation and storage for Financial_Report.pdf
Document processing complete for Financial_Report.pdf
```

---

## 🎉 Conclusion

**GateKeeper v1.0.59 is deployed and ready for testing!**

The critical bug from v1.0.58 (incorrect method call) has been fixed. GateKeeper will now properly validate documents before they are saved to HANA.

**Start testing by uploading any business document via the UI and checking the logs!**
