"""LangChain-style tool and database helper for the fake AI app."""

import sqlite3

from langchain.agents import Tool

_connection = sqlite3.connect(":memory:")


def fetch_user(user_id):
    cursor = _connection.cursor()
    cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
    return cursor.fetchone()


fetch_user_tool = Tool(
    name="fetch_user",
    func=fetch_user,
    description="Fetch a user by id.",
)
