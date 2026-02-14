"""
Consent Manager - Track user consent for copyright-protected documents

Manages consent tracking for Local AI Agent processing.
"""

import logging
import uuid
from datetime import datetime
from typing import Dict, Optional
import json

logger = logging.getLogger('EarningsAnalysis')


class ConsentManager:
    """
    Manage user consent for copyright-protected document processing
    """

    def __init__(self, db_connection):
        """
        Initialize consent manager

        Args:
            db_connection: HANA database connection
        """
        self.db_connection = db_connection
        logger.info(
            "✓ ConsentManager initialized (USER_CONSENTS table managed externally)")

    def create_consent_request(
        self,
        task_id: str,
        session_id: str,
        user_id: str,
        filename: str,
        file_path: str,
        file_type: str,
        copyright_info: Dict,
        validation_result: Dict
    ) -> str:
        """
        Create a consent request for copyright-protected document

        Args:
            task_id: Upload task ID
            session_id: Session identifier
            user_id: User identifier
            filename: Original filename
            file_path: Path to uploaded file
            file_type: File format
            copyright_info: Copyright scan results
            validation_result: GateKeeper validation result

        Returns:
            Consent ID
        """
        try:
            consent_id = str(uuid.uuid4())
            cursor = self.db_connection.cursor()

            # Calculate expiry (24 hours from now)
            from datetime import timedelta
            expires_at = datetime.now() + timedelta(hours=24)

            cursor.execute("""
                INSERT INTO "USER_CONSENTS" (
                    "CONSENT_ID", "TASK_ID", "SESSION_ID", "USER_ID",
                    "FILENAME", "FILE_PATH", "FILE_TYPE",
                    "COPYRIGHT_INFO", "VALIDATION_RESULT",
                    "CONSENT_STATUS", "EXPIRES_AT"
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                consent_id, task_id, session_id, user_id,
                filename, file_path, file_type,
                json.dumps(copyright_info),
                json.dumps(validation_result),
                'pending',
                expires_at
            ))

            self.db_connection.commit()
            cursor.close()

            logger.info(
                f"✓ Consent request created: {consent_id} for {filename}")
            return consent_id

        except Exception as e:
            logger.error(f"Error creating consent request: {str(e)}")
            raise

    def get_consent_request(self, consent_id: str) -> Optional[Dict]:
        """
        Get consent request by ID

        Args:
            consent_id: Consent identifier

        Returns:
            Consent request dict or None
        """
        try:
            cursor = self.db_connection.cursor()

            cursor.execute("""
                SELECT
                    "CONSENT_ID", "TASK_ID", "SESSION_ID", "USER_ID",
                    "FILENAME", "FILE_PATH", "FILE_TYPE",
                    "COPYRIGHT_INFO", "VALIDATION_RESULT",
                    "CONSENT_STATUS", "USER_CHOICE", "USER_REASON",
                    "CREATED_AT", "RESPONDED_AT", "EXPIRES_AT"
                FROM "USER_CONSENTS"
                WHERE "CONSENT_ID" = ?
            """, (consent_id,))

            row = cursor.fetchone()
            cursor.close()

            if not row:
                return None

            return {
                'consent_id': row[0],
                'task_id': row[1],
                'session_id': row[2],
                'user_id': row[3],
                'filename': row[4],
                'file_path': row[5],
                'file_type': row[6],
                'copyright_info': json.loads(row[7]) if row[7] else {},
                'validation_result': json.loads(row[8]) if row[8] else {},
                'consent_status': row[9],
                'user_choice': row[10],
                'user_reason': row[11],
                'created_at': row[12].isoformat() if row[12] else None,
                'responded_at': row[13].isoformat() if row[13] else None,
                'expires_at': row[14].isoformat() if row[14] else None
            }

        except Exception as e:
            logger.error(f"Error getting consent request: {str(e)}")
            return None

    def record_user_response(
        self,
        consent_id: str,
        user_choice: str,
        user_reason: Optional[str] = None
    ) -> bool:
        """
        Record user's response to consent request

        Args:
            consent_id: Consent identifier
            user_choice: User's choice (approve_anyway, local_processing, reject, local_ai)
            user_reason: Optional reason for choice

        Returns:
            True if recorded successfully
        """
        try:
            # v1.0.124: Add extensive debug logging
            logger.info(
                f"🔍 [CONSENT_DEBUG] Starting record_user_response for consent_id={consent_id}, user_choice={user_choice}")

            cursor = self.db_connection.cursor()

            # Determine consent status from choice
            # v1.0.124: Added 'local_ai' mapping
            status_mapping = {
                'approve_anyway': 'approved',
                'local_processing': 'approved_local',
                'reject': 'rejected',
                'local_ai': 'responded'  # v1.0.124: Support UI's "local_ai" choice
            }
            consent_status = status_mapping.get(user_choice, 'responded')

            logger.info(
                f"🔍 [CONSENT_DEBUG] Mapped user_choice '{user_choice}' to consent_status '{consent_status}'")

            # v1.0.124: Log the exact SQL and parameters
            sql = """
                UPDATE "USER_CONSENTS"
                SET
                    "CONSENT_STATUS" = ?,
                    "USER_CHOICE" = ?,
                    "USER_REASON" = ?,
                    "RESPONDED_AT" = CURRENT_TIMESTAMP
                WHERE "CONSENT_ID" = ?
            """
            params = (consent_status, user_choice,
                      user_reason, consent_id)

            logger.info(
                f"🔍 [CONSENT_DEBUG] Executing UPDATE with params: status={consent_status}, choice={user_choice}, reason={user_reason}, id={consent_id}")

            cursor.execute(sql, params)

            # v1.0.124: Check how many rows were affected
            rows_affected = cursor.rowcount
            logger.info(
                f"🔍 [CONSENT_DEBUG] UPDATE affected {rows_affected} rows")

            self.db_connection.commit()
            logger.info(f"🔍 [CONSENT_DEBUG] Transaction committed")

            cursor.close()

            if rows_affected == 0:
                logger.error(
                    f"❌ [CONSENT_DEBUG] UPDATE affected 0 rows - consent_id '{consent_id}' not found in database!")
                return False

            logger.info(
                f"✓ User response recorded: {consent_id} - {user_choice}")
            return True

        except Exception as e:
            logger.error(
                f"❌ [CONSENT_DEBUG] Exception in record_user_response: {str(e)}", exc_info=True)
            # Don't block - log error and return False
            # The wait_for_consent polling will continue to check status
            try:
                if cursor:
                    cursor.close()
            except:
                pass
            return False

    def wait_for_consent(
        self,
        consent_id: str,
        timeout_seconds: int = 300,
        progress_emitter=None
    ) -> Optional[Dict]:
        """
        Wait for user consent response (polling-based with event emission)

        Args:
            consent_id: Consent identifier
            timeout_seconds: Maximum wait time
            progress_emitter: Optional ProgressStreamer for event emission

        Returns:
            User response dict or None if timeout
        """
        import time

        start_time = time.time()
        poll_interval = 0.5  # Poll every 0.5 seconds (faster response)

        logger.info(
            f"⏳ Waiting for user response (timeout: {timeout_seconds}s)...")

        while (time.time() - start_time) < timeout_seconds:
            consent_request = self.get_consent_request(consent_id)

            if not consent_request:
                logger.error(f"Consent request not found: {consent_id}")
                return None

            status = consent_request['consent_status']

            if status != 'pending':
                # User has responded - emit event!
                logger.info(
                    f"✓ User consent received: {consent_id} - {status}")

                # Emit event to ProgressStreamer queue
                if progress_emitter:
                    try:
                        progress_emitter.emit_custom_event(
                            event_type='user_consent_received',
                            data={
                                'consent_id': consent_id,
                                'user_choice': consent_request['user_choice'],
                                'status': status,
                                'message': f"✅ Response recorded: {consent_request['user_choice']}"
                            }
                        )
                        logger.info(
                            f"📤 Consent response event emitted to stream")
                    except Exception as e:
                        logger.error(
                            f"Failed to emit consent response event: {e}")

                return consent_request

            # Wait before polling again (shorter interval for faster response)
            time.sleep(poll_interval)

        # Timeout
        logger.warning(f"⏰ Consent request timeout: {consent_id}")

        # Emit timeout event
        if progress_emitter:
            try:
                progress_emitter.emit_custom_event(
                    event_type='user_consent_timeout',
                    data={
                        'consent_id': consent_id,
                        'message': '⏰ Consent request timed out - no response received'
                    }
                )
            except Exception as e:
                logger.error(f"Failed to emit timeout event: {e}")

        return None

    def cleanup_expired_consents(self):
        """Clean up expired consent requests"""
        try:
            cursor = self.db_connection.cursor()

            cursor.execute("""
                DELETE FROM "USER_CONSENTS"
                WHERE "EXPIRES_AT" < CURRENT_TIMESTAMP
                AND "CONSENT_STATUS" = 'pending'
            """)

            deleted_count = cursor.rowcount
            self.db_connection.commit()
            cursor.close()

            if deleted_count > 0:
                logger.info(
                    f"✓ Cleaned up {deleted_count} expired consent requests")

        except Exception as e:
            logger.error(f"Error cleaning up expired consents: {str(e)}")
