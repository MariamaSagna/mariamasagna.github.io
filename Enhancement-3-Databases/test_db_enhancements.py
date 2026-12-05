c# Name: Mariama Sagna
# Course: CS-499 Computer Science Capstone
# Description: Test script for Milestone Four (Databases).
# Runs before/after index benchmarks, tests MongoDB $jsonSchema validation,
# and verifies NoSQL injection blocking and safe CRUD guardrails.

from animal_shelter import AnimalShelter

# Connect to the AAC MongoDB database
shelter = AnimalShelter()

# Water Rescue query used to test index performance
water_query = {
    "animal_type": "Dog",
    "sex_upon_outcome": "Intact Female",
    "breed": {"$in": ["Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"]},
    "age_upon_outcome_in_weeks": {"$gte": 26.0, "$lte": 156.0}
}

print("\n--- TEST 1: INDEXING BENCHMARK ---")
# Drop custom indexes first so we get a true unindexed baseline
shelter.drop_custom_indexes()
before = shelter.benchmark_query(water_query)
print("BEFORE Indexing:", before)

# Create our compound and animal_id indexes
indexes = shelter.setup_indexes()
print("Created Indexes:", indexes)

# Run the exact same query again to see the speedup
after = shelter.benchmark_query(water_query)
print("AFTER Indexing: ", after)


print("\n--- TEST 2: SCHEMA VALIDATION ---")
# Turn on server-side $jsonSchema validation
shelter.setup_schema_validation()

# Try inserting a bad record (missing breed, negative age, bad latitude)
bad_dog = {
    "animal_id": "BAD_TEST_01",
    "animal_type": "Dog",
    "sex_upon_outcome": "Intact Female",
    "age_upon_outcome_in_weeks": -5,
    "location_lat": 200.0,
    "location_long": -97.74
}
print("Bad insert allowed? (Expected False):", shelter.create(bad_dog))

# Try inserting a valid record, then delete it so the database stays clean
good_dog = {
    "animal_id": "CS499_TEST_01",
    "name": "TestDog",
    "animal_type": "Dog",
    "breed": "Labrador Retriever Mix",
    "sex_upon_outcome": "Intact Female",
    "age_upon_outcome_in_weeks": 50.0,
    "location_lat": 30.2672,
    "location_long": -97.7431
}
print("Valid insert allowed? (Expected True):", shelter.create(good_dog))
print("Cleaned up test record (Expected 1):", shelter.delete({"animal_id": "CS499_TEST_01"}))


print("\n--- TEST 3: SECURITY & SAFE CRUD CHECKS ---")
# Check 1: Block a $where NoSQL injection attempt
try:
    shelter.read({"$where": "this.age_upon_outcome_in_weeks > 0"})
    print("FAIL: $where was not blocked.")
except ValueError as e:
    print("PASS (Blocked $where):", e)

# Check 2: Block an empty delete({})
try:
    shelter.delete({})
    print("FAIL: Empty delete was not blocked.")
except ValueError as e:
    print("PASS (Blocked empty delete):", e)

# Check 3: Block an update missing $set
try:
    shelter.update({"animal_id": "CS499_TEST_01"}, {"name": "BadUpdate"})
    print("FAIL: Unsafe update was not blocked.")
except ValueError as e:
    print("PASS (Blocked unsafe update):", e)