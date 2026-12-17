"""
Keep Supabase's auto-generated Data API (PostgREST) away from Django's tables.

Supabase grants the `anon` and `authenticated` roles access to every table in
the `public` schema, which would let anyone holding the project's public key
read enquiries or user records over its REST API. Django talks to Postgres
directly and never needs those roles, so after every `migrate` we:

1. revoke all privileges on existing tables, sequences and functions from them,
2. revoke the default privileges for objects Django creates later, and
3. enable row level security on every table (with no policies), which also
   silences Supabase's security advisor. Table owners bypass RLS, so Django
   itself is unaffected.

On databases without these roles (local Postgres, CI, SQLite) nothing happens.
"""

import logging

from django.conf import settings
from django.db import connections

logger = logging.getLogger(__name__)

API_ROLES = ("anon", "authenticated")


def lock_down_data_api(using="default"):
    connection = connections[using]
    if connection.vendor != "postgresql":
        return []

    from psycopg import sql

    with connection.cursor() as cursor:
        cursor.execute("SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", [list(API_ROLES)])
        roles = [row[0] for row in cursor.fetchall()]
        if not roles:
            return []

        role_list = sql.SQL(", ").join(sql.Identifier(role) for role in roles)
        schema = sql.Identifier("public")
        for kind in ("TABLES", "SEQUENCES", "FUNCTIONS"):
            cursor.execute(
                sql.SQL("REVOKE ALL ON ALL {kind} IN SCHEMA {schema} FROM {roles}").format(
                    kind=sql.SQL(kind), schema=schema, roles=role_list
                )
            )
            cursor.execute(
                sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} REVOKE ALL ON {kind} FROM {roles}").format(
                    kind=sql.SQL(kind), schema=schema, roles=role_list
                )
            )

        cursor.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user "
            "AND NOT rowsecurity"
        )
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            cursor.execute(
                sql.SQL("ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY").format(
                    schema=schema, table=sql.Identifier(table)
                )
            )

    logger.info("Supabase Data API locked down for roles %s; RLS enabled on %d table(s).", roles, len(tables))
    return tables


def on_post_migrate(sender, using="default", **kwargs):
    if getattr(settings, "SUPABASE_LOCKDOWN", True):
        lock_down_data_api(using)
