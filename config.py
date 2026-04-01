# import logging
# logger = logging.getLogger(__name__)

# import os
# from dotenv import load_dotenv
# from pathlib import Path
# from azure.identity import DefaultAzureCredential
# from azure.keyvault.secrets import SecretClient


# try:
#     logger.info("Starting configuration loading process")
#     load_dotenv()
    
#     class Config:
#         credential = DefaultAzureCredential()
#         client = SecretClient(vault_url="https://MIM-Analyzer-Vault.vault.azure.net", credential=credential)
#         MONGO_URI = client.get_secret("MONGO-URI").value
#         MONGO_DB_NAME = client.get_secret("MONGO-DB").value
#         AZURE_OPENAI_ENDPOINT = client.get_secret("AZURE-OPENAI-ENDPOINT").value
#         AZURE_OPENAI_API_KEY = client.get_secret("AZURE-OPENAI-API-KEY").value
#         AZURE_OPENAI_VERSION = client.get_secret("AZURE-OPENAI-VERSION").value
#         BASE_DIR = Path(os.getenv('BASE_DIR'))
#         DEBUG = os.getenv('DEBUG')
#     logger.info("Configuration class initialized successfully using Azure Key Vault")

# except Exception as e:
#     logger.critical(f"Critical error during configuration setup: {str(e)}")


# config for server with Azure Key Vault
import logging
logger = logging.getLogger(__name__)

import os
from dotenv import load_dotenv
from pathlib import Path
from utils.keyvault import KeyVaultManager

try:
    logger.info("Starting configuration loading process")
    load_dotenv()
    
    # Initialize Key Vault
    # Set AZURE_KEY_VAULT_URL in environment or .env file
    vault_url = os.getenv('AZURE_KEY_VAULT_URL', 'https://MIM-Analyzer-Vault.vault.azure.net')
    kv_manager = KeyVaultManager(vault_url)
    
    # Check if Key Vault is available
    if kv_manager.is_available():
        logger.info("Using Azure Key Vault for secrets")
    else:
        logger.warning("Key Vault unavailable - using environment variable fallback")
    
    class Config:
        """Application configuration with Azure Key Vault integration."""
        
        # Non-sensitive settings
        BASE_DIR = Path(os.getenv('BASE_DIR', os.path.dirname(os.path.abspath(__file__))))
        # DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 'yes')
        DEBUG = os.getenv('DEBUG', 'False')

        # Sensitive settings from Key Vault with env fallback
        MONGO_URI = kv_manager.get_secret('MONGO-URI', fallback_env='MONGO_URI')
        MONGO_DB_NAME = kv_manager.get_secret('MONGO-DB', fallback_env='MONGO_DB')
        AZURE_OPENAI_ENDPOINT = kv_manager.get_secret('AZURE-OPENAI-ENDPOINT', fallback_env='AZURE_OPENAI_ENDPOINT')
        AZURE_OPENAI_API_KEY = kv_manager.get_secret('AZURE-OPENAI-API-KEY', fallback_env='AZURE_OPENAI_API_KEY')
        AZURE_OPENAI_VERSION = kv_manager.get_secret('AZURE-OPENAI-VERSION', fallback_env='AZURE_OPENAI_VERSION')
        
        @classmethod
        def validate(cls):
            """Validate that required configuration is present."""
            required = {
                'MONGO_URI': cls.MONGO_URI,
                'MONGO_DB_NAME': cls.MONGO_DB_NAME,
                'AZURE_OPENAI_ENDPOINT': cls.AZURE_OPENAI_ENDPOINT,
                'AZURE_OPENAI_API_KEY': cls.AZURE_OPENAI_API_KEY,
                'AZURE_OPENAI_VERSION': cls.AZURE_OPENAI_VERSION
            }
            missing = [k for k, v in required.items() if not v]
            if missing:
                raise ValueError(f"Missing required config: {', '.join(missing)}")
            return True
    
    # Validate on startup
    Config.validate()
    logger.info("Configuration initialized successfully with Azure Key Vault")

except Exception as e:
    logger.critical(f"Critical error during configuration setup: {str(e)}")
    raise