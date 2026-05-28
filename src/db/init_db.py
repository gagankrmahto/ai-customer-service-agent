import argparse
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "agent_data.db")


def _load_redhat_seed_data():
    try:
        from db.redhat_seed_data import REDHAT_KB_SAMPLES, REDHAT_TICKET_SAMPLES
    except ImportError:
        from redhat_seed_data import REDHAT_KB_SAMPLES, REDHAT_TICKET_SAMPLES
    return REDHAT_KB_SAMPLES, REDHAT_TICKET_SAMPLES


def _seed_kb(c, kb_samples):
    c.execute("SELECT count(*) FROM kb")
    kb_count = c.fetchone()[0]
    inserted = 0
    if kb_count == 0:
        for title, content, category, tags in kb_samples:
            c.execute(
                "INSERT INTO kb(title, content, category, tags) VALUES(?, ?, ?, ?)",
                (title, content, category, tags),
            )
            inserted += 1
    return kb_count, inserted


def _seed_tickets(c, ticket_samples):
    c.execute("SELECT count(*) FROM tickets")
    ticket_count = c.fetchone()[0]
    inserted = 0
    if ticket_count == 0:
        for (
            name,
            email,
            subject,
            body,
            priority,
            status,
        ) in ticket_samples:
            c.execute(
                """
                INSERT INTO tickets(customer_name, customer_email, subject, body, priority, status)
                VALUES(?, ?, ?, ?, ?, ?)
                """,
                (name, email, subject, body, priority, status),
            )
            inserted += 1
    return ticket_count, inserted


def init_db():
    """Initialize the database with tables and Red Hat demo data when empty."""
    kb_samples, ticket_samples = _load_redhat_seed_data()

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute(
        """
    CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        customer_email TEXT NOT NULL,
        subject TEXT NOT NULL,
        body TEXT,
        status TEXT DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'closed', 'pending')),
        priority TEXT DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )"""
    )

    c.execute(
        """
    CREATE VIRTUAL TABLE IF NOT EXISTS kb USING fts5(
        title,
        content,
        category,
        tags
    )"""
    )

    kb_count, kb_inserted = _seed_kb(c, kb_samples)
    ticket_count, tickets_inserted = _seed_tickets(c, ticket_samples)

    conn.commit()
    conn.close()

    from tools.tickets import cleanup_duplicate_tickets

    removed = cleanup_duplicate_tickets()

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT count(*) FROM tickets WHERE status='open'")
    open_tickets = c.fetchone()[0]
    c.execute("SELECT count(*) FROM kb")
    total_kb = c.fetchone()[0]
    conn.close()

    print(f"Database initialized successfully at {DB_PATH}")
    if kb_inserted > 0:
        print(f"Added {kb_inserted} Red Hat knowledge base entries")
    else:
        print(f"Knowledge base already contains {kb_count} entries; no KB seed performed.")
    if tickets_inserted > 0:
        print(f"Added {tickets_inserted} sample support tickets")
    elif ticket_count > 0:
        print(f"Tickets table already has {ticket_count} row(s); no ticket seed performed.")
    if removed:
        print(f"Removed {removed} duplicate ticket(s)")
    print(f"KB articles: {total_kb} | Open tickets: {open_tickets}")


def reset_redhat_demo():
    """Wipe KB and tickets, then load Red Hat demo data (for live chat testing)."""
    kb_samples, ticket_samples = _load_redhat_seed_data()

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute(
        """
    CREATE TABLE tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        customer_email TEXT NOT NULL,
        subject TEXT NOT NULL,
        body TEXT,
        status TEXT DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'closed', 'pending')),
        priority TEXT DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )"""
    )

    c.execute(
        """
    CREATE VIRTUAL TABLE kb USING fts5(
        title,
        content,
        category,
        tags
    )"""
    )

    for title, content, category, tags in kb_samples:
        c.execute(
            "INSERT INTO kb(title, content, category, tags) VALUES(?, ?, ?, ?)",
            (title, content, category, tags),
        )

    for row in ticket_samples:
        c.execute(
            """
            INSERT INTO tickets(customer_name, customer_email, subject, body, priority, status)
            VALUES(?, ?, ?, ?, ?, ?)
            """,
            row,
        )

    conn.commit()
    conn.close()

    print(f"Red Hat demo database created at {DB_PATH}")
    print(f"  KB articles: {len(kb_samples)}")
    print(f"  Tickets: {len(ticket_samples)} (3 open, 1 in_progress, 1 closed)")


def reset_db():
    """Reset the database by dropping and recreating all tables."""
    reset_redhat_demo()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize or reset the agent database")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Reset and load Red Hat demo KB + sample tickets (recommended for testing)",
    )
    args = parser.parse_args()
    if args.demo:
        reset_redhat_demo()
    else:
        init_db()
