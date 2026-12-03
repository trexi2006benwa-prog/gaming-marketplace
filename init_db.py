
import os
import psycopg2

conn = psycopg2.connect(os.environ["DATABASE_URL"])

with conn, conn.cursor() as c:
    # Run the existing database schema
    c.execute(open("schema.sql").read())

    # Add missing column to existing orders table
    c.execute("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ
        NOT NULL DEFAULT NOW()
    """)

print("Database tables ready.")
