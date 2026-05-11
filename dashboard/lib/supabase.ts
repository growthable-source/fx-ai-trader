import { createClient } from "@supabase/supabase-js";

/**
 * Browser-safe Supabase client. Uses the anon key — Row Level Security
 * controls what's actually accessible. The service role key must NEVER
 * touch the dashboard.
 *
 * RLS is currently disabled on every table (see migration 0001). Re-enable
 * and add policies before exposing the dashboard publicly.
 */
const url = process.env.NEXT_PUBLIC_SUPABASE_URL!;
const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;

export const supabase = createClient(url, anonKey);
