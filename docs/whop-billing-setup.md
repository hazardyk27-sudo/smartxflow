# SmartXFlow Whop billing
The existing bank-transfer flow stays live until checkout is explicitly enabled.
Whop account: SmartXFlow (biz_szAeCaaB91ZFIZ). The four fixed EUR plan IDs are in services/whop_billing.py.
No existing user rows, old license keys, engines or bank transfer endpoints are modified.

## Before activation
1. Apply migrations/2026_12_27_whop_memberships.sql using the project's normal approved migration process. It creates the dedicated RLS-protected entitlement table and service-role RPC. If the previously defined email-auth profile table is absent, it provisions that empty server-only table as a prerequisite; it never changes an existing profile table or legacy licenses.
2. In the SmartXFlow Whop dashboard, the account owner configures a server API key with the minimal checkout-configurations permission and a webhook for membership.updated (membership.activated can also be subscribed to). Pin dated API version 2026-12-16-2. Target: https://smartxflow.com/webhooks/whop.
3. Store SXF_WHOP_API_KEY and SXF_WHOP_WEBHOOK_SECRET in the protected web-service environment (never source control, chat, frontend, or logs). Generate SXF_WHOP_BINDING_SECRET independently using a cryptographically random 32-byte or longer secret; keep it stable, including across deployments. Leave SXF_WHOP_CHECKOUT_ENABLED=0.
4. Deploy the approved commit; verify signed test events and confirm they cannot change legacy profiles. Confirm database grants, actual event schema, account ownership, and all four checkout configurations in a sandbox or owner-authorized end-to-end test. Do not use real customers for tests.
5. After the site owner confirms readiness, enable checkout with SXF_WHOP_CHECKOUT_ENABLED=1 and restart only the web service. The pricing page switches to the EUR subscription cards. Existing active users are referred to Account to avoid overlapping purchases; plan changes are handled by support until a dedicated upgrade flow is implemented.

## Rollback
Set SXF_WHOP_CHECKOUT_ENABLED=0 and restart only the web service to restore legacy purchase controls; retain the webhook, credentials and entitlement table for existing Whop subscribers. Never drop the table or remove credentials as a normal rollback. Before first activation there are no Whop entitlements to preserve. Existing account membership data is not overwritten.

## Security
Server-selected plan and authenticated user metadata, verified signature/timestamp/account/version, monotonic membership updates, separate entitlement storage, no browser redirect grants. Unknown, trial, past-due, canceled and expired statuses cannot grant access. Public checkout links are not used as proof of payment. Supabase service role alone can write membership rows. Existing auth cache may delay changes up to 60 seconds across workers. Refund/dispute behavior must be checked against real Whop membership state before enabling sales. No production credentials or end-to-end Whop checkout are included in unit tests.
