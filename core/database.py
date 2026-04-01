import logging
logger = logging.getLogger(__name__)

from pymongo import MongoClient
from config import Config
from pymongo.errors import PyMongoError


clients_by_region = {
    "APAC": ["Asahi", "Bluescope", "Capgemini - DEX", "Capgemini Internal Services", "Capgemini Technology Services India limited", "CIS BizOps", "CIS Fin ops Automation", "CIS HR India", "CIS Internal", "The Lottery Corporation (TLC)", "Toll"],
    "BNL": ["Action Service &amp; Distribution B.V.", "Alfa-college", "Capgemini Finland Oy", "Cargill", "Corbion", "DNB", "Eneco", "Kadaster", "MinBZ", "NL Shared Services (CGNL BV, CGOS, GS)", "PostNord", "TNO", "Universiteit Utrecht"],
    "DACH": ["Bayer", "Capgemini Global Hub", "Covestro", "Fresenius", "Media Saturn"],
    "NA": ["ACG", "AMFAM", "Anchor", "BBI", "Capgemini Global Hub", "Carnival", "CGNA", "Chanel", "Coca Cola (CCCBL)", "Coke Canada", "CMS", "Cona", "CSL", "DFJ", "Deluxe Entertainment", "Denbury", "eCompanyStore", "ETS (Educational Testing Service)", "Endurance", "Entergy", "Follett", "Footlocker", "Grainger", "Heartland Coca Cola (HCCBC)", "Hexion", "Hydro One", "IBAS", "Loreal", "RBC", "RHMC", "Sobeys", "Solventum", "TE Connectivity", "Technip", "Terumo", "TitleMax", "Topco", "Vantage", "Virgin Voyages", "Warner Brothers", "Wellbore", "Weyerhaeuser", "Zebra"],
    "Nordics": ["Capgemini Finland Oy", "Ellevio", "Eneco", "Ikano", "Neste Oil", "Nortura", "PostNord", "Suez", "YARA"],
    "SCE": ["ADC France", "Airbus", "ALE International", "Alfa-college", "Antalis", "AXA", "Bayer", "Campari", "CIS Internal", "DWP (Airbus)", "EPS Global", "Gefco", "LVMH", "ODIGO", "Saint Gobain", "Sequana", "ST Micro", "Suez", "VPK"],
    "UK": ["Anglian Water", "Brakes", "Burberry", "DLG", "HAL", "Matalan", "NRT", "Scottish Water"]
}


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            try:
                cls._instance = super().__new__(cls)
                cls._instance._initialize_db()
                logger.info("Database connection established successfully")
            except PyMongoError as e:
                logger.critical(f"Failed to initialize database connection: {str(e)}", exc_info=True)
            except Exception as e:
                logger.critical(f"Unexpected error during database initialization: {str(e)}", exc_info=True)
        return cls._instance

    def _initialize_db(self):
        try:
            self.client = MongoClient(Config.MONGO_URI)
            self.db = self.client[Config.MONGO_DB_NAME]
        except PyMongoError as e:
            logger.error(f"MongoDB connection failed: {str(e)}", exc_info=True)
        except Exception as e:
            logger.error(f"Unexpected error during MongoDB initialization: {str(e)}", exc_info=True)

    def _ensure_region_accounts_data(self):
        try:
            if "regions_accounts" not in self.db.list_collection_names() or self.db.regions_accounts.count_documents({}) == 0:
                logger.info("regions_accounts collection missing or empty. Inserting default data.")
                records = [{"region": region, "accounts": accounts} for region, accounts in clients_by_region.items()]
                self.db.regions_accounts.insert_many(records)
                logger.info("Default region accounts data inserted successfully.")
            else:
                logger.info("regions_accounts collection already exists and contains data.")
        except Exception as e:
            logger.error(f"Error ensuring region accounts data: {str(e)}", exc_info=True)


    @property
    def primary(self):
        try:
            logger.debug("Accessing primary_insights collection")
            return self.db.primary_insights
        except Exception as e:
            logger.error(f"Error accessing primary collection: {str(e)}", exc_info=True)

    @property
    def secondary(self):
        try:
            logger.debug("Accessing secondary_insights collection")
            return self.db.secondary_insights
        except Exception as e:
            logger.error(f"Error accessing secondary collection: {str(e)}", exc_info=True)

    @property
    def users(self):
        try:
            logger.debug("Accessing regions_accounts collection")
            return self.db.user_details
        except Exception as e:
            logger.error(f"Error accessing regions_accounts collection: {str(e)}", exc_info=True)


    @property
    def region_accounts(self):
        try:
            logger.debug("Accessing regions_accounts collection")
            return self.db.regions_accounts
        except Exception as e:
            logger.error(f"Error accessing regions_accounts collection: {str(e)}", exc_info=True)

try:
    db_client = Database()
except Exception as e:
    logger.critical(f"Failed to initialize database client: {str(e)}", exc_info=True)