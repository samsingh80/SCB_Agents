import os
import json
import requests
import logging
from sap import xssec
from fastapi import HTTPException
import jwt
from flask import request, jsonify
from functools import wraps

logger = logging.getLogger(__name__)


def get_xsuaa_credentials(vcap_services):
    print(f"VCAP_SERVICES: {vcap_services}")
    vcap_services = json.loads(vcap_services)
    xsuaa = vcap_services["xsuaa"][0]["credentials"]
    xsuaa_clientid = xsuaa.get("clientid")
    xsuaa_clientsecret = xsuaa.get("clientsecret")
    xsuaa_authurl = xsuaa.get("url")
    xsuaa_appname = xsuaa.get("xsappname")

    if not xsuaa_clientid or not xsuaa_clientsecret or not xsuaa_authurl:
        raise ValueError("Missing XSUAA credentials in VCAP_SERVICES.")
    else:
        logger.info(
            "XSUAA credentials successfully retrieved from VCAP_SERVICES.")
        logger.debug(f"Client ID: {xsuaa_clientid}, Auth URL: {xsuaa_authurl}")
        uaa_credentials = {
            "clientid": xsuaa_clientid,
            "clientsecret": xsuaa_clientsecret,
            "url": xsuaa_authurl,
            "xsappname": xsuaa_appname
        }
    return uaa_credentials


def verify_jwt_token(token, uaa_credentials, required_scope=None):
    try:
        # Decode without verification first to see what scopes are present
        decoded = jwt.decode(token, options={"verify_signature": False})
        logger.info(f"JWT scopes: {decoded.get('scope', [])}")

        # TEMPORARY FIX v1.0.159: Allow uaa.resource for client_credentials flow
        # This enables external systems (Joule, SAP Build) to access the API
        token_scopes = decoded.get('scope', [])
        grant_type = decoded.get('grant_type', '')

        if 'uaa.resource' in token_scopes and grant_type == 'client_credentials':
            logger.info(
                "Client credentials token with uaa.resource scope - allowing access for external systems")
            logger.info(f"Client ID: {decoded.get('client_id', 'unknown')}")
            # Return a minimal security context for external clients
            return {
                'client_id': decoded.get('client_id', 'external_client'),
                'grant_type': 'client_credentials',
                'scopes': token_scopes,
                'external_access': True
            }

        # Create security context for normal user tokens
        security_context = xssec.create_security_context(
            token, uaa_credentials)

        # Check if user has at least one of the standard scopes
        xsappname = uaa_credentials.get('xsappname', '')
        has_user_scope = security_context.check_scope(f"{xsappname}.User")
        has_analyst_scope = security_context.check_scope(
            f"{xsappname}.Analyst")
        has_admin_scope = security_context.check_scope(
            f"{xsappname}.Administrator")

        if not (has_user_scope or has_analyst_scope or has_admin_scope):
            logger.warning(
                f"Token missing required role scopes. Available scopes: {decoded.get('scope', [])}")
            raise HTTPException(
                status_code=403, detail="Forbidden: User must have User, Analyst, or Administrator role")

        logger.info(f"Token verified successfully. User has valid role.")
        return security_context
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(status_code=401, detail=f"Unauthorized: {str(e)}")


def require_auth(f):
    """
    Flask decorator to enforce XSUAA JWT authentication and scope check on endpoints.
    - Expects 'Authorization: Bearer <token>' header in the request.
    - Uses global 'uaa_xsuaa_credentials' (must be set in the main app) for verification.
    - Returns 401 if header is missing/invalid, 403 if token is invalid or lacks required scope.
    - On success, calls the wrapped endpoint.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        from flask import current_app
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authorization header missing or invalid'}), 401
        token = auth_header.replace('Bearer ', '', 1)
        # Get credentials from Flask app context
        uaa_credentials = getattr(current_app, 'uaa_xsuaa_credentials', None)
        if not uaa_credentials:
            return jsonify({'error': 'XSUAA credentials not configured'}), 500
        try:
            verify_jwt_token(token, uaa_credentials)
        except HTTPException as e:
            return jsonify({'error': str(e.detail)}), e.status_code
        return f(*args, **kwargs)
    return decorated
