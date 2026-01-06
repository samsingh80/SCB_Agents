import logging
import requests
import json
import os
from dotenv import load_dotenv

# Set up logger
logger = logging.getLogger('EarningsAnalysis')
logger.setLevel(logging.INFO)



# Step 1: Load environment variables from CF VCAP_SERVICES
def get_destination_service_credentials(vcap_services):
# Function common to both local and cloud environments
# Function to extract destination service credentials from VCAP_SERVICES
    # changes: SR: 5/6/25 - 
    vcap_services = json.loads(vcap_services)
    if not isinstance(vcap_services, dict):
        raise ValueError("VCAP_SERVICES could not be loaded as a dictionary.")
    # Directly access the 'destination' service
    destination_services = vcap_services.get('destination')
    if destination_services and isinstance(destination_services, list) and len(destination_services) > 0:
        creds = destination_services[0].get('credentials', {})
        if all([creds.get('url'), creds.get('clientid'), creds.get('clientsecret'), creds.get('uri')]):
            return {
                'dest_auth_url': creds['url'],
                'clientid': creds['clientid'],
                'clientsecret': creds['clientsecret'],
                'dest_base_url': creds['uri']
            }
    else:
        logger.info("VCAP_SERVICES not found in environment")
        return None


# Step 2: Generate Token for Destination Services
def generate_token(uri, client_id, client_secret):
    response = requests.post(uri, data={'grant_type': 'client_credentials'}, auth=(client_id, client_secret))
    response.raise_for_status()
    logger.info("OAuth token generated successfully.")
    # logger.info(f"Token: {response.json()['access_token']}")
    return response.json()['access_token']

# Step 3: Get Hana DataBase Details by passing Service Name
def fetch_destination_details(uri, name, token):
    url = f"{uri}/destination-configuration/v1/destinations/{name}"
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(url, headers=headers)
    # response.raise_for_status()
    return response.json()

# Step 4: Extract HANA connection details
def extract_hana_credentials(config):
    dc = config.get('destinationConfiguration', {})
    url = dc.get('URL', '')
    # Remove http:// or https:// if present
    address = url.replace("https://", "").replace("http://", "")
    return {
        'address': address,
        'user': dc.get('User'),
        'password': dc.get('Password'),
        'port': dc.get('Port'),
        'schema': dc.get('schema')
    }

# Step 4b: Extract HANA credentials directly from VCAP_SERVICES binding
def get_hana_service_credentials(vcap_services):
    """Extract HANA credentials directly from VCAP_SERVICES binding"""
    if not vcap_services:
        logger.warning("No VCAP_SERVICES provided")
        return None

    try:
        vcap = json.loads(vcap_services) if isinstance(vcap_services, str) else vcap_services
        
        # Try both 'hana-cloud' (for hana-td services like DBADMIN/DBDEV) and 'hana' (for hdi-shared)
        hana_services = vcap.get('hana-cloud', [])
        if not hana_services:
            hana_services = vcap.get('hana', [])

        if not hana_services:
            logger.warning("No HANA service found in VCAP_SERVICES (checked both 'hana-cloud' and 'hana')")
            return None

        # Get the first HANA service binding
        hana_creds = hana_services[0].get('credentials', {})

        logger.info(f"Extracted HANA credentials from service binding: host={hana_creds.get('host')}")

        return {
            'address': hana_creds.get('host'),
            'port': hana_creds.get('port', '443'),
            'user': hana_creds.get('user'),
            'password': hana_creds.get('password'),
            'schema': hana_creds.get('schema', 'EARNINGSAI_ECOSYSTEM')
        }
    except Exception as e:
        logger.error(f"Error extracting HANA service credentials: {e}")
        return None

# Step 4c: Extract AI Core credentials directly from VCAP_SERVICES binding
def get_aicore_service_credentials(vcap_services):
    """Extract AI Core credentials directly from VCAP_SERVICES binding"""
    if not vcap_services:
        logger.warning("No VCAP_SERVICES provided")
        return None

    try:
        vcap = json.loads(vcap_services) if isinstance(vcap_services, str) else vcap_services
        aicore_services = vcap.get('aicore', [])

        if not aicore_services:
            logger.warning("No AI Core service found in VCAP_SERVICES")
            return None

        # Get the first AI Core service binding
        aicore_creds = aicore_services[0].get('credentials', {})

        logger.info(f"Extracted AI Core credentials from service binding: url={aicore_creds.get('serviceurls', {}).get('AI_API_URL')}")

        return {
            'aic_base_url': aicore_creds.get('serviceurls', {}).get('AI_API_URL'),
            'aic_auth_url': aicore_creds.get('url'),
            'clientid': aicore_creds.get('clientid'),
            'clientsecret': aicore_creds.get('clientsecret'),
            'resource_group': 'default',  # Default resource group
            'ORCHESTRATION_SERVICE_URL': None  # Will be set separately if needed
        }
    except Exception as e:
        logger.error(f"Error extracting AI Core service credentials: {e}")
        return None

# Step 5: Extract AI Core connection details
def extract_aicore_credentials(config):
    dc = config.get('destinationConfiguration', {})
    return {
        'aic_base_url': dc.get('URL', 'url'),
        'clientid': dc.get('clientId', 'ClientId'),
        'clientsecret': dc.get('clientSecret', 'ClientSecret'),
        'aic_auth_url': dc.get('tokenServiceURL'),
        'resource_group': dc.get('resourceGroup'),
        'ORCHESTRATION_SERVICE_URL': dc.get('ORCHESTRATION_SERVICE_URL')
   }
# Step 6: Extract CAP Credentials
def extract_cap_credentials(config):
    dc = config.get('destinationConfiguration', {})
    return {
        'cap_base_url': dc.get('URL', 'url'),
        'cap_clientid': dc.get('clientId', 'ClientId'),
        'cap_clientsecret': dc.get('clientSecret', 'ClientSecret'),
        'cap_auth_url': dc.get('tokenServiceURL'),
        'resource_group': dc.get('resourceGroup')
    }
