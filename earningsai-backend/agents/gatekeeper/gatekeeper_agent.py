"""
GateKeeper Agent - Main Agent Logic

Wraps existing Dublin Core modules with A2A protocol and decision logic.
Implements permissive validation with user prompt support.
"""

from agents.gatekeeper.pattern_detector import PatternDetector
from agents.gatekeeper.decision_engine import (
    make_validation_decision_permissive,
    apply_user_override,
    calculate_confidence_score,
    format_decision_for_logging
)
from Dublin_Core.dublin_core_hana import store_dublin_core_metadata
from Dublin_Core.dublin_core import EnhancedDocumentMetadataExtractor
import logging
import sys
import os
from typing import Dict, Optional
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))


logger = logging.getLogger('EarningsAnalysis')


class GateKeeperAgent:
    """
    GateKeeper Agent - Document validation and compliance gateway

    Responsibilities:
    - Extract Dublin Core metadata
    - Scan for copyright and license information
    - Make validation decisions (APPROVED/REJECTED/NEEDS_REVIEW)
    - Prompt user when uncertain
    - Support user overrides
    - Route to appropriate embedding service
    """

    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize GateKeeper Agent

        Args:
            config: Optional configuration dict
        """
        self.extractor = EnhancedDocumentMetadataExtractor()
        self.pattern_detector = PatternDetector(config)
        self.config = config or {}

        logger.info("GateKeeper Agent initialized")

    def validate_document(
        self,
        file_path: str,
        filename: str,
        file_type: str,
        perform_copyright_scan: bool = True,
        pattern_hints: Optional[Dict] = None,
        user_override: Optional[Dict] = None,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        task_id: Optional[str] = None,
        progress_callback: Optional[callable] = None,
        db_connection=None
    ) -> Dict:
        """
        Main capability: Complete document validation workflow

        NOW FULLY INTERACTIVE: Agent proactively prompts user and waits for response
        when copyright is detected.

        Args:
            file_path: Path to uploaded file
            filename: Original filename
            file_type: File format (pdf, docx, doc, xlsx, xls)
            perform_copyright_scan: Whether to perform copyright scanning
            pattern_hints: Optional hints for pattern detection
            user_override: Optional user override dict with choice and reason
            session_id: Session identifier (for consent tracking)
            user_id: User identifier (for consent tracking)
            task_id: Task identifier (for consent tracking)
            progress_callback: Callback to send progress updates to UI
            db_connection: Database connection (for consent manager)

        Returns:
            Validation result dict with decision, reasoning, and recommendations
        """

        logger.info(f"GateKeeper validating document: {filename}")

        try:
            # Step 1: Extract metadata (EXISTING MODULE)
            logger.info(f"Extracting metadata from {file_type} file")
            metadata = self.extractor.extract_metadata_by_format(file_path)

            # Step 2: Create Dublin Core JSON (EXISTING MODULE)
            logger.info("Creating Dublin Core JSON")
            dublin_core_json = self.extractor.create_dublin_core_json(
                file_path, metadata)

            # Step 3: Scan for copyright (EXISTING MODULE)
            if perform_copyright_scan:
                logger.info("Scanning for copyright information")
                copyright_info = self.extractor.scan_document_for_copyright(
                    file_path)

                # Step 3.5: Report copyright findings if detected
                copyright_status = copyright_info.get(
                    'copyright_status', 'Unknown')
                if copyright_status == 'Copyright' and progress_callback:
                    progress_callback({
                        "type": "agent_message",
                        "agent": "GateKeeper",
                        "message": f"🔍 Copyright detected: {copyright_info.get('copyright_holder', 'Unknown holder')}"
                    })

                    progress_callback({
                        "type": "agent_message",
                        "agent": "GateKeeper",
                        "message": f"License: {copyright_info.get('license_type', 'Unknown')} | Status: Protected content"
                    })
            else:
                logger.info("Copyright scan skipped")
                copyright_info = {
                    'copyright_status': 'Unknown',
                    'license_type': 'Not Scanned'
                }

            # Step 4: Make validation decision (NEW - Agent logic)
            logger.info("Making validation decision (permissive mode)")
            decision = make_validation_decision_permissive(
                copyright_info,
                dublin_core_json,
                pattern_hints
            )

            # Step 4.5: Explain routing decision if Local AI selected
            if decision.get('embedding_recommendation') == 'local_model' and progress_callback:
                progress_callback({
                    "type": "agent_message",
                    "agent": "GateKeeper",
                    "message": "🔒 Privacy Protection: Copyrighted content will be processed using on-premise Local AI models for data privacy compliance"
                })

            # Step 5: INTERACTIVE CONSENT FLOW (NEW - Truly Agentic)
            # If decision requires user consent, agent proactively prompts and waits
            # v1.0.119: Unless skip_consent_wait flag is set (for non-blocking streaming mode)
            skip_wait = user_override and user_override.get(
                'skip_consent_wait', False)

            if decision.get('requires_user_consent', False) and not skip_wait:
                logger.info(
                    "🤖 INTERACTIVE MODE: Copyright detected - requesting user consent")

                # Create consent manager if DB connection available
                if db_connection:
                    from agents.consent_manager import ConsentManager
                    consent_mgr = ConsentManager(db_connection)

                    # Create consent request in database
                    consent_id = consent_mgr.create_consent_request(
                        task_id=task_id or "unknown",
                        session_id=session_id or "unknown",
                        user_id=user_id or "unknown",
                        filename=filename,
                        file_path=file_path,
                        file_type=file_type,
                        copyright_info=copyright_info,
                        validation_result=decision
                    )

                    logger.info(f"✓ Consent request created: {consent_id}")

                    # Stream interactive prompt to UI
                    if progress_callback:
                        progress_callback({
                            "type": "user_consent_required",
                            "stage": "gatekeeper",
                            "status": "waiting_for_user",
                            "consent_id": consent_id,
                            "message": f"Copyright detected in '{filename}'. How would you like to proceed?",
                            "copyright_info": {
                                "holder": copyright_info.get('copyright_holder', 'Unknown'),
                                "license": copyright_info.get('license_type', 'Unknown'),
                                "status": copyright_info.get('copyright_status', 'Unknown')
                            },
                            "options": decision.get('user_options', []),
                            "timeout_seconds": 300
                        })

                    # Wait for user response (polling-based with event emission)
                    logger.info(
                        f"⏳ Waiting for user response (timeout: 300s)...")

                    # Pass progress_callback as progress_emitter to enable event emission
                    progress_emitter = None
                    if progress_callback:
                        # Wrap progress_callback to match ProgressStreamer interface
                        class ProgressCallbackWrapper:
                            def __init__(self, callback):
                                self.callback = callback

                            def emit_event(self, agent, message):
                                self.callback({
                                    'type': 'agent_message',
                                    'agent': agent,
                                    'message': message
                                })

                            def emit_custom_event(self, event_type, data):
                                event_data = {'type': event_type}
                                event_data.update(data)
                                self.callback(event_data)

                        progress_emitter = ProgressCallbackWrapper(
                            progress_callback)

                    consent_response = consent_mgr.wait_for_consent(
                        consent_id,
                        timeout_seconds=300,
                        progress_emitter=progress_emitter
                    )

                    if consent_response:
                        # User responded!
                        user_choice = consent_response.get('user_choice')
                        user_reason = consent_response.get('user_reason')

                        logger.info(f"✓ User responded: {user_choice}")

                        # Apply user's choice
                        decision = apply_user_override(
                            decision,
                            user_choice,
                            user_reason,
                            user_id
                        )

                        # Update progress
                        if progress_callback:
                            progress_callback({
                                "type": "user_consent_received",
                                "stage": "gatekeeper",
                                "status": "processing",
                                "message": f"User selected: {user_choice}. Proceeding with validation.",
                                "user_choice": user_choice
                            })
                    else:
                        # Timeout - user didn't respond
                        logger.warning(f"⏰ Consent timeout for {consent_id}")

                        # Default to reject on timeout (safe default)
                        decision = apply_user_override(
                            decision,
                            'reject',
                            'Timeout: User did not respond within 5 minutes',
                            'system_timeout'
                        )

                        if progress_callback:
                            progress_callback({
                                "type": "user_consent_timeout",
                                "stage": "gatekeeper",
                                "status": "error",
                                "message": "Consent request timed out. Document processing cancelled."
                            })
                else:
                    # No DB connection - cannot do interactive flow
                    logger.warning(
                        "⚠️  No DB connection - cannot perform interactive consent flow")
                    # Fall back to returning needs_review status
                    decision['requires_user_prompt'] = True

            elif decision.get('requires_user_consent', False) and skip_wait:
                # v1.0.119: Skip blocking wait - just create consent and return
                consent_id = None

                if db_connection:
                    from agents.consent_manager import ConsentManager
                    consent_mgr = ConsentManager(db_connection)

                    # Create consent request in database
                    consent_id = consent_mgr.create_consent_request(
                        task_id=task_id or "unknown",
                        session_id=session_id or "unknown",
                        user_id=user_id or "unknown",
                        filename=filename,
                        file_path=file_path,
                        file_type=file_type,
                        copyright_info=copyright_info,
                        validation_result=decision
                    )

                    logger.info(
                        f"⏩ Consent request created (non-blocking mode): {consent_id}")

                    # Stream interactive prompt to UI (but don't wait)
                    if progress_callback:
                        progress_callback({
                            "type": "user_consent_required",
                            "stage": "gatekeeper",
                            "status": "waiting_for_user",
                            "consent_id": consent_id,
                            "message": f"Copyright detected in '{filename}'. How would you like to proceed?",
                            "copyright_info": {
                                "holder": copyright_info.get('copyright_holder', 'Unknown'),
                                "license": copyright_info.get('license_type', 'Unknown'),
                                "status": copyright_info.get('copyright_status', 'Unknown')
                            },
                            "options": decision.get('user_options', []),
                            "timeout_seconds": 300
                        })

                # Return decision with consent info but don't block
                decision['consent_id'] = consent_id
                decision['requires_user_prompt'] = True
                decision['user_options'] = decision.get('user_options', [])

            # Step 5b: Apply user override if provided directly (backward compatibility)
            # ONLY apply if user_override contains an actual 'choice' field
            elif user_override and user_override.get('choice'):
                logger.info(
                    f"Applying user override: {user_override.get('choice')}")
                decision = apply_user_override(
                    decision,
                    user_override.get('choice'),
                    user_override.get('reason'),
                    user_override.get('user_id')
                )

            # Step 6: Calculate confidence if not already set
            if 'confidence_score' not in decision or user_override:
                confidence = calculate_confidence_score(
                    copyright_info,
                    dublin_core_json,
                    decision['validation_result']
                )
                decision['confidence_score'] = confidence

            # Step 7: Pattern detection for additional context
            sensitivity_classification = self.pattern_detector.classify_document_sensitivity(
                dublin_core_json,
                copyright_info
            )

            # Step 8: Store in HANA (EXISTING MODULE)
            if decision['validation_result'] != 'REJECTED' or user_override:
                logger.info("Storing Dublin Core metadata in HANA")
                try:
                    store_dublin_core_metadata(
                        dublin_core_json,
                        filename,
                        processing_decision=decision['validation_result'],
                        reasoning=decision['reasoning'],
                        is_scb_document=False  # Generic - not org-specific
                    )
                except Exception as e:
                    logger.error(f"Error storing metadata in HANA: {str(e)}")
                    # Continue even if storage fails - user will be informed

            # Step 9: Build response
            response = {
                'validation_result': decision['validation_result'],
                'reasoning': decision['reasoning'],
                'copyright_info': copyright_info,
                'dublin_core_metadata': dublin_core_json,
                'embedding_recommendation': decision.get('embedding_recommendation'),
                'confidence_score': decision['confidence_score'],
                'document_id': dublin_core_json['document_id'],
                'requires_user_prompt': decision.get('requires_user_prompt', False),
                'user_options': decision.get('user_options', []),
                'consent_id': decision.get('consent_id'),
                'can_override': decision.get('can_override', True),
                'sensitivity_classification': sensitivity_classification
            }

            # Add user override info if present
            if 'user_override' in decision:
                response['user_override'] = decision['user_override']

            # Log decision
            logger.info(
                f"Validation complete:\n{format_decision_for_logging(decision)}")

            return response

        except Exception as e:
            logger.error(
                f"Error in validate_document: {str(e)}", exc_info=True)

            # Return error response with user prompt
            return {
                'validation_result': 'ERROR',
                'reasoning': f'Error during validation: {str(e)}',
                'requires_user_prompt': True,
                'user_options': [
                    {
                        'value': 'retry',
                        'label': 'Retry Validation',
                        'description': 'Try validation again'
                    },
                    {
                        'value': 'proceed_anyway',
                        'label': 'Proceed Anyway',
                        'description': 'Skip validation and process document'
                    },
                    {
                        'value': 'cancel',
                        'label': 'Cancel',
                        'description': 'Cancel document processing'
                    }
                ],
                'error_details': str(e),
                'confidence_score': 0.0
            }

    def check_copyright(
        self,
        file_path: str,
        filename: str
    ) -> Dict:
        """
        Quick copyright check capability

        Args:
            file_path: Path to file
            filename: Original filename

        Returns:
            Copyright check result with recommendation
        """

        logger.info(f"GateKeeper quick copyright check: {filename}")

        try:
            # Use existing copyright scanner
            copyright_info = self.extractor.scan_document_for_copyright(
                file_path)

            # Simple decision based on copyright status
            copyright_status = copyright_info.get(
                'copyright_status', 'Unknown')
            has_copyright = copyright_status == 'Copyright'

            # Permissive mode: approve if no clear copyright
            if copyright_status in ['Public Domain', 'Open Source']:
                recommendation = 'ai_core'
                confidence = 0.90
            elif has_copyright:
                recommendation = 'local_model'
                confidence = 0.75
            else:  # Unknown - permissive mode defaults to approve
                recommendation = 'ai_core'
                confidence = 0.70

            return {
                'has_copyright': has_copyright,
                'copyright_status': copyright_status,
                'copyright_holder': copyright_info.get('copyright_holder'),
                'license_type': copyright_info.get('license_type'),
                'recommendation': recommendation,
                'confidence_score': confidence
            }

        except Exception as e:
            logger.error(f"Error in check_copyright: {str(e)}")
            return {
                'has_copyright': False,
                'copyright_status': 'Unknown',
                'recommendation': 'ai_core',  # Permissive default
                'confidence_score': 0.50,
                'error': str(e)
            }

    def extract_metadata(
        self,
        file_path: str,
        filename: str,
        file_type: str
    ) -> Dict:
        """
        Metadata extraction capability (no validation)

        Args:
            file_path: Path to file
            filename: Original filename
            file_type: File format

        Returns:
            Dublin Core metadata dict
        """

        logger.info(f"GateKeeper extracting metadata: {filename}")

        try:
            # Use existing extraction
            metadata = self.extractor.extract_metadata_by_format(file_path)
            dublin_core_json = self.extractor.create_dublin_core_json(
                file_path, metadata)

            return {
                'dublin_core_metadata': dublin_core_json,
                'extraction_confidence': 0.85,
                'document_id': dublin_core_json['document_id']
            }

        except Exception as e:
            logger.error(f"Error in extract_metadata: {str(e)}")
            return {
                'dublin_core_metadata': None,
                'extraction_confidence': 0.0,
                'error': str(e)
            }

    def apply_override(
        self,
        document_id: str,
        original_decision: Dict,
        user_choice: str,
        user_reason: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict:
        """
        Apply user override to a previous decision

        Args:
            document_id: Document identifier
            original_decision: Original validation decision
            user_choice: User's override choice
            user_reason: Optional reason for override
            user_id: Optional user identifier

        Returns:
            Updated decision dict
        """

        logger.info(
            f"Applying user override for document {document_id}: {user_choice}")

        try:
            # Apply override using decision engine
            updated_decision = apply_user_override(
                original_decision,
                user_choice,
                user_reason,
                user_id
            )

            # TODO: Update in HANA with override information
            # This would update the DUBLIN_CORE_METADATA table with the override

            logger.info(
                f"Override applied successfully: {format_decision_for_logging(updated_decision)}")

            return updated_decision

        except Exception as e:
            logger.error(f"Error applying override: {str(e)}")
            return {
                'error': str(e),
                'original_decision': original_decision
            }

    def get_agent_info(self) -> Dict:
        """
        Get agent information

        Returns:
            Agent info dict
        """
        return {
            'agent_id': 'gatekeeper-agent',
            'agent_name': 'GateKeeper Agent',
            'version': '1.0.0',
            'description': 'Document validation and compliance gateway',
            'capabilities': [
                'validate_document',
                'check_copyright',
                'extract_metadata',
                'apply_override'
            ],
            'validation_mode': 'permissive',
            'supports_user_prompts': True,
            'supports_overrides': True,
            'pattern_groups': self.pattern_detector.get_pattern_groups()
        }
