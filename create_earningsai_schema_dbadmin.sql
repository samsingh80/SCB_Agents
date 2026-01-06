-- ============================================================================
-- Create EARNINGSAI_ECOSYSTM Schema with DBADMIN
-- Run this script in Database Explorer using DBADMIN credentials
-- ============================================================================

-- Step 1: Create the schema
CREATE SCHEMA EARNINGSAI_ECOSYSTM;

-- Step 2: Grant full privileges to runtime user
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE ANY, DROP, ALTER ON SCHEMA EARNINGSAI_ECOSYSTM
TO EARNINGS_AI_ECOSYSTEM_6RU7118O67MIJXAGBMHJSG6D5_RT;

-- Step 3: Set default schema for runtime user (optional but helpful)
-- This allows the user to access tables without schema prefix
GRANT SELECT ON SCHEMA EARNINGSAI_ECOSYSTM TO EARNINGS_AI_ECOSYSTEM_6RU7118O67MIJXAGBMHJSG6D5_RT;

-- Step 4: Create DOCUMENTS table for BLOB storage
CREATE COLUMN TABLE "EARNINGSAI_ECOSYSTM"."DOCUMENTS" (
    "DOC_ID" NVARCHAR(36) NOT NULL PRIMARY KEY,
    "FILENAME" NVARCHAR(500) NOT NULL,
    "FILE_TYPE" NVARCHAR(50),
    "FILE_SIZE" INTEGER,
    "CONTENT" BLOB NOT NULL,
    "STATUS" NVARCHAR(50) DEFAULT 'uploaded',
    "UPLOAD_DATE" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    "PROCESSED_DATE" TIMESTAMP,
    "CONTENT_HASH" NVARCHAR(64),
    "UPLOADED_BY" NVARCHAR(255),
    "ERROR_MESSAGE" NCLOB
);

-- Step 5: Create indexes for performance
CREATE INDEX "IDX_DOCUMENTS_HASH" ON "EARNINGSAI_ECOSYSTM"."DOCUMENTS"("CONTENT_HASH");
CREATE INDEX "IDX_DOCUMENTS_STATUS" ON "EARNINGSAI_ECOSYSTM"."DOCUMENTS"("STATUS");
CREATE INDEX "IDX_DOCUMENTS_UPLOAD_DATE" ON "EARNINGSAI_ECOSYSTM"."DOCUMENTS"("UPLOAD_DATE");

-- Step 6: Add comments for documentation
COMMENT ON TABLE "EARNINGSAI_ECOSYSTM"."DOCUMENTS" IS 'Stores uploaded files as BLOBs for Cloud Foundry compatibility';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."DOC_ID" IS 'Unique document identifier (UUID)';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."FILENAME" IS 'Original filename of uploaded document';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."FILE_TYPE" IS 'File extension (pdf, xlsx, etc)';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."FILE_SIZE" IS 'File size in bytes';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."CONTENT" IS 'Binary file content stored as BLOB';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."STATUS" IS 'Processing status: uploaded, processing, complete, error';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."UPLOAD_DATE" IS 'Timestamp when file was uploaded';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."PROCESSED_DATE" IS 'Timestamp when file processing completed';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."CONTENT_HASH" IS 'MD5 hash of file content for duplicate detection';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."UPLOADED_BY" IS 'User ID who uploaded the file';
COMMENT ON COLUMN "EARNINGSAI_ECOSYSTM"."DOCUMENTS"."ERROR_MESSAGE" IS 'Error message if processing failed';

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify schema was created
SELECT SCHEMA_NAME, SCHEMA_OWNER, CREATE_TIME
FROM SCHEMAS
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTM';

-- Verify table was created
SELECT TABLE_NAME, TABLE_TYPE, RECORD_COUNT
FROM TABLES
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTM';

-- Verify columns
SELECT COLUMN_NAME, DATA_TYPE_NAME, LENGTH, IS_NULLABLE
FROM TABLE_COLUMNS
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTM'
AND TABLE_NAME = 'DOCUMENTS'
ORDER BY POSITION;

-- Verify indexes
SELECT INDEX_NAME, INDEX_TYPE, CONSTRAINT
FROM INDEXES
WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTM'
AND TABLE_NAME = 'DOCUMENTS';

-- Verify privileges granted to runtime user
SELECT GRANTEE, PRIVILEGE, IS_GRANTABLE
FROM GRANTED_PRIVILEGES
WHERE GRANTEE = 'EARNINGS_AI_ECOSYSTEM_6RU7118O67MIJXAGBMHJSG6D5_RT'
AND OBJECT_NAME = 'EARNINGSAI_ECOSYSTM';

-- ============================================================================
-- SUCCESS MESSAGE
-- ============================================================================
-- If all verification queries return results, the setup is complete!
-- Next: Update Python code to use schema 'EARNINGSAI_ECOSYSTM'
-- ============================================================================
