import duckdb
from pathlib import Path
DB = Path(__file__).parent.parent/"data"/"dex.db"
con = duckdb.connect()  # in-memory DuckDB, no server
con.execute("INSTALL sqlite; LOAD sqlite;")  # extension that can read SQLite files
con.execute(
    f"ATTACH '{DB}' AS dex (TYPE SQLITE, READ_ONLY)"
)  # your Dex DB, read-only


def show(title, sql):
  print(f"\n=== {title} ===")
  print(con.sql(sql))  # DuckDB prints a nice table


show(
    "Who talks more?",
    """
    SELECT role,
           COUNT(*)                    AS messages,
           ROUND(AVG(LENGTH(content))) AS avg_chars
    FROM dex.messages
    GROUP BY role
""",
)

show(
    "Busiest day:",
    """
    SELECT CAST(CAST(created_at AS TIMESTAMP) + INTERVAL '5 hours 30 minutes' AS DATE) AS busy_date, COUNT(*) AS cnt
    FROM dex.messages
    GROUP BY busy_date
    ORDER BY cnt DESC
    LIMIT 1
""",
)

show(
    "Longest convo:",
    """
    SELECT session_id, COUNT(*) AS cnt
    FROM dex.messages
    GROUP BY session_id
    ORDER BY cnt DESC
    LIMIT 1
""",
)

show(
    "Night owl check :) -",
    """
    SELECT HOUR(CAST(created_at AS TIMESTAMP) + INTERVAL '5 hours 30 minutes') AS hrs,
           COUNT(*) AS cnt
    FROM dex.messages
    GROUP BY hrs
    ORDER BY cnt DESC
    LIMIT 1
""",
)

show(
    "Who's on my mind🥲",
    """
    SELECT COUNT(*) AS R_mentioned
    FROM dex.messages
    WHERE role = 'user'
      AND regexp_matches(COALESCE(content, ''), '(?i)\\bR\\b')
""",
)