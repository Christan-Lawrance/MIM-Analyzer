import logging
logger = logging.getLogger(__name__)

import os
from dotenv import load_dotenv
from pathlib import Path
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient


try:
    logger.info("Starting configuration loading process")
    load_dotenv()
    
    class Config:
        credential = DefaultAzureCredential()
        client = SecretClient(vault_url="https://MIM-Analyzer-Vault.vault.azure.net", credential=credential)
        MONGO_URI = client.get_secret("MONGO-URI").value
        MONGO_DB_NAME = client.get_secret("MONGO-DB").value
        AZURE_OPENAI_ENDPOINT = client.get_secret("AZURE-OPENAI-ENDPOINT").value
        AZURE_OPENAI_API_KEY = client.get_secret("AZURE-OPENAI-API-KEY").value
        AZURE_OPENAI_VERSION = client.get_secret("AZURE-OPENAI-VERSION").value
        BASE_DIR = Path(os.getenv('BASE_DIR'))
        DEBUG = os.getenv('DEBUG')
    logger.info("Configuration class initialized successfully using Azure Key Vault")

except Exception as e:
    logger.critical(f"Critical error during configuration setup: {str(e)}")

