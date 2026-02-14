"""
A2A Authentication Module

Handles authentication and authorization for A2A protocol endpoints.
Integrates with SAP XSUAA for OAuth2 authentication.
"""

import os
from functools import wraps
from flask import request, jsonify

# Try to import XSUAA service, fallback if not available
try:
    from xsuaa_srv import get_token_info
    XSUAA_AVAILABLE = True
except ImportError:
    XSUAA_AVAILABLE = False
    print("Warning: XSUAA service not available. A2A authentication will be permissive in development.")

# Try to import logger_setup, fallback to basic logging if not available
try:
    from logger_setup import get_logger
    logger = get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)


# Configuration
A2A_ENABLED = os.getenv('A2A_ENABLED', 'true').lower() == 'true'
A2A_AUTH_REQUIRED = os.getenv('A2A_AUTH_REQUIRED', 'true').lower() == 'true'
A2A_DEV_MODE = os.getenv('A2A_DEV_MODE', 'false').lower() == 'true'

# List of authorized organizations for private registry
AUTHORIZED_ORGANIZATIONS = os.getenv('A2A_AUTHORIZED_ORGS', '').split(',')
if not AUTHORIZED_ORGANIZATIONS or AUTHORIZED_ORGANIZATIONS == ['']:
    # Default: allow all in development mode
    AUTHORIZED_ORGANIZATIONS = ['*'] if A2A_DEV_MODE else []


def is_a2a_enabled():
    """
    Check if A2A protocol is enabled.

    Returns:
        bool: True if A2A is enabled
    """
    return A2A_ENABLED


def is_internal_request():
    """
    Check if the request is from the internal API proxy.

    Internal requests are identified by:
    1. Coming from localhost/127.0.0.1
    2. Having X-Internal-Call header set by api_proxy
    3. Remote address is internal network (10.x.x.x, 172.16-31.x.x, 192.168.x.x)

    Returns:
        bool: True if request is internal
    """
    # Check for internal call header (set by api_proxy)
    if request.headers.get('X-Internal-Call') == 'true':
        logger.debug(
            "Request identified as internal via X-Internal-Call header")
        return True

    # Check remote address
    remote_addr = request.remote_addr

    # Localhost addresses
    if remote_addr in ['127.0.0.1', '::1', 'localhost']:
        logger.debug(
            f"Request identified as internal via localhost address: {remote_addr}")
        return True

    # Private network ranges (RFC 1918)
    if remote_addr:
        if remote_addr.startswith('10.') or \
           remote_addr.startswith('192.168.') or \
           any(remote_addr.startswith(f'172.{i}.') for i in range(16, 32)):
            logger.debug(
                f"Request identified as internal via private network address: {remote_addr}")
            return True

    return False


def validate_token(token):
    """
    Validate OAuth2 token using XSUAA.

    Args:
        token: OAuth2 bearer token

    Returns:
        dict: Token information if valid, None otherwise
    """
    if not XSUAA_AVAILABLE:
        logger.warning("XSUAA not available, token validation skipped")
        return {'org_id': 'dev-org', 'scopes': ['earningsai.read', 'earningsai.write']}

    try:
        token_info = get_token_info(request)
        if token_info:
            logger.info(
                f"Token validated for user: {token_info.get('user_name', 'unknown')}")
            return token_info
        return None
    except Exception as e:
        logger.error(f"Token validation error: {e}")
        return None


def is_authorized_org(token_info):
    """
    Check if the organization in the token is authorized for A2A access.

    Args:
        token_info: Decoded token information

    Returns:
        bool: True if organization is authorized
    """
    if A2A_DEV_MODE or '*' in AUTHORIZED_ORGANIZATIONS:
        return True

    org_id = token_info.get('org_id') or token_info.get('zone_id')

    if not org_id:
        logger.warning("No organization ID found in token")
        return False

    is_auth = org_id in AUTHORIZED_ORGANIZATIONS

    if not is_auth:
        logger.warning(f"Organization {org_id} not authorized for A2A access")

    return is_auth


def has_required_scope(token_info, required_scope):
    """
    Check if token has the required scope.

    Args:
        token_info: Decoded token information
        required_scope: Required scope string (e.g., 'earningsai.read')

    Returns:
        bool: True if token has required scope
    """
    if A2A_DEV_MODE:
        return True

    scopes = token_info.get('scope', [])
    if isinstance(scopes, str):
        scopes = scopes.split(' ')

    has_scope = required_scope in scopes

    if not has_scope:
        logger.warning(f"Token missing required scope: {required_scope}")

    return has_scope


def require_a2a_auth(required_scope='earningsai.read'):
    """
    Decorator to require A2A authentication for endpoints.

    INTERNAL REQUEST BYPASS:
    - Internal requests from api_proxy are automatically authorized
    - This allows backend proxy pattern to work without OAuth2 complexity
    - External requests still require full authentication

    Args:
        required_scope: OAuth2 scope required for this endpoint

    Returns:
        Decorated function

    Usage:
        @require_a2a_auth('earningsai.write')
        def protected_endpoint():
            return "Protected content"
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Check if A2A is enabled
            if not is_a2a_enabled():
                return jsonify({
                    'error': 'A2A protocol is not enabled',
                    'message': 'A2A_ENABLED environment variable must be set to true'
                }), 503

            # CRITICAL: Bypass auth for internal proxy calls
            if is_internal_request():
                logger.info(
                    f"A2A auth bypassed for internal call to {request.path}")
                # Add mock token info for internal calls
                request.a2a_token_info = {
                    'org_id': 'internal-proxy',
                    'user_name': 'api-proxy',
                    'scopes': ['earningsai.read', 'earningsai.write'],
                    'internal': True
                }
                return f(*args, **kwargs)

            # Skip auth if not required (development mode)
            if not A2A_AUTH_REQUIRED or A2A_DEV_MODE:
                logger.info(f"A2A auth skipped for {request.path} (dev mode)")
                # Add mock token info to request context for development
                request.a2a_token_info = {
                    'org_id': 'dev-org',
                    'user_name': 'dev-user',
                    'scopes': ['earningsai.read', 'earningsai.write']
                }
                return f(*args, **kwargs)

            # Extract token from Authorization header
            auth_header = request.headers.get('Authorization')
            if not auth_header:
                return jsonify({
                    'error': 'Unauthorized',
                    'message': 'Authorization header missing'
                }), 401

            if not auth_header.startswith('Bearer '):
                return jsonify({
                    'error': 'Unauthorized',
                    'message': 'Invalid Authorization header format. Expected: Bearer <token>'
                }), 401

            token = auth_header.split(' ')[1]

            # Validate token
            token_info = validate_token(token)
            if not token_info:
                return jsonify({
                    'error': 'Unauthorized',
                    'message': 'Invalid or expired token'
                }), 401

            # Check if organization is authorized
            if not is_authorized_org(token_info):
                return jsonify({
                    'error': 'Forbidden',
                    'message': 'Organization not authorized for A2A access',
                    'org_id': token_info.get('org_id', 'unknown')
                }), 403

            # Check required scope
            if not has_required_scope(token_info, required_scope):
                return jsonify({
                    'error': 'Forbidden',
                    'message': f'Missing required scope: {required_scope}',
                    'available_scopes': token_info.get('scope', [])
                }), 403

            # Add token info to request context
            request.a2a_token_info = token_info

            logger.info(
                f"A2A auth successful for {request.path} - org: {token_info.get('org_id')}")

            return f(*args, **kwargs)

        return decorated_function
    return decorator


def get_current_user_info():
    """
    Get information about the currently authenticated A2A user.

    Returns:
        dict: User information from token, or None if not authenticated
    """
    return getattr(request, 'a2a_token_info', None)


def check_rate_limit(user_id=None, limit=60):
    """
    Check rate limit for A2A requests.

    This is a basic implementation. For production, consider using
    Redis or a dedicated rate limiting service.

    Args:
        user_id: User or organization ID
        limit: Requests per minute limit

    Returns:
        tuple: (allowed: bool, remaining: int, reset_time: int)
    """
    # TODO: Implement proper rate limiting with Redis
    # For now, always allow in development
    if A2A_DEV_MODE:
        return True, limit, 0

    # Placeholder for rate limiting logic
    return True, limit, 0


# Configuration summary logging
def log_auth_config():
    """Log current authentication configuration."""
    logger.info("="*60)
    logger.info("A2A Authentication Configuration")
    logger.info("="*60)
    logger.info(f"A2A Enabled: {A2A_ENABLED}")
    logger.info(f"Auth Required: {A2A_AUTH_REQUIRED}")
    logger.info(f"Development Mode: {A2A_DEV_MODE}")
    logger.info(f"XSUAA Available: {XSUAA_AVAILABLE}")
    logger.info(f"Authorized Orgs: {len(AUTHORIZED_ORGANIZATIONS)} configured")
    logger.info(f"Internal Request Bypass: ENABLED")
    if A2A_DEV_MODE:
        logger.warning("⚠️  DEVELOPMENT MODE - Authentication is permissive!")
    logger.info("="*60)


# Log configuration on module load
log_auth_config()
