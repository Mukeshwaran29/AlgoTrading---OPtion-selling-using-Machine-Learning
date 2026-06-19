"""Setup PostgreSQL database for the trading platform."""
import psycopg2
import sys

DB_NAME = "option_selling_platform"

def main():
    try:
        # Connect to default 'postgres' database first
        conn = psycopg2.connect(
            host="localhost", dbname="postgres",
            user="postgres", password="Mukesh@2903", port=5432
        )
        conn.autocommit = True
        cur = conn.cursor()

        # Check version
        cur.execute("SELECT version()")
        print(f"Connected: {cur.fetchone()[0][:70]}...")

        # Create our database if it doesn't exist
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname='{DB_NAME}'")
        exists = cur.fetchone()
        if not exists:
            cur.execute(f"CREATE DATABASE {DB_NAME}")
            print(f"Created database: {DB_NAME}")
        else:
            print(f"Database already exists: {DB_NAME}")

        cur.close()
        conn.close()
        print("Database setup complete!")
        return True

    except psycopg2.OperationalError as e:
        print(f"Failed to connect to PostgreSQL: {e}")
        print("\nTroubleshooting:")
        print("  1. Is PostgreSQL running? (Check Services panel)")
        print("  2. Is the password required? Edit scripts/setup_db.py")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
