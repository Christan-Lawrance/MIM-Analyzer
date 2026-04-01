from pymongo import MongoClient
from config import Config
import os
import logging
logger = logging.getLogger(__name__)

client = MongoClient(Config.MONGO_URI)
db = client[Config.MONGO_DB_NAME]



clients_by_region = {
    "APAC": ["Asahi", "Bluescope", "Capgemini - DEX", "Capgemini Internal Services", "Capgemini Technology Services India limited", "CIS BizOps", "CIS Fin ops Automation", "CIS HR India", "CIS Internal", "The Lottery Corporation (TLC)", "Toll"],
    "BNL": ["Action Service &amp; Distribution B.V.", "Alfa-college", "Capgemini Finland Oy", "Cargill", "Corbion", "DNB", "Eneco", "Kadaster", "MinBZ", "NL Shared Services (CGNL BV, CGOS, GS)", "PostNord", "TNO", "Universiteit Utrecht"],
    "DACH": ["Bayer", "Capgemini Global Hub", "Covestro", "Fresenius", "Media Saturn"],
    "NA": ["ACG", "AMFAM", "Anchor", "BBI", "Capgemini Global Hub", "Carnival", "CGNA", "Chanel", "Coca Cola (CCCBL)", "Coke Canada", "CMS", "Cona", "CSL", "DFJ", "Deluxe Entertainment", "Denbury", "eCompanyStore", "ETS (Educational Testing Service)", "Endurance", "Entergy", "Follett", "Footlocker", "Grainger", "Heartland Coca Cola (HCCBC)", "Hexion", "Hydro One", "IBAS", "Loreal", "RBC", "RHMC", "Sobeys", "Solventum", "TE Connectivity", "Technip", "Terumo", "TitleMax", "Topco", "Vantage", "Virgin Voyages", "Warner Brothers", "Wellbore", "Weyerhaeuser", "Zebra"],
    "Nordics": ["Capgemini Finland Oy", "Ellevio", "Eneco", "Ikano", "Neste Oil", "Nortura", "PostNord", "Suez", "YARA"],
    "SCE": ["ADC France", "Airbus", "ALE International", "Alfa-college", "Antalis", "AXA", "Bayer", "Campari", "CIS Internal", "DWP (Airbus)", "EPS Global", "Gefco", "LVMH", "ODIGO", "Saint Gobain", "Sequana", "ST Micro", "Suez", "VPK"],
    "UK": ["Anglian Water", "Brakes", "Burberry", "DLG", "HAL", "Matalan", "NRT", "Scottish Water"]
}


try:
    if "regions_accounts" not in db.list_collection_names() or db.regions_accounts.count_documents({}) == 0:
        logger.info("regions_accounts collection missing or empty. Inserting default data.")
        records = [{"region": region, "accounts": accounts} for region, accounts in clients_by_region.items()]
        db.regions_accounts.insert_many(records)
        logger.info("Default region accounts data inserted successfully.")
    else:
        logger.info("regions_accounts collection already exists and contains data.")
except Exception as e:
            logger.error(f"Error ensuring region accounts data: {str(e)}", exc_info=True)
