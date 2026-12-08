
from sqlalchemy import text
from app.database import engine

with engine.connect() as connection:
    queries = {
        "database": "SELECT current_database()",
        "user": "SELECT current_user",
        "host": "SELECT inet_server_addr()",
        "port": "SELECT inet_server_port()",
        "search_path": "SHOW search_path",
        "vector_extension": """
            SELECT extname
            FROM pg_extension
            WHERE extname = 'vector'
        """,
        "vector_type": "SELECT to_regtype('vector')",
    }

    for name, query in queries.items():
        try:
            result = connection.execute(text(query)).scalar()
            print(f"{name}: {result}")
        except Exception as error:
            print(f"{name}: ERROR - {error}")
