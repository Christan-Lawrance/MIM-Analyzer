"""Azure Key Vault utility for secure secret management."""

import logging
import os
from typing import Optional
from functools import lru_cache

logger = logging.getLogger(__name__)


class KeyVaultManager:
    """Manages Azure Key Vault connections and secret retrieval."""
    
    def __init__(self, vault_url: str):
        """
        Initialize Key Vault manager.
        
        Args:
            vault_url: Azure Key Vault URL (e.g., https://your-vault.vault.azure.net)
        """
        self.vault_url = vault_url
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize the Key Vault client with Azure credentials."""
        try:
            from azure.identity import DefaultAzureCredential
            from azure.keyvault.secrets import SecretClient
            
            credential = DefaultAzureCredential()
            self.client = SecretClient(vault_url=self.vault_url, credential=credential)
            logger.info(f"Key Vault client initialized: {self.vault_url}")
        except Exception as e:
            logger.error(f"Failed to initialize Key Vault client: {e}")
            self.client = None
    
    @lru_cache(maxsize=100)
    def get_secret(self, secret_name: str, fallback_env: Optional[str] = None) -> Optional[str]:
        """
        Get secret from Key Vault with environment variable fallback.
        
        Args:
            secret_name: Name of secret in Key Vault (use hyphens, e.g., 'MONGO-URI')
            fallback_env: Environment variable name to use if Key Vault fails
            
        Returns:
            Secret value or None
        """
        # Try Key Vault first
        if self.client:
            try:
                secret = self.client.get_secret(secret_name)
                logger.info(f"Retrieved secret from Key Vault: {secret_name}")
                return secret.value
            except Exception as e:
                logger.warning(f"Failed to get '{secret_name}' from Key Vault: {e}")
        
        # Fallback to environment variable
        if fallback_env:
            env_value = os.getenv(fallback_env)
            if env_value:
                logger.info(f"Using environment variable fallback: {fallback_env}")
                return env_value
            else:
                logger.error(f"Secret '{secret_name}' not found in Key Vault or environment")
        
        return None
    
    def is_available(self) -> bool:
        """Check if Key Vault is available and accessible."""
        if not self.client:
            return False
        try:
            # Try to list secrets as a health check
            list(self.client.list_properties_of_secrets())
            return True
        except:
            return False
