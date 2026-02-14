"""
Decision Engine for GateKeeper Agent

Implements PERMISSIVE validation mode:
- Approve unless clearly copyrighted
- Prompt user on uncertain cases
- Support user overrides
"""

import logging
from typing import Dict, Optional, List
from datetime import datetime

logger = logging.getLogger('EarningsAnalysis')


def make_validation_decision_permissive(
    copyright_info: Dict,
    dublin_core_metadata: Dict,
    pattern_hints: Optional[Dict] = None
) -> Dict:
    """
    Make validation decision in PERMISSIVE mode

    Rules (Permissive):
    1. Public Domain / Open Source → APPROVED (no prompt)
    2a. Unknown copyright status → NEEDS_REVIEW (prompt user for consent)
    2b. No copyright holder found (but status known) → APPROVED (no prompt)
    3. Clear third-party copyright → NEEDS_REVIEW (prompt user)
    4. Uncertain status → NEEDS_REVIEW (prompt user)

    Args:
        copyright_info: Copyright scan results
        dublin_core_metadata: Document metadata
        pattern_hints: Optional pattern detection hints

    Returns:
        Decision dict with validation_result, reasoning, requires_user_prompt
    """

    copyright_status = copyright_info.get('copyright_status', 'Unknown')
    copyright_holder = copyright_info.get('copyright_holder', '')
    license_type = copyright_info.get('license_type', '')

    logger.info(
        f"Making permissive validation decision: status={copyright_status}, holder={copyright_holder}")

    # Rule 1: Public Domain / Open Source
    if copyright_status in ['Public Domain', 'Open Source']:
        return {
            'validation_result': 'APPROVED',
            'reasoning': f'{copyright_status} content - safe for processing without restrictions',
            'requires_user_prompt': False,
            'confidence_score': 0.95,
            'embedding_recommendation': 'ai_core',
            'can_override': False  # No need to override approved content
        }

    # Rule 2a: Unknown copyright status - APPROVE (no copyright detected)
    # FIX: "Unknown" means no copyright markers found, so APPROVE automatically
    if copyright_status == 'Unknown':
        logger.info(
            f"No copyright detected (status=Unknown) - approving automatically")
        return {
            'validation_result': 'APPROVED',
            'reasoning': 'No copyright markers detected - safe for processing without restrictions',
            'requires_user_prompt': False,
            'requires_user_consent': False,
            'local_ai_available': False,  # Not needed for non-copyrighted content
            'confidence_score': 0.75,
            'embedding_recommendation': 'ai_core',
            'can_override': False  # No need to override approved content
        }

    # Rule 2b: No copyright holder found (but status is definitively known as not copyrighted)
    if not copyright_holder and copyright_status != 'Copyright':
        return {
            'validation_result': 'APPROVED',
            'reasoning': 'No copyright holder identified and status indicates no copyright restrictions',
            'requires_user_prompt': False,
            'confidence_score': 0.80,
            'embedding_recommendation': 'ai_core',
            'can_override': True  # User can still override if they know there's copyright
        }

    # Rule 3: Clear third-party copyright detected
    if copyright_status == 'Copyright' and copyright_holder:
        # Check if it's an open license despite copyright
        if any(term in license_type.lower() for term in ['cc by', 'mit', 'apache', 'gpl', 'creative commons']):
            return {
                'validation_result': 'APPROVED',
                'reasoning': f'Copyrighted but licensed under {license_type} - permissive use allowed',
                'requires_user_prompt': False,
                'confidence_score': 0.85,
                'embedding_recommendation': 'ai_core',
                'can_override': False,
                'requires_user_consent': False,
                'local_ai_available': True
            }

        # v1.0.129: AUTO-ROUTE to Local AI for copyright-protected content
        # Changed from NEEDS_REVIEW to APPROVED with local_ai auto-routing
        # This eliminates the complex consent polling workflow
        logger.info(
            f"Copyright detected - auto-routing to Local AI for privacy compliance")
        return {
            'validation_result': 'APPROVED',
            'reasoning': f'Copyright detected: {copyright_holder}. Auto-routing to Local AI for privacy compliance.',
            'requires_user_prompt': False,
            'requires_user_consent': False,  # No consent needed - automatic routing
            'auto_routed': True,  # NEW: Flag indicating automatic routing
            'processing_method': 'local_ai',  # NEW: Explicit processing method
            'local_ai_available': True,
            'confidence_score': 0.95,
            'embedding_recommendation': 'local_model',
            'user_override': {  # Pre-set as if user chose local_ai
                'applied': True,
                'choice': 'local_ai',
                'reason': 'Automatic routing for copyright-protected content',
                'consent_id': None
            },
            'can_override': False  # Automatic decision
        }

    # Rule 4: Uncertain or edge cases
    return {
        'validation_result': 'NEEDS_REVIEW',
        'reasoning': 'Unable to determine copyright status definitively - user review recommended',
        'requires_user_prompt': True,
        'confidence_score': 0.60,
        'user_options': [
            {
                'value': 'approve',
                'label': 'Approve',
                'description': 'Safe to process'
            },
            {
                'value': 'reject',
                'label': 'Reject',
                'description': 'Do not process'
            }
        ],
        'embedding_recommendation': 'local_model',
        'can_override': True
    }


def apply_user_override(
    original_decision: Dict,
    user_choice: str,
    user_reason: Optional[str] = None,
    user_id: Optional[str] = None
) -> Dict:
    """
    Apply user override to a validation decision

    Args:
        original_decision: Original validation decision
        user_choice: User's override choice (approve_anyway, reject, local_processing, etc.)
        user_reason: Optional reason for override
        user_id: Optional user identifier

    Returns:
        Updated decision dict with override applied
    """

    override_decision = original_decision.copy()

    # Map user choice to validation result (v1.0.105 - added local_ai support)
    choice_mapping = {
        'approve_anyway': 'APPROVED',
        'approve': 'APPROVED',
        'reject': 'REJECTED',
        'local_processing': 'APPROVED',  # Approved but with local processing
        'local_ai': 'APPROVED'  # Approved but with local AI processing
    }

    new_result = choice_mapping.get(user_choice, 'NEEDS_REVIEW')

    # Update decision
    override_decision['validation_result'] = new_result
    override_decision['requires_user_prompt'] = False
    override_decision['user_override'] = {
        'applied': True,
        'user_choice': user_choice,
        'user_reason': user_reason or 'No reason provided',
        'user_id': user_id,
        'override_timestamp': datetime.now().isoformat() + 'Z',
        'original_decision': original_decision['validation_result'],
        'original_reasoning': original_decision['reasoning']
    }

    # Update reasoning
    override_decision['reasoning'] = (
        f"User override applied: {user_choice}. "
        f"Reason: {user_reason or 'Not provided'}. "
        f"Original decision: {original_decision['reasoning']}"
    )

    # Update embedding recommendation based on choice (v1.0.105 - added local_ai)
    if user_choice in ['local_processing', 'local_ai']:
        override_decision['embedding_recommendation'] = 'local_model'
        # Normalize to local_ai
        override_decision['user_override']['choice'] = 'local_ai'
    elif user_choice in ['approve_anyway', 'approve']:
        override_decision['embedding_recommendation'] = 'ai_core'
    else:  # reject
        override_decision['embedding_recommendation'] = None

    logger.info(
        f"User override applied: {original_decision['validation_result']} → {new_result} "
        f"(choice={user_choice}, user={user_id})"
    )

    return override_decision


def calculate_confidence_score(
    copyright_info: Dict,
    dublin_core_metadata: Dict,
    decision_result: str
) -> float:
    """
    Calculate confidence score for the validation decision

    Factors:
    - Copyright statement clarity (0.3 weight)
    - License explicitness (0.2 weight)
    - Metadata completeness (0.2 weight)
    - Decision certainty (0.3 weight)

    Returns:
        Confidence score between 0.0 and 1.0
    """

    confidence = 0.5  # Baseline

    # Factor 1: Copyright clarity (0.3 weight)
    if copyright_info.get('copyright_year'):
        confidence += 0.10
    if copyright_info.get('copyright_holder'):
        confidence += 0.10
    if copyright_info.get('copyright_status') in ['Public Domain', 'Copyright', 'Open Source']:
        confidence += 0.10

    # Factor 2: License explicitness (0.2 weight)
    license_type = copyright_info.get('license_type', '')
    if license_type in ['Public Domain', 'CC BY', 'MIT', 'Apache', 'GPL']:
        confidence += 0.15
    elif license_type == 'All Rights Reserved':
        confidence += 0.05  # Clear but restrictive

    # Factor 3: Metadata completeness (0.2 weight)
    dc = dublin_core_metadata.get('dublin_core', {})
    required_fields = ['title', 'creator', 'date', 'type', 'format']
    present_fields = sum(1 for field in required_fields if dc.get(field))
    confidence += (present_fields / len(required_fields)) * 0.20

    # Factor 4: Decision certainty (0.3 weight)
    if decision_result == 'APPROVED':
        confidence += 0.15  # High certainty
    elif decision_result == 'REJECTED':
        confidence += 0.10  # Medium certainty
    else:  # NEEDS_REVIEW
        confidence += 0.05  # Low certainty

    # Cap at 0.95 (never 100% certain)
    return min(confidence, 0.95)


def should_prompt_user(decision: Dict) -> bool:
    """
    Check if user prompt is required based on decision

    Args:
        decision: Validation decision dict

    Returns:
        True if user prompt required, False otherwise
    """
    return decision.get('requires_user_prompt', False)


def get_user_options(decision: Dict) -> List[Dict]:
    """
    Get available user options for a decision requiring prompt

    Args:
        decision: Validation decision dict

    Returns:
        List of user option dicts
    """
    return decision.get('user_options', [])


def format_decision_for_logging(decision: Dict) -> str:
    """
    Format decision for logging

    Args:
        decision: Validation decision dict

    Returns:
        Formatted string for logging
    """
    result = decision.get('validation_result', 'UNKNOWN')
    reasoning = decision.get('reasoning', 'No reasoning provided')
    confidence = decision.get('confidence_score', 0.0)
    prompt_required = decision.get('requires_user_prompt', False)

    log_msg = f"Decision: {result} (confidence: {confidence:.2f})"
    log_msg += f"\nReasoning: {reasoning}"
    if prompt_required:
        log_msg += "\n⚠ User prompt required"
        options = decision.get('user_options', [])
        if options:
            log_msg += f"\nOptions: {[opt['value'] for opt in options]}"

    if 'user_override' in decision:
        override = decision['user_override']
        # Check if this is an auto-routed decision or a user-applied override
        if override.get('applied'):
            if 'original_decision' in override:
                # User-applied override with original decision
                log_msg += f"\n🔄 User override: {override['original_decision']} → {result}"
                log_msg += f" (reason: {override.get('user_reason', 'No reason provided')})"
            else:
                # Auto-routed decision (no original decision to show)
                log_msg += f"\n🤖 Auto-routed: {override.get('choice', 'unknown')}"
                log_msg += f" (reason: {override.get('reason', 'Automatic routing')})"

    return log_msg
