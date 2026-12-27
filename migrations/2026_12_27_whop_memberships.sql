-- Provision the existing email-auth profile contract only if it is absent.
-- Existing installations keep their profile rows, grants and policies unchanged.
-- The backend creates profiles lazily from authenticated Supabase identities.
DO $profile$
BEGIN
    IF to_regclass('public.users') IS NULL THEN
        CREATE TABLE public.users (
            id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
            email TEXT UNIQUE NOT NULL,
            display_name TEXT,
            fcm_token TEXT,
            plan TEXT NOT NULL DEFAULT 'core',
            subscription_status TEXT NOT NULL DEFAULT 'inactive',
            subscription_started_at TIMESTAMPTZ,
            subscription_expires_at TIMESTAMPTZ,
            migrated_from_license TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            deleted_at TIMESTAMPTZ,
            hard_delete_after TIMESTAMPTZ
        );
        ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
        REVOKE ALL ON public.users FROM anon, authenticated, PUBLIC;
        GRANT SELECT, INSERT, UPDATE, DELETE ON public.users TO service_role;
    END IF;
END
$profile$;

-- Additive Whop entitlement store. No modification of existing subscriptions.
CREATE TABLE IF NOT EXISTS public.sxf_whop_memberships (
    membership_id TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    whop_user_id TEXT NOT NULL,
    plan TEXT NOT NULL CHECK (plan IN ('core','pro')),
    active BOOLEAN NOT NULL DEFAULT FALSE,
    expires_at TIMESTAMPTZ,
    source_updated_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS sxf_whop_memberships_user_idx ON public.sxf_whop_memberships(user_id);
ALTER TABLE public.sxf_whop_memberships ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.sxf_whop_memberships FROM anon, authenticated, PUBLIC;
GRANT SELECT, INSERT, UPDATE ON public.sxf_whop_memberships TO service_role;

CREATE OR REPLACE FUNCTION public.sxf_apply_whop_membership(
  p_membership_id TEXT, p_user_id UUID, p_whop_user_id TEXT, p_plan TEXT,
  p_active BOOLEAN, p_expires_at TIMESTAMPTZ, p_source_updated_at TIMESTAMPTZ
) RETURNS VOID LANGUAGE SQL SECURITY INVOKER SET search_path = public AS $$
  INSERT INTO public.sxf_whop_memberships AS m
  (membership_id,user_id,whop_user_id,plan,active,expires_at,source_updated_at)
  VALUES (p_membership_id,p_user_id,p_whop_user_id,p_plan,p_active,p_expires_at,p_source_updated_at)
  ON CONFLICT (membership_id) DO UPDATE SET
    plan=EXCLUDED.plan,
    active=EXCLUDED.active AND m.user_id=EXCLUDED.user_id AND m.whop_user_id=EXCLUDED.whop_user_id,
    expires_at=EXCLUDED.expires_at,
    source_updated_at=EXCLUDED.source_updated_at
  WHERE EXCLUDED.source_updated_at > m.source_updated_at;
$$;
REVOKE ALL ON FUNCTION public.sxf_apply_whop_membership(TEXT,UUID,TEXT,TEXT,BOOLEAN,TIMESTAMPTZ,TIMESTAMPTZ) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.sxf_apply_whop_membership(TEXT,UUID,TEXT,TEXT,BOOLEAN,TIMESTAMPTZ,TIMESTAMPTZ) TO service_role;
