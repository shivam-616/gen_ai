import sqlite3
import os

# Define the absolute path to your embeddings database file
db_path = r"C:\Users\shiva\AppData\Roaming\io.datasette.llm\io.datasette.llm.db"

print(f"Checking database at: {db_path}\n")

if not os.path.exists(db_path):
    print("❌ Error: File not found! Did you run the 'llm embed-multi' command yet?")
    exit()

try:
    # Connect to the SQLite database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Fetch tables list
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"📁 Tables found in database: {tables}")

    # 2. Fetch total embedded issue count
    if "embeddings" in tables:
        cursor.execute("SELECT count(*) FROM embeddings;")
        count = cursor.fetchone()[0]
        print(f"🔢 Total rows embedded: {count}")

        # 3. Print out the top 3 sample entries
        print("\n👀 Previewing first 3 embedded issues:")
        cursor.execute("SELECT id, collection_id, content FROM embeddings LIMIT 3;")
        for row in cursor.fetchall():
            item_id, collection, content = row
            # Snip content if it's too long for cleaner output
            preview = content if len(content) < 80 else f"{content[:80]}..."
            print(f" - [Coll: {collection}] ID: {item_id} -> Description: {preview}")
    else:
        print("⚠ The 'embeddings' table does not exist yet.")

    conn.close()

except sqlite3.Error as e:
    print(f"❌ Database error: {e}")
