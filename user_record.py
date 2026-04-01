 

from pymongo import MongoClient
# MongoDB connection details
MONGO_URI = "mongodb://localhost:27017/"  # Change if using MongoDB Atlas or remote
DB_NAME = "mim"            # Replace with your database name
COLLECTION_NAME = "user_details"
# Connect to MongoDB
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]
# Records to insert
users = [
    {"uid": "admin", "password": "admin@123", "roles": ["admin", "user"]},
]
# Insert multiple documents
result = collection.insert_many(users)
print(f"Inserted IDs: {result.inserted_ids}")
 
 