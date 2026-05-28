import sqlite3
import sqlite3 as sqlite
import os
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "../db/agent_data.db")


def _kb_columns(cursor) -> List[str]:
    cursor.execute("PRAGMA table_info(kb)")
    return [col[1] for col in cursor.fetchall()]


def count_kb_entries() -> int:
    """Return total number of knowledge base articles."""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT count(*) FROM kb")
        count = c.fetchone()[0]
        conn.close()
        return count
    except sqlite3.Error as e:
        print(f"Database error in count_kb_entries: {e}")
        return 0


def list_kb_entries(limit: int = 100) -> List[Dict[str, str]]:
    """
    List knowledge base articles (newest first by rowid).

    Args:
        limit: Maximum number of entries to return

    Returns:
        List of article dicts with title, content, and optional category/tags
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        columns = _kb_columns(c)

        if "category" in columns and "tags" in columns:
            c.execute(
                "SELECT title, content, category, tags FROM kb ORDER BY rowid DESC LIMIT ?",
                (limit,),
            )
            rows = c.fetchall()
            conn.close()
            return [
                {
                    "title": row[0],
                    "content": row[1],
                    "category": row[2] or "",
                    "tags": row[3] or "",
                }
                for row in rows
            ]

        c.execute(
            "SELECT title, content FROM kb ORDER BY rowid DESC LIMIT ?",
            (limit,),
        )
        rows = c.fetchall()
        conn.close()
        return [{"title": row[0], "content": row[1]} for row in rows]
    except sqlite3.Error as e:
        print(f"Database error in list_kb_entries: {e}")
        return []


def search_kb(query: str, top_k: int = 5) -> List[Dict[str, str]]:
    """
    Search the knowledge base using Full Text Search (FTS5).
    
    Args:
        query (str): The search query
        top_k (int): Maximum number of results to return
        
    Returns:
        List[Dict[str, str]]: List of dictionary objects with 'title' and 'content' keys
    """
    query = (query or "").strip()
    if not query:
        return list_kb_entries(top_k)

    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        columns = _kb_columns(c)

        if "category" in columns:
            c.execute(
                "SELECT title, content, category, tags FROM kb WHERE kb MATCH ? ORDER BY rank LIMIT ?",
                (query, top_k),
            )
            rows = c.fetchall()
            conn.close()
            return [
                {
                    "title": row[0],
                    "content": row[1],
                    "category": row[2] or "",
                    "tags": row[3] or "",
                }
                for row in rows
            ]

        c.execute(
            "SELECT title, content FROM kb WHERE kb MATCH ? LIMIT ?",
            (query, top_k),
        )
        rows = c.fetchall()
        conn.close()
        return [{"title": row[0], "content": row[1]} for row in rows]
        
    except sqlite3.Error as e:
        print(f"Database error in search_kb: {e}")
        return []
    except Exception as e:
        print(f"Unexpected error in search_kb: {e}")
        return []

def add_kb_entry(title: str, content: str) -> bool:
    """
    Add a new entry to the knowledge base.
    
    Args:
        title (str): The title/topic of the KB entry
        content (str): The content/answer for the entry
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO kb(title, content) VALUES(?, ?)", (title, content))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"Database error in add_kb_entry: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error in add_kb_entry: {e}")
        return False

def add_kb_entry_with_category(title: str, content: str, category: str = "General", tags: str = "") -> bool:
    """
    Add a new entry to the knowledge base with category and tags.
    
    Args:
        title (str): The title/topic of the KB entry
        content (str): The content/answer for the entry
        category (str): Category for the entry
        tags (str): Tags for the entry
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Check if advanced schema exists
        c.execute("PRAGMA table_info(kb)")
        columns = [col[1] for col in c.fetchall()]
        
        if 'category' in columns and 'tags' in columns:
            # New schema with category and tags
            c.execute("INSERT INTO kb(title, content, category, tags) VALUES(?, ?, ?, ?)", 
                     (title, content, category, tags))
        else:
            # Old schema - just title and content
            c.execute("INSERT INTO kb(title, content) VALUES(?, ?)", (title, content))
            
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"Database error in add_kb_entry_with_category: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error in add_kb_entry_with_category: {e}")
        return False

def get_all_kb_entries() -> List[Dict[str, str]]:
    """Retrieve all knowledge base entries (alias for list_kb_entries with no cap)."""
    return list_kb_entries(limit=10_000)
