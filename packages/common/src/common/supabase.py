"""Supabase client factory.

Every Python service uses the service-role key (server-side, bypasses RLS).
The dashboard uses the anon key client-side, which is set up separately
in `dashboard/lib/supabase.ts`.
"""
from __future__ import annotations

from functools import lru_cache

from supabase import Client, create_client

from common.config import get_settings


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """Return a memoized Supabase client configured with the service role key.

    The service role key bypasses Row Level Security — it MUST stay
    server-side. Never instantiate this in code that ships to a browser.
    """
    s = get_settings()
    return create_client(s.supabase_url, s.supabase_service_role_key)
