# Name: Mariama Sagna
# Course: CS-499 Computer Science Capstone

import os
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError, OperationFailure
from bson.objectid import ObjectId

# Main database handler class that connects the Grazioso Salvare dashboard to MongoDB
# and manages CRUD operations, aggregation pipelines, indexing, validation, and security checks

class AnimalShelter(object):
    """CRUD, aggregation, and database management operations for the animals collection in MongoDB."""
    
    # List of MongoDB operators blocked to help prevent NoSQL injection
    BLOCKED_OPERATORS = ["$where", "$function", "$accumulator"]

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

    def check_query_safety(self, query):
        # Recursively checks incoming query dictionaries and blocks dangerous MongoDB operators
        if query is None:
            return {}
        if not isinstance(query, dict):
            raise ValueError("Query must be a valid Python dictionary.")

        for key, value in query.items():
            if key in self.BLOCKED_OPERATORS:
                raise ValueError(f"Blocked unsafe MongoDB operator: {key}")
            if isinstance(value, dict):
                self.check_query_safety(value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        self.check_query_safety(item)
        return query

    def setup_indexes(self):
        # Creates compound and ID indexes to speed up rescue filter queries
        try:
            # Compound index matching the fields used in our rescue filters
            # Ordered Equality -> Equality -> Equality -> Range (ESR rule)
            rescue_idx = self.collection.create_index(
                [
                    ("animal_type", ASCENDING),
                    ("sex_upon_outcome", ASCENDING),
                    ("breed", ASCENDING),
                    ("age_upon_outcome_in_weeks", ASCENDING)
                ],
                name="rescue_profile_idx"
            )

            # Single-field index on animal_id for faster lookups and updates
            id_idx = self.collection.create_index(
                [("animal_id", ASCENDING)],
                name="animal_id_idx"
            )

            # Return the names of the created indexes so the caller can confirm they were built
            return [rescue_idx, id_idx]
        except PyMongoError as e:
            # Catch MongoDB errors so the app does not crash, log the issue, and return an empty list
            print(f"Error creating indexes: {e}")
            return []

    def drop_custom_indexes(self):
        # Drops our custom indexes so we can test before/after query performance
        existing = self.collection.index_information()
        for name in ["rescue_profile_idx", "animal_id_idx"]:
            if name in existing:
                self.collection.drop_index(name)

    def get_scan_type(self, plan):
        # Helper to pull COLLSCAN or IXSCAN out of MongoDB's winningPlan output
        stage = plan.get("stage", "UNKNOWN")
        if stage == "COLLSCAN" or stage == "IXSCAN":
            return stage
        if "inputStage" in plan:
            return self.get_scan_type(plan["inputStage"])
        if "inputStages" in plan and len(plan["inputStages"]) > 0:
            return self.get_scan_type(plan["inputStages"][0])
        return stage

    def benchmark_query(self, query=None):
        # Runs MongoDB explain() to measure scan type, docs examined, and run time
        # Sanitize the query first to block any unsafe NoSQL operators
        safe_query = self.check_query_safety(query)
        try:
            # Ask MongoDB for the execution plan and performance metrics instead of just the results
            explain_data = self.collection.find(safe_query).explain()
            # Pull out the execution statistics and the winning query plan from the explain output
            stats = explain_data.get("executionStats", {})
            winning_plan = explain_data.get("queryPlanner", {}).get("winningPlan", {})
,
            # Return a clean summary dictionary for before/after indexing comparisons
            return {
                "scan_type": self.get_scan_type(winning_plan),        # COLLSCAN vs. IXSCAN
                "docs_returned": stats.get("nReturned", 0),           # Matching records found
                "docs_examined": stats.get("totalDocsExamined", 0),   # Total records scanned
                "keys_examined": stats.get("totalKeysExamined", 0),   # Index keys checked
                "time_ms": stats.get("executionTimeMillis", 0)        # Query run time in milliseconds
            }
        except PyMongoError as e:
            # Log any database errors and return an empty dictionary so the script does not crash
            print(f"Error running benchmark: {e}")
            return {}

    def setup_schema_validation(self):
        # Applies a $jsonSchema validator directly to the aac.animals collection
        # Enforces required fields and valid data types at the database layer
        schema = {
            "$jsonSchema": {
                "bsonType": "object",
                "required": [
                    "animal_id",
                    "animal_type",
                    "breed",
                    "sex_upon_outcome",
                    "age_upon_outcome_in_weeks"
                ],
                "properties": {
                    "animal_id": {"bsonType": "string"},
                    "name": {"bsonType": "string"},
                    "animal_type": {"bsonType": "string"},
                    "breed": {"bsonType": "string"},
                    "sex_upon_outcome": {"bsonType": "string"},
                    "age_upon_outcome_in_weeks": {
                        "bsonType": ["double", "int", "decimal"],
                        "minimum": 0
                    },
                    "location_lat": {
                        "bsonType": ["double", "int", "decimal"],
                        "minimum": -90,
                        "maximum": 90
                    },
                    "location_long": {
                        "bsonType": ["double", "int", "decimal"],
                        "minimum": -180,
                        "maximum": 180
                    }
                }
            }
        }

        try:
            # validationLevel="moderate" validates new inserts without breaking older records
            self.database.command(
                "collMod",
                "animals",
                validator=schema,
                validationLevel="moderate",
                validationAction="error"
            )
            print("MongoDB $jsonSchema validation is now enabled on aac.animals.")
            return True
        except OperationFailure as e:
            print(f"Could not enable schema validation: {e}")
            return False

    def create(self, data):
        # Inserts a single animal document (dictionary) into the collection
        if data is not None and isinstance(data, dict) and len(data) > 0:
            try:
                insert_result = self.collection.insert_one(data)
                return insert_result.acknowledged
            except Exception as e:
                print(f"Error inserting data: {e}")
                return False
        else:
            raise ValueError("Data parameter must be a non-empty Python dictionary.")

    def read(self, query=None):
        # Basic find() query kept for backward compatibility, now with NoSQL safety checks
        safe_query = self.check_query_safety(query)
        try:
            cursor = self.collection.find(safe_query)
            return list(cursor)
        except Exception as e:
            print(f"Error reading data: {e}")
            return []

    def read_pipeline(self, query=None):
        # Uses a MongoDB aggregation pipeline to handle filtering, column selection,
        # and sorting on the database server instead of pulling everything into Python first.
        safe_query = self.check_query_safety(query)
        try:
            pipeline = [
                # Step 1: Filter documents based on the rescue profile query
                {"$match": safe_query},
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
        safe_query = self.check_query_safety(query)
        try:
            pipeline = [
                # Step 1: Filter documents to match the active rescue profile
                {"$match": safe_query},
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
        # Updates matching documents while blocking empty queries and unsafe replacements
        if not isinstance(query, dict) or len(query) == 0:
            raise ValueError("Update query must be a non-empty dictionary.")
        if not isinstance(update_data, dict) or len(update_data) == 0:
            raise ValueError("Update data must be a non-empty dictionary.")

        # Make sure the update uses MongoDB operators like $set instead of overwriting the whole doc
        for key in update_data.keys():
            if not key.startswith("$"):
                raise ValueError("Update data must use MongoDB operators like '$set'.")

        safe_query = self.check_query_safety(query)
        try:
            update_result = self.collection.update_many(safe_query, update_data)
            return update_result.modified_count
        except Exception as e:
            print(f"Error updating data: {e}")
            return 0

    def delete(self, query):
        # Deletes matching documents while blocking empty {} queries to prevent wiping the collection
        if not isinstance(query, dict) or len(query) == 0:
            raise ValueError("Delete query must be a non-empty Python dictionary.")

        safe_query = self.check_query_safety(query)
        try:
            delete_result = self.collection.delete_many(safe_query)
            return delete_result.deleted_count
        except Exception as e:
            print(f"Error deleting data: {e}")
            return 0