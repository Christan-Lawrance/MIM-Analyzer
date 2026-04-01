
"""Microsoft Entra ID (Azure AD) SSO Authentication Module"""

import logging
import os
import msal
import requests
from functools import wraps
from flask import session, redirect, url_for, request

logger = logging.getLogger(__name__)


class EntraIDAuth:
    """Microsoft Entra ID SSO Authentication Handler"""

    def __init__(self):
        """Initialize Entra ID configuration from environment variables"""
        self.client_id = os.getenv('ENTRA_CLIENT_ID')
        self.client_secret = os.getenv('ENTRA_CLIENT_SECRET')
        self.tenant_id = os.getenv('ENTRA_TENANT_ID')
        self.redirect_uri = os.getenv('ENTRA_REDIRECT_URI')
        self.authority = os.getenv('ENTRA_AUTHORITY')

        # Validate configuration
        if not all([self.client_id, self.client_secret, self.tenant_id, self.redirect_uri]):
            logger.error("Missing Entra ID configuration in environment variables")
            raise ValueError("Incomplete Entra ID SSO configuration")

        # Define required scopes
        self.scope = ["User.Read"]

        logger.info("Entra ID SSO initialized successfully")

    def get_msal_app(self):
        """Create and return MSAL confidential client application"""
        return msal.ConfidentialClientApplication(
            self.client_id,
            authority=self.authority,
            client_credential=self.client_secret
        )

    def get_auth_url(self, state=None):
        """
        Generate authorization URL for user to sign in with Microsoft

        Args:
            state: Optional state parameter for CSRF protection

        Returns:
            Authorization URL string
        """
        msal_app = self.get_msal_app()
        auth_url = msal_app.get_authorization_request_url(
            scopes=self.scope,
            state=state or "",
            redirect_uri=self.redirect_uri
        )
        logger.info("Generated SSO authorization URL")
        return auth_url

    def acquire_token_by_auth_code(self, auth_code):
        """
        Exchange authorization code for access token

        Args:
            auth_code: Authorization code received from callback

        Returns:
            Token response dict or None on failure
        """
        try:
            msal_app = self.get_msal_app()
            result = msal_app.acquire_token_by_authorization_code(
                auth_code,
                scopes=self.scope,
                redirect_uri=self.redirect_uri
            )

            if "error" in result:
                logger.error(f"Token acquisition error: {result.get('error_description')}")
                return None

            logger.info("Successfully acquired access token")
            return result
        except Exception as e:
            logger.error(f"Exception during token acquisition: {str(e)}", exc_info=True)
            return None

    def get_user_info(self, access_token):
        """
        Fetch user information from Microsoft Graph API

        Args:
            access_token: Valid access token

        Returns:
            User info dict with email, name, etc. or None on failure
        """
        try:
            graph_url = "https://graph.microsoft.com/v1.0/me"
            headers = {'Authorization': f'Bearer {access_token}'}

            response = requests.get(graph_url, headers=headers, timeout=10)
            response.raise_for_status()

            user_data = response.json()
            logger.info(f"Retrieved user info for: {user_data.get('userPrincipalName')}")

            return {
                'email': user_data.get('mail') or user_data.get('userPrincipalName'),
                'name': user_data.get('displayName'),
                'given_name': user_data.get('givenName'),
                'surname': user_data.get('surname'),
                'upn': user_data.get('userPrincipalName'),
                'id': user_data.get('id')
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch user info from Graph API: {str(e)}", exc_info=True)
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching user info: {str(e)}", exc_info=True)
            return None

    def validate_user_access(self, user_info):
        """
        Validate if user should have access to the application
        You can customize this to check against specific groups, domains, etc.

        Args:
            user_info: User information dict from Graph API

        Returns:
            True if user is authorized, False otherwise
        """
        # Example: Check if user email is from allowed domain
        email = user_info.get('email', '').lower()

        # For now, allow all authenticated users
        # You can customize this logic:
        # - Check specific email domains: email.endswith('@capgemini.com')
        # - Query Azure AD groups via Graph API
        # - Check against your MongoDB users collection

        if not email:
            logger.warning("User has no email address")
            return False

        logger.info(f"User access validated for: {email}")
        return True

    def determine_user_role(self, user_info, users_collection=None):
        """
        Determine user role based on user info and database records

        Args:
            user_info: User information from Graph API
            users_collection: MongoDB users collection (optional)

        Returns:
            List of roles for the user
        """
        email = user_info.get('email', '').lower()
        upn = user_info.get('upn', '').lower()

        # Check if user exists in MongoDB with assigned roles
        if users_collection:
            # Look up by email or UPN
            db_user = users_collection.find_one({
                "$or": [
                    {"email": email},
                    {"email": upn},
                    {"uid": email},
                    {"uid": upn}
                ]
            })

            if db_user and 'roles' in db_user:
                logger.info(f"Found existing user roles for {email}: {db_user['roles']}")
                return db_user['roles']

        # Default role for SSO users not in database
        default_roles = ['user']
        logger.info(f"Assigning default roles to new SSO user {email}: {default_roles}")
        return default_roles


# Create singleton instance
entra_auth = EntraIDAuth()

