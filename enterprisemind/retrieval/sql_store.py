"""PostgreSQL access. The LLM NEVER writes SQL - it only picks an intent.
Every query is fixed, parameterized, and scoped to the logged-in user's own id.
"""
import re
from contextlib import closing

import psycopg2
import psycopg2.extras

import config


def _query(sql: str, params: tuple = ()) -> list[dict]:
    with closing(psycopg2.connect(**config.PG, options="-c search_path=technova,public")) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            return [dict(r) for r in cur.fetchall()]


def list_people(role: str) -> list[dict]:
    """For the demo 'login' dropdown only. Real apps get the id from the auth session."""
    if role == "customer":
        return _query("SELECT customer_id AS id, full_name AS name FROM customers ORDER BY customer_id")
    return _query("SELECT employee_id AS id, full_name AS name FROM employees ORDER BY employee_id")


def get_orders(customer_id: str, order_id: str | None = None) -> list[dict]:
    """Order + shipment + payment status from the customer-safe view."""
    if order_id:
        return _query(
            "SELECT * FROM customer_order_overview WHERE customer_id = %s AND order_id = %s",
            (customer_id, order_id),
        )
    return _query(
        "SELECT * FROM customer_order_overview WHERE customer_id = %s ORDER BY order_date DESC LIMIT 5",
        (customer_id,),
    )


def get_tickets(customer_id: str, ticket_id: str | None = None) -> list[dict]:
    if ticket_id:
        return _query(
            "SELECT * FROM customer_ticket_overview WHERE customer_id = %s AND ticket_id = %s",
            (customer_id, ticket_id),
        )
    return _query(
        "SELECT * FROM customer_ticket_overview WHERE customer_id = %s ORDER BY created_at DESC LIMIT 5",
        (customer_id,),
    )


def get_leave_balance(employee_id: str) -> list[dict]:
    return _query(
        """SELECT employee_id, full_name, department, designation,
                  annual_leave_total, annual_leave_used,
                  annual_leave_total - annual_leave_used AS annual_leave_remaining,
                  sick_leave_total, sick_leave_used,
                  sick_leave_total - sick_leave_used AS sick_leave_remaining
           FROM employees WHERE employee_id = %s""",
        (employee_id,),
    )


def extract_ids(*texts: str) -> tuple[str | None, str | None]:
    """Find an order id (ORD1002) and ticket id (TKT2008) in the question text."""
    def find(pattern):
        for t in texts:
            m = re.search(pattern, t, re.I)
            if m:
                return m.group(0).upper()
        return None
    return find(r"ORD\d{4}"), find(r"TKT\d{4}")


def fetch(intent: str, user_id: str, order_id: str | None, ticket_id: str | None):
    """Returns (view_name, rows). `user_id` always comes from the session, never from the question."""
    if intent == "orders":
        return "customer_order_overview", get_orders(user_id, order_id)
    if intent == "tickets":
        return "customer_ticket_overview", get_tickets(user_id, ticket_id)
    if intent == "leave_balance":
        return "employees", get_leave_balance(user_id)
    return "", []


def rows_to_text(rows: list[dict]) -> str:
    """Turn DB rows into plain 'key: value' text the LLM can read and cite."""
    return "\n---\n".join(
        "\n".join(f"{k}: {v}" for k, v in r.items() if v is not None) for r in rows
    )
