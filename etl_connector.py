import os
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()

PDNS_USER = os.getenv("PDNS_USER")
PDNS_PASS = os.getenv("PDNS_PASS")
BASE_URL = os.getenv("PDNS_BASE")
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

# Connect to MongoDB
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]
collection = db[COLLECTION_NAME]

# Example domains / endpoints
domains = ["example.com", "python.org", "github.com"]

# Check if credentials exist
USE_MOCK = not (PDNS_USER and PDNS_PASS)

if not USE_MOCK:
    from pypdns import PyPDNS
    pdns_client = PyPDNS(BASE_URL, auth=(PDNS_USER, PDNS_PASS))
    print("🔐 Using real CIRCL API")
else:
    import json
    print("🟢 Using mock data")

def extract(domain):
    if USE_MOCK:
        # Load fake data from local JSON file
        mock_data = [
            {"rrname": domain, "rrtype": "A", "rdata": "192.0.2.1", "count": 5,
             "time_first": 1633024800, "time_last": 1635616800}
        ]
        return mock_data
    else:
        try:
            records = list(pdns_client.query(domain))
            return records
        except Exception as e:
            print(f"❌ Error fetching {domain}: {e}")
            return []

def transform(records):
    transformed = []
    for item in records:
        transformed.append({
            "domain": item.get("rrname"),
            "record_type": item.get("rrtype"),
            "ip": item.get("rdata"),
            "count": item.get("count"),
            "first_seen": datetime.fromtimestamp(item.get("time_first", 0)),
            "last_seen": datetime.fromtimestamp(item.get("time_last", 0)),
            "ingested_at": datetime.now()
        })
    return transformed

def load(data):
    if data:
        result = collection.insert_many(data)
        print(f"📥 Inserted {len(result.inserted_ids)} records")
    else:
        print("⚠️ No data to insert")

def main():
    print("🚀 Starting CIRCL Passive DNS ETL Pipeline...")
    for domain in domains:
        raw = extract(domain)
        transformed = transform(raw)
        load(transformed)
    print("🏁 ETL Completed Successfully")

if __name__ == "__main__":
    main()
