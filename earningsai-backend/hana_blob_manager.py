"""
HANA BLOB Manager - Handle file storage and retrieval in HANA Cloud

This module provides functions to:
- Save uploaded files as BLOBs in HANA DOCUMENTS table
- Retrieve files from HANA for processing
- Create temporary files for document processing
- Manage document metadata and status

This replaces local disk storage to ensure Cloud Foundry compatibility.
"""

import os
import uuid
import hashlib
from datetime import datetime
from typing import Optional, Dict, Tuple
import tempfile
from logger_setup import get_logger
from db_connection import get_db_connection
from env_config import DEF_SCHEMA

logger = get_logger()


class HanaBlobManager:
    """
    Manager for HANA BLOB operations.

    Handles saving and retrieving files from HANA Cloud database,
    ensuring persistence across Cloud Foundry app instances.
    """

    def __init__(self):
        self.schema = DEF_SCHEMA or "EARNINGSAI"
        logger.info(f"HanaBlobManager initialized with schema: {self.schema}")

    def save_file_to_hana(
        self,
        file_content: bytes,
        filename: str,
        file_type: str,
        user_id: Optional[str] = None
    ) -> str:
        """
        Save uploaded file to HANA DOCUMENTS table.

        Args:
            file_content: Binary content of the file
            filename: Original filename
            file_type: File type/extension (e.g., "pdf", "xlsx")
            user_id: Optional user ID who uploaded the file

        Returns:
            doc_id: Unique document ID (UUID)

        Raises:
            Exception: If database operation fails
        """
        doc_id = str(uuid.uuid4())
        file_size = len(file_content)
        content_hash = hashlib.md5(file_content).hexdigest()
        upload_date = datetime.utcnow()

        logger.info(f"Saving file to HANA: {filename} (size: {file_size} bytes, type: {file_type})")

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Insert file into DOCUMENTS table
            insert_query = f"""
                INSERT INTO {self.schema}.DOCUMENTS (
                    DOC_ID, FILENAME, FILE_TYPE, FILE_SIZE, CONTENT,
                    STATUS, UPLOAD_DATE, CONTENT_HASH, UPLOADED_BY
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

            cursor.execute(insert_query, (
                doc_id,
                filename,
                file_type,
                file_size,
                file_content,  # BLOB
                "uploaded",  # Initial status
                upload_date,
                content_hash,
                user_id or "anonymous"
            ))

            conn.commit()
            cursor.close()

            logger.info(f"File saved successfully: doc_id={doc_id}")
            return doc_id

        except Exception as e:
            logger.error(f"Failed to save file to HANA: {str(e)}")
            raise Exception(f"Database error while saving file: {str(e)}")

    def get_file_from_hana(self, doc_id: str) -> Tuple[bytes, Dict[str, any]]:
        """
        Retrieve file content and metadata from HANA.

        Args:
            doc_id: Document ID

        Returns:
            Tuple of (file_content as bytes, metadata dict)

        Raises:
            FileNotFoundError: If document doesn't exist
            Exception: If database operation fails
        """
        logger.info(f"Retrieving file from HANA: doc_id={doc_id}")

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Retrieve file and metadata
            select_query = f"""
                SELECT DOC_ID, FILENAME, FILE_TYPE, FILE_SIZE, CONTENT,
                       STATUS, UPLOAD_DATE, PROCESSED_DATE, ERROR_MESSAGE
                FROM {self.schema}.DOCUMENTS
                WHERE DOC_ID = ?
            """

            cursor.execute(select_query, (doc_id,))
            result = cursor.fetchone()
            cursor.close()

            if not result:
                raise FileNotFoundError(f"Document not found: {doc_id}")

            # Parse result
            metadata = {
                "doc_id": result[0],
                "filename": result[1],
                "file_type": result[2],
                "file_size": result[3],
                "status": result[5],
                "upload_date": result[6].isoformat() if result[6] else None,
                "processed_date": result[7].isoformat() if result[7] else None,
                "error_message": result[8]
            }

            file_content = result[4]  # BLOB content

            logger.info(f"File retrieved: {metadata['filename']} ({metadata['file_size']} bytes)")
            return file_content, metadata

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to retrieve file from HANA: {str(e)}")
            raise Exception(f"Database error while retrieving file: {str(e)}")

    def create_temp_file(self, doc_id: str) -> str:
        """
        Create a temporary file from HANA BLOB for processing.

        This is needed because document processors (pdfplumber, etc.)
        require file paths, not byte streams.

        Args:
            doc_id: Document ID

        Returns:
            temp_file_path: Path to temporary file

        Raises:
            FileNotFoundError: If document doesn't exist
        """
        logger.info(f"Creating temp file for doc_id={doc_id}")

        # Get file from HANA
        file_content, metadata = self.get_file_from_hana(doc_id)

        # Determine file extension
        filename = metadata["filename"]
        _, ext = os.path.splitext(filename)
        if not ext:
            ext = f".{metadata['file_type']}"

        # Create temporary file
        temp_fd, temp_path = tempfile.mkstemp(suffix=ext, prefix=f"doc_{doc_id}_")

        try:
            with os.fdopen(temp_fd, 'wb') as f:
                f.write(file_content)

            logger.info(f"Temp file created: {temp_path}")
            return temp_path

        except Exception as e:
            # Clean up on error
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise Exception(f"Failed to create temp file: {str(e)}")

    def cleanup_temp_file(self, temp_path: str) -> None:
        """
        Delete temporary file after processing.

        Args:
            temp_path: Path to temporary file
        """
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
                logger.info(f"Temp file deleted: {temp_path}")
            except Exception as e:
                logger.warning(f"Failed to delete temp file {temp_path}: {str(e)}")

    def update_document_status(
        self,
        doc_id: str,
        status: str,
        error_message: Optional[str] = None
    ) -> None:
        """
        Update document processing status.

        Args:
            doc_id: Document ID
            status: New status (e.g., "processing", "complete", "error")
            error_message: Optional error message if status is "error"
        """
        logger.info(f"Updating document status: doc_id={doc_id}, status={status}")

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            if status == "complete":
                update_query = f"""
                    UPDATE {self.schema}.DOCUMENTS
                    SET STATUS = ?, PROCESSED_DATE = CURRENT_TIMESTAMP
                    WHERE DOC_ID = ?
                """
                cursor.execute(update_query, (status, doc_id))
            elif status == "error":
                update_query = f"""
                    UPDATE {self.schema}.DOCUMENTS
                    SET STATUS = ?, ERROR_MESSAGE = ?
                    WHERE DOC_ID = ?
                """
                cursor.execute(update_query, (status, error_message, doc_id))
            else:
                update_query = f"""
                    UPDATE {self.schema}.DOCUMENTS
                    SET STATUS = ?
                    WHERE DOC_ID = ?
                """
                cursor.execute(update_query, (status, doc_id))

            conn.commit()
            cursor.close()

            logger.info(f"Document status updated successfully")

        except Exception as e:
            logger.error(f"Failed to update document status: {str(e)}")
            raise Exception(f"Database error while updating status: {str(e)}")

    def list_documents(
        self,
        user_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100
    ) -> list:
        """
        List documents from HANA.

        Args:
            user_id: Optional filter by user ID
            status: Optional filter by status
            limit: Maximum number of documents to return

        Returns:
            List of document metadata dictionaries
        """
        logger.info(f"Listing documents: user_id={user_id}, status={status}, limit={limit}")

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # Build query with optional filters
            query = f"""
                SELECT DOC_ID, FILENAME, FILE_TYPE, FILE_SIZE, STATUS,
                       UPLOAD_DATE, PROCESSED_DATE, UPLOADED_BY
                FROM {self.schema}.DOCUMENTS
                WHERE 1=1
            """
            params = []

            if user_id:
                query += " AND UPLOADED_BY = ?"
                params.append(user_id)

            if status:
                query += " AND STATUS = ?"
                params.append(status)

            query += " ORDER BY UPLOAD_DATE DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, tuple(params))
            results = cursor.fetchall()
            cursor.close()

            documents = []
            for row in results:
                documents.append({
                    "doc_id": row[0],
                    "filename": row[1],
                    "file_type": row[2],
                    "file_size": row[3],
                    "status": row[4],
                    "upload_date": row[5].isoformat() if row[5] else None,
                    "processed_date": row[6].isoformat() if row[6] else None,
                    "uploaded_by": row[7]
                })

            logger.info(f"Retrieved {len(documents)} documents")
            return documents

        except Exception as e:
            logger.error(f"Failed to list documents: {str(e)}")
            raise Exception(f"Database error while listing documents: {str(e)}")

    def check_duplicate(self, content_hash: str, user_id: Optional[str] = None) -> Optional[str]:
        """
        Check if a file with the same content already exists.

        Args:
            content_hash: MD5 hash of file content
            user_id: Optional user ID to check within user's documents

        Returns:
            doc_id if duplicate found, None otherwise
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            query = f"""
                SELECT DOC_ID, FILENAME
                FROM {self.schema}.DOCUMENTS
                WHERE CONTENT_HASH = ?
            """
            params = [content_hash]

            if user_id:
                query += " AND UPLOADED_BY = ?"
                params.append(user_id)

            query += " LIMIT 1"

            cursor.execute(query, tuple(params))
            result = cursor.fetchone()
            cursor.close()

            if result:
                logger.info(f"Duplicate file found: doc_id={result[0]}, filename={result[1]}")
                return result[0]

            return None

        except Exception as e:
            logger.warning(f"Error checking for duplicates: {str(e)}")
            return None


# Global instance
blob_manager = HanaBlobManager()
