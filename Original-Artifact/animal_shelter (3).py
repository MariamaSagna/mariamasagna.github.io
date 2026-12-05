from pymongo import MongoClient
from bson.objectid import ObjectId

class AnimalShelter(object):
    """ CRUD operations for the Animal collection in the AAC MongoDB database """

    def __init__(self, username, password):
        """
        Initializes the MongoClient connection using the provided credentials.
        Hardwired to target the 'aac' database and 'animals' collection locally.
        """
        # Connection Constants
        HOST = 'localhost'
        PORT = 27017
        DB = 'aac'
        COL = 'animals'
      
        # Establishing a secure client network link pointing to the admin auth source
        try:
            self.client = MongoClient(f'mongodb://{username}:{password}@{HOST}:{PORT}/?authSource=admin')
            self.database = self.client[DB]
            self.collection = self.database[COL]
            print("Successfully connected to the aac database.")
        except Exception as e:
            print(f"Failed to establish database connection network link: {e}")

    def create(self, data):
        """
        Implements the C (Create) in CRUD.
        Inserts a document dictionary into the specified MongoDB collection.
        
        Input: data -> Must be a valid Python dictionary object.
        Return: True if the insert call is acknowledged by the driver, else False.
        """
        if data is not None and isinstance(data, dict):
            try:
                insert_result = self.collection.insert_one(data)
                return insert_result.acknowledged
            except Exception as e:
                print(f"An exception occurred during data insertion: {e}")
                return False         
        else: 
            raise ValueError("Data parameter must be a non-empty Python dictionary.")

    def read(self, query=None):
        """
        Implements the R (Read) in CRUD.
        Queries documents from the collection using find() to support data cursors.
        
        Input: query -> Key/value lookup pair dictionary. Defaults to {} if empty.
        Return: A standard Python list containing all matched documents, or an empty list.
        """
        try:
            # If query is not provided, default to an empty dictionary to return all records
            cursor = self.collection.find(query if query is not None else {})
            
            # Completely unpack the matching cursor elements into a standard iterable list
            results_list = list(cursor)
            return results_list
        except Exception as e:
            print(f"An exception occurred during data query lookup: {e}")
            return []

    def update(self, query, update_data):
        """
        Implements the U (Update) in CRUD.
        Queries for and modifies document(s) within the collection using update_many().
        
        Input: query -> Key/value dictionary targeting documents to alter.
               update_data -> The modifications using MongoDB operators (e.g., {'$set': ...}).
        Return: Integer representing the number of objects successfully modified.
        """
        if query is not None and isinstance(query, dict) and update_data is not None and isinstance(update_data, dict):
            try:
                # Use update_many to change all rows matching the client-side filter
                update_result = self.collection.update_many(query, update_data)
                return update_result.modified_count
            except Exception as e:
                print(f"An exception occurred during data update execution: {e}")
                return 0
        else:
            raise ValueError("Both query and update_data parameters must be valid dictionaries.")

    def delete(self, query):
        """
        Implements the D (Delete) in CRUD.
        Queries for and removes document(s) from the collection using delete_many().
        
        Input: query -> Key/value dictionary mapping the target search criteria.
        Return: Integer representing the total number of objects removed from the collection.
        """
        if query is not None and isinstance(query, dict):
            try:
                # Use delete_many to clear matching entries securely
                delete_result = self.collection.delete_many(query)
                return delete_result.deleted_count
            except Exception as e:
                print(f"An exception occurred during data deletion execution: {e}")
                return 0
        else:
            raise ValueError("Query parameter must be a non-empty Python dictionary.")