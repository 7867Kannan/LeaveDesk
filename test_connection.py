from app.database import test_db_connection as check_database_connection


if __name__ == "__main__":
    if check_database_connection():
        print("PostgreSQL connection successful!")
    else:
        print("PostgreSQL connection failed!")