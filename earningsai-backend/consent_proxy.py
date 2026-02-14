"""
Consent Proxy - Separate blueprint for consent endpoints
Registered at root level (not under /api) to avoid HTTP/2 queueing issues
"""

from flask import Blueprint, request, jsonify
import time
from logger_setup import get_logger
from progress_streamer import ProgressStreamer

logger = get_logger()

# Create Blueprint - will be registered at /consent
consent_bp = Blueprint('consent', __name__)


@consent_bp.route('/respond', methods=['POST', 'OPTIONS'])
def consent_respond():
    """
    Handle user consent responses - non-blocking with stream notification.
    Separate from /api routes to avoid HTTP/2 connection queueing.

    This endpoint is accessed via:
    - UI: POST /consent/respond
    - Approuter: Routes to backend /consent/respond (NOT /api/consent/respond)
    - Flask: Handled by this blueprint
    """
    # Handle CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        return response, 200

    try:
        data = request.get_json()
        consent_id = data.get('consent_id')
        user_choice = data.get('user_choice')
        user_reason = data.get('user_reason', '')
        stream_id = data.get('stream_id')

        if not consent_id or not user_choice:
            return jsonify({'error': 'Missing consent_id or user_choice'}), 400

        logger.info(
            f"📝 Consent response received (separate route): {consent_id} -> {user_choice}, stream={stream_id}")

        # Update consent in database immediately
        from db_connection import get_db_connection
        from agents.consent_manager import ConsentManager

        try:
            db_connection = get_db_connection()
            consent_mgr = ConsentManager(db_connection)

            # Record user's response in database
            consent_mgr.record_user_response(
                consent_id=consent_id,
                user_choice=user_choice,
                user_reason=user_reason
            )

            db_connection.close()
            logger.info(f"✓ Consent recorded in database: {consent_id}")

        except Exception as db_error:
            logger.error(f"Failed to record consent in DB: {db_error}")
            # Continue - don't block the response

        # If stream_id provided, notify the waiting stream immediately
        if stream_id:
            try:
                ProgressStreamer.emit_event(stream_id, {
                    'type': 'user_consent_received',
                    'consent_id': consent_id,
                    'user_choice': user_choice,
                    'timestamp': time.time()
                })
                logger.info(f"✓ Consent event queued for stream: {stream_id}")
            except Exception as stream_error:
                logger.error(f"Failed to queue consent event: {stream_error}")
                # Don't fail the request if stream notification fails
        else:
            logger.warning(
                "⚠️ No stream_id provided - consent won't be immediately detected")

        # Return immediately
        return jsonify({
            'status': 'accepted',
            'message': 'Consent recorded'
        }), 202

    except Exception as e:
        logger.error(f"Consent response error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


def register_consent_routes(app):
    """Register consent routes at root level (not under /api)"""
    app.register_blueprint(consent_bp, url_prefix='/consent')
    logger.info("✓ Consent routes registered at /consent (separate from /api)")
