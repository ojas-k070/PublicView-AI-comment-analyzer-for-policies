from pymongo import MongoClient

# Connect to your local MongoDB
client = MongoClient("mongodb://127.0.0.1:27017/")
db = client["sih_project"]
policies_col = db["Policies"]

# Clear all comments from every scheme
result = policies_col.update_many({}, { "$set": { "comments": [] } })

print(f"Success! Cleared comments from {result.modified_count} schemes.")
print("You can now delete this script and restart App.py.")