import sqlite3
import sys

# Connect to SQLite database
try:
    db_name = sys.argv[1]
except IndexError:
    sys.exit("No database name provided")

conn = sqlite3.connect(db_name)

# Create a cursor object
cur = conn.cursor()

# Execute a SQL query to fetch all rows from mytable
cur.execute("SELECT * FROM mytable")

# Fetch all rows as a list of tuples
rows = cur.fetchall()

# Print all rows
for row in rows:
    print(row)

# Close connection
conn.close()
