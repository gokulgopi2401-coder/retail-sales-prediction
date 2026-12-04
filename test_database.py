
import database

try:
    version = database.test_connection()
    print("Neon PostgreSQL connection successful!")
    print(version)

    database.initialize_database()
    print("All 7 database tables created successfully!")

except Exception as error:
    print("Database connection failed:")
    print(error)
