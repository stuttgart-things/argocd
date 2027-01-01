# pgAdmin's settings (/etc/pgadmin/config_system.py). Values come from the
# environment of the Deployment.
import os

# OIDC only. In an emergency: kubectl exec and setup.py.
AUTHENTICATION_SOURCES = ['oauth2']
OAUTH2_AUTO_CREATE_USER = True
OAUTH2_CONFIG = [{
    'OAUTH2_NAME': 'oidc',
    'OAUTH2_DISPLAY_NAME': os.environ['OIDC_DISPLAY_NAME'],
    'OAUTH2_CLIENT_ID': os.environ['OIDC_CLIENT_ID'],
    'OAUTH2_CLIENT_SECRET': os.environ['OIDC_CLIENT_SECRET'],
    'OAUTH2_SERVER_METADATA_URL':
        os.environ['OIDC_ISSUER'] + '/.well-known/openid-configuration',
    'OAUTH2_SCOPE': os.environ['OIDC_SCOPES'],
    'OAUTH2_CHALLENGE_METHOD': 'S256',
    'OAUTH2_RESPONSE_TYPE': 'code',
    'OAUTH2_USERNAME_CLAIM': os.environ['OIDC_USERNAME_CLAIM'],
    # No role, no login.
    'OAUTH2_ADDITIONAL_CLAIMS': {
        os.environ['OIDC_ROLES_CLAIM']: [
            os.environ['OIDC_USER_ROLE'], os.environ['OIDC_ADMIN_ROLE']],
    },
    'OAUTH2_ROLE_CLAIM': os.environ['OIDC_ROLES_CLAIM'],
    'OAUTH2_ROLE_CLAIM_MAPPING': {
        os.environ['OIDC_ADMIN_ROLE']: 'Administrator'},
    # A user sees the shared servers in the groups named in this claim.
    # sync_servers.py names the group after the owner of the database.
    'OAUTH2_SERVER_GROUP_CLAIM': os.environ['OIDC_OWNERS_CLAIM'],
    'OAUTH2_ICON': 'fa-key',
    'OAUTH2_BUTTON_COLOR': '#2563eb',
}]

# Users type the database password of each connection. Nothing is stored.
ALLOW_SAVE_PASSWORD = False
ALLOW_SAVE_TUNNEL_PASSWORD = False
MASTER_PASSWORD_REQUIRED = False

ENABLE_PSQL = False
SUPPORT_SSH_TUNNEL = False
LLM_ENABLED = False
UPGRADE_CHECK_ENABLED = False

# The gateway's address changes, a cookie bound to it would log users out.
ENHANCED_COOKIE_PROTECTION = False
SESSION_COOKIE_SECURE = True
# Open connections count against the limit of the database. The first value is
# in seconds, the second in minutes.
USER_INACTIVITY_TIMEOUT = 60 * int(os.environ['IDLE_TIMEOUT_MINUTES'])
MAX_SESSION_IDLE_TIME = int(os.environ['IDLE_TIMEOUT_MINUTES'])
