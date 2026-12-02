import os, psycopg2
conn = psycopg2.connect(os.environ["DATABASE_URL"])
with conn, conn.cursor() as c:
    c.execute(open("schema.sql").read())
print("Database tables ready.")
