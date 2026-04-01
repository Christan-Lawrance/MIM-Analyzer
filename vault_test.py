import logging
logger = logging.getLogger(__name__)

from pathlib import Path
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient


try:
    logger.info("Starting configuration loading process")
    
    class Config:
        credential = DefaultAzureCredential()
        client = SecretClient(vault_url="https://MIM-Analyzer-Vault.vault.azure.net", credential=credential)
        MONGO_URI = client.get_secret("MONGO-URI").value
        print("MONGO URI:", MONGO_URI)
        MONGO_DB_NAME = client.get_secret("MONGO-DB").value
        print("MONGO_DB_NAME:", MONGO_DB_NAME)
        AZURE_OPENAI_ENDPOINT = client.get_secret("AZURE-OPENAI-ENDPOINT").value
        print("AZURE_OPENAI_ENDPOINT:", AZURE_OPENAI_ENDPOINT)
        AZURE_OPENAI_API_KEY = client.get_secret("AZURE-OPENAI-API-KEY").value
        print("AZURE_OPENAI_API_KEY:", AZURE_OPENAI_API_KEY)
        AZURE_OPENAI_VERSION = client.get_secret("AZURE-OPENAI-VERSION").value
        print("AZURE_OPENAI_VERSION:", AZURE_OPENAI_VERSION)
        
    logger.info("Configuration class initialized successfully using Azure Key Vault")

except Exception as e:
    logger.critical(f"Critical error during configuration setup: {str(e)}")