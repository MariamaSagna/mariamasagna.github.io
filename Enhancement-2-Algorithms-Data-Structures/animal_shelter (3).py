# Name: Mariama Sagna
# Course: CS-499 Computer Science Capstone
# Updated AnimalShelter CRUD module.
# Uses environment variables for database credentials and adds MongoDB
# aggregation pipelines to filter, project, sort, and group data on the server.

import os
from pymongo import MongoClient
from bson.objectid import ObjectId


class AnimalShelter(object):
    """CRUD and aggregation operations for the animals collection in MongoDB."""

    def __init__(self, username=None, password=None):
        # Pull database credentials from environment variables so they are not hardcoded in the file.
        # Falls back to local defaults if environment variables are not set.
        USER = username or os.environ.get('DB_USER', 'aacuser')
        PASS = password or os.environ.get('DB_PASS', 'mariama')
        HOST = os.environ.get('DB_HOST', 'localhost')
        PORT = int(os.environ.get('DB_PORT', 27017))
        DB = 'aac'
        COL = 'animals'

        # Use an encrypted mongodb+srv:// URI if provided, otherwise connect to local MongoDB
        mongo_uri = os.environ.get('MONGO_URI')
        if not mongo_uri:
            mongo_uri = f'mongodb://{USER}:{PASS}@{HOST}:{PORT}/?authSource=admin'

        # Connect to MongoDB and select the AAC database and animals collection
        try:
            self.client = MongoClient(mongo_uri)
            self.database = self.client[DB]
            self.collection = self.database[COL]
            print("Successfully connected to the aac database.")
        except Exception as e:
            # Print a generic message so sensitive server details are not exposed
            print("Could not connect to the database. Check your connection settings.")

    def create(self, data):
        # Inserts a single animal document (dictionary) into the collection
        if data is not None and isinstance(data, dict):
            try:
                insert_result = self.collection.insert_one(data)
                return insert_result.acknowledged
            except Exception as e:
                print(f"Error inserting data: {e}")
                return False
        else:
            raise ValueError("Data parameter must be a non-empty Python dictionary.")

    def read(self, query=None):
        # Basic find() query kept for backward compatibility
        try:
            cursor = self.collection.find(query if query is not None else {})
            return list(cursor)
        except Exception as e:
            print(f"Error reading data: {e}")
            return []

    def read_pipeline(self, query=None):
        # Uses a MongoDB aggregation pipeline to handle filtering, column selection,
        # and sorting on the database server instead of pulling everything into Python first.
        try:
            pipeline = [
                # Step 1: Filter documents based on the rescue profile query
                {"$match": query if query is not None else {}},
                # Step 2: Drop _id and return only the fields the dashboard actually uses
                {"$project": {
                    "_id": 0,
                    "animal_id": 1,
                    "name": 1,
                    "animal_type": 1,
                    "breed": 1,
                    "sex_upon_outcome": 1,
                    "age_upon_outcome_in_weeks": 1,
                    "location_lat": 1,
                    "location_long": 1
                }},
                # Step 3: Sort matching animals by age (youngest to oldest)
                {"$sort": {"age_upon_outcome_in_weeks": 1}}
            ]
            return list(self.collection.aggregate(pipeline))
        except Exception as e:
            print(f"Error running aggregation pipeline: {e}")
            return []

    def get_breed_counts(self, query=None):
        # Uses an aggregation pipeline to group and count breeds directly in MongoDB
        # instead of calculating value_counts() in Pandas for the pie chart.
        try:
            pipeline = [
                # Step 1: Filter documents to match the active rescue profile
                {"$match": query if query is not None else {}},
                # Step 2: Group by breed name and count how many animals are in each group
                {"$group": {"_id": "$breed", "count": {"$sum": 1}}},
                # Step 3: Sort from highest count to lowest count
                {"$sort": {"count": -1}},
                # Step 4: Rename _id to breed so Plotly can read it cleanly
                {"$project": {"_id": 0, "breed": "$_id", "count": 1}}
            ]
            return list(self.collection.aggregate(pipeline))
        except Exception as e:
            print(f"Error getting breed counts: {e}")
            return []

    def update(self, query, update_data):
        # Updates all documents matching the query dictionary
        if query is not None and isinstance(query, dict) and update_data is not None and isinstance(update_data, dict):
            try:
                update_result = self.collection.update_many(query, update_data)
                return update_result.modified_count
            except Exception as e:
                print(f"Error updating data: {e}")
                return 0
        else:
            raise ValueError("Both query and update_data must be valid dictionaries.")

    def delete(self, query):
        # Deletes all documents matching the query dictionary
        if query is not None and isinstance(query, dict):
            try:
                delete_result = self.collection.delete_many(query)
                return delete_result.deleted_count
            except Exception as e:
                print(f"Error deleting data: {e}")
                return 0
        else:
            raise ValueError("Query parameter must be a non-empty Python dictionary.")