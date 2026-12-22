# Production SQL pack (read-only)

Queries Felipe runs in the Supabase SQL Editor for project `fulfqkirtownxnrtbayc`. Agents do not run them. Production facts come only from these results.

## Rules

- One statement per block. The editor shows only the last result, so run each block on its own.
- Every block starts with `select`. If a block does not start with `select`, do not run it; it is not from this pack.
- No write statements anywhere in this file: nothing here inserts, updates, deletes, creates, alters, drops, grants or revokes. No block has a `with` clause, `select ... into`, `for update` or `for share`.
- The only functions called are catalog readers (`pg_get_userbyid`, `pg_get_functiondef`, `pg_get_function_result`, `pg_get_viewdef`, `pg_get_triggerdef`, `aclexplode`, `to_regclass`, the `has_*_privilege` family) and plain SQL functions (`count`, `string_agg`, `coalesce`, `length`, `unnest`, `max`, `now`). None of them changes anything. A block that calls `set_config`, `nextval`, `setval`, `cron.*`, `net.*`, `dblink*`, `lo_*`, `pg_terminate_backend`, `pg_cancel_backend` or any function in `public` is not from this pack; do not run it.
- Counts and names only. No block returns emails, user ids, coordinates of people, tokens or message text. Do not add `select *` on a table that holds personal data.
- Paste results back as text (CSV or the table), with the Q number. A screenshot is fine when the result fits on one screen.
- Policy text (Q3, Q4, Q23), view text (Q16), function text (Q14) and cron commands (Q20) are definitions, and a definition can have an email address, a user id or a key typed into it. Read each result before pasting; replace any such value with `[redacted]` and say that you did.
- Before pasting a function body or a cron command, run the flag query first (Q13, Q19). If the flag is true, do not paste the text; say "flagged" and the object name. The flag is a pattern match and can miss a key, so also read the text before pasting: if it holds a long random string or a URL with a token in it, do not paste it.
- If a result shows a key, password or personal data by accident, do not paste, save or screenshot it. Report the Q number and the object name only.
- Run as the default editor role (`postgres`). The `has_*_privilege` functions test other roles without switching role.
- Catalog names that can differ by Postgres or Supabase version are marked "version note". If a block errors on a column name, paste the error text; that is a useful answer too.
- A result is evidence for the day it was run. Record the date beside it.

## A. Tables, RLS, policies, grants

### Q1. Tables and RLS on or off

```sql
select n.nspname as schema_name,
       c.relname as table_name,
       c.relrowsecurity as rls_on,
       c.relforcerowsecurity as rls_forced,
       (select count(*) from pg_policy p where p.polrelid = c.oid) as policy_count,
       pg_get_userbyid(c.relowner) as owner
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where c.relkind in ('r', 'p')
  and n.nspname = 'public'
order by 1, 2;
```

Good: every row has `rls_on = true`. A table with `rls_on = true` and `policy_count = 0` is closed to guests and signed-in users (only server-side code reaches it), which is right for server-only tables such as `otp_request_log` and `review_accounts`. Bad: any `rls_on = false`. Also compare the table list to the names in the audit context; an unknown table, or `user_profiles_backup` if it appears, is a finding until explained.

### Q2. Column names and types (no data)

```sql
select table_name, ordinal_position, column_name, data_type, is_nullable
from information_schema.columns
where table_schema = 'public'
order by table_name, ordinal_position;
```

Good: `retailers` shows id, name, created_at, email, is_active, latitude, longitude, province; any other column needs a note on what it holds. Use this result to write any later count query; do not guess column names.

### Q3. All policies on public tables

```sql
select tablename, policyname, permissive, roles, cmd, qual, with_check
from pg_policies
where schemaname = 'public'
order by tablename, cmd, policyname;
```

Good: `match_requests` has no INSERT policy. No policy lets a shopper INSERT, UPDATE or DELETE on `points_ledger`, `retailers`, `retailer_users`, `review_accounts`, `otp_request_log`. `scan_history` has no UPDATE or DELETE policy. `waitlist` has 0 policies. Shopper policies compare a user column to `auth.uid()`. Retailer policies go through `retailer_users`. Bad: `qual` or `with_check` of `true`; an UPDATE policy with a `qual` but a null `with_check`; a policy for `{public}` or `{anon}` on a table with personal data.

### Q4. Risky policies only

```sql
select schemaname, tablename, policyname, cmd, roles, qual, with_check
from pg_policies
where schemaname in ('public', 'storage')
  and (
        roles && array['public', 'anon']::name[]
     or coalesce(qual, '') in ('true', '(true)')
     or coalesce(with_check, '') in ('true', '(true)')
     or (coalesce(qual, '') || coalesce(with_check, '')) ilike '%user_metadata%'
  )
order by 1, 2, 3;
```

Good: few rows, each one a deliberate public read (for example active retailers) with a narrow `qual`. Bad: any row on a table with personal data; any INSERT, UPDATE, DELETE or ALL row for guests; any policy that trusts `user_metadata` (the user can edit it).

### Q5. Table grants to anon, authenticated, PUBLIC

```sql
select c.relname as object_name,
       c.relkind as kind,
       case when a.grantee = 0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end as grantee,
       string_agg(a.privilege_type, ', ' order by a.privilege_type) as privileges
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
cross join lateral aclexplode(c.relacl) a
where n.nspname = 'public'
  and c.relkind in ('r', 'p', 'v', 'm', 'f', 'S')
  and (a.grantee = 0 or pg_get_userbyid(a.grantee) in ('anon', 'authenticated'))
group by 1, 2, 3
order by 1, 3;
```

Good: `waitlist` has no row. Server-only tables (`otp_request_log`, `review_accounts`, the scan rate-limit table, any backup table) have no row for anon. Supabase's defaults often grant everything to both roles and rely on RLS, so a grant alone is not a hole when Q1 shows RLS on; it is a hole on a view (kind `v`) or on a table with RLS off. Bad: any grant to PUBLIC; TRUNCATE, REFERENCES or TRIGGER granted to anon on anything. `kind`: r = table, p = partitioned table, v = view, m = materialized view, f = foreign table, S = sequence. A sequence grant (USAGE, UPDATE) to anon is a hardening note unless guests insert into the table that uses it. A table whose ACL was never changed has a null ACL and shows no row here; Q6 is the test that counts. Version note: Postgres 17 adds a MAINTAIN privilege, which may appear in the list.

### Q6. What anon and authenticated can actually do per table

```sql
select c.relname as object_name,
       c.relkind as kind,
       has_table_privilege('anon', c.oid, 'SELECT') as anon_select,
       has_table_privilege('anon', c.oid, 'INSERT') as anon_insert,
       has_table_privilege('anon', c.oid, 'UPDATE') as anon_update,
       has_table_privilege('anon', c.oid, 'DELETE') as anon_delete,
       has_table_privilege('authenticated', c.oid, 'SELECT') as auth_select,
       has_table_privilege('authenticated', c.oid, 'INSERT') as auth_insert,
       has_table_privilege('authenticated', c.oid, 'UPDATE') as auth_update,
       has_table_privilege('authenticated', c.oid, 'DELETE') as auth_delete
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relkind in ('r', 'p', 'v', 'm')
order by 1;
```

Good: `waitlist` all false for anon. Every `true` is backed by a policy in Q3 that limits rows. Bad: `true` on a view or materialized view (RLS does not apply the same way, see Q15). A write `true` on a table with RLS on and no write policy in Q3 is blocked by RLS; note it as a hardening proposal (revoke), not a hole.

### Q7. Column-level grants

```sql
select c.relname as table_name,
       a.attname as column_name,
       case when x.grantee = 0 then 'PUBLIC' else pg_get_userbyid(x.grantee) end as grantee,
       x.privilege_type
from pg_attribute a
join pg_class c on c.oid = a.attrelid
join pg_namespace n on n.oid = c.relnamespace
cross join lateral aclexplode(a.attacl) x
where n.nspname = 'public'
  and c.relkind in ('r', 'p', 'v', 'm', 'f')
  and a.attnum > 0
  and not a.attisdropped
order by 1, 2, 3;
```

Good: either 0 rows (no column grants in use) or rows that list only safe columns. All grantees are shown, not only anon and authenticated. 0 rows means column limits are not used at all, so whatever Q6 allows covers every column.

### Q8. Can guests read retailers.email (open item)

```sql
select a.attname as column_name,
       has_column_privilege('anon'::name, a.attrelid, a.attname::text, 'SELECT') as anon_can_select,
       has_column_privilege('authenticated'::name, a.attrelid, a.attname::text, 'SELECT') as auth_can_select
from pg_attribute a
where a.attrelid = 'public.retailers'::regclass
  and a.attnum > 0
  and not a.attisdropped
order by a.attnum;
```

Good: `email` is false for anon and for authenticated. A table-wide SELECT grant makes every column true here. If `email` is true, read Q3 for `retailers`: if any SELECT policy applies to that role, the address is readable with the key that ships in the app. Then check Q14 for `get_nearby_retailers` and `get_retailers_by_province`: a definer function that returns the email column leaks it whatever the grants say.

### Q9. Default privileges for new objects

```sql
select pg_get_userbyid(d.defaclrole) as creating_role,
       n.nspname as schema_name,
       d.defaclobjtype as object_type,
       d.defaclacl as default_acl
from pg_default_acl d
left join pg_namespace n on n.oid = d.defaclnamespace
order by 1, 2, 3;
```

Read: `object_type` r = tables, S = sequences, f = functions. Supabase's stock setup gives anon and authenticated rights on every new table and function in `public`. If those rows are present, every new table needs RLS and every new function needs an explicit REVOKE in the same migration. That is a rule for reviewing migrations, not a fault by itself.

## B. Functions

### Q10. Every public function: definer flag, search_path, execute rights

```sql
select p.oid::regprocedure as function_signature,
       p.prosecdef as security_definer,
       p.proconfig as settings,
       pg_get_userbyid(p.proowner) as owner,
       has_function_privilege('anon', p.oid, 'EXECUTE') as anon_exec,
       has_function_privilege('authenticated', p.oid, 'EXECUTE') as auth_exec,
       p.proacl as acl
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public'
  and p.prokind in ('f', 'p')
order by 1;
```

Good: every definer function shows `search_path=""` inside `settings`. Expected execute rights (the target from the audit context; proven live so far only for `increment_api_usage`, `submit_shopper_reply` and `check_and_log_anon_scan`, status rows 33 and 44):

| Group | Functions | anon_exec | auth_exec |
|---|---|---|---|
| Server only (9) | award_match_points, award_scan_points, check_and_log_anon_scan, handle_new_user, increment_api_usage, invoke_webhook_notify_retailer, invoke_webhook_notify_waitlist, purge_user_personal_data, sweep_expired_match_requests | false | false |
| Signed-in only (3) | create_match_request, submit_shopper_reply, is_review_account | false | true |
| Anyone (3) | get_nearby_retailers, get_retailers_by_province, is_user_deleted | true | true |

Bad: a function not in the table and not explained (an extension installed in `public` can add some); a null `acl` (null means the default, which lets PUBLIC execute); `settings` null on a definer function; two rows with the same name and different arguments where only one was revoked.

### Q11. Functions a guest can call

```sql
select p.oid::regprocedure as function_signature,
       p.prosecdef as security_definer,
       pg_get_function_result(p.oid) as returns
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public'
  and p.prokind in ('f', 'p')
  and has_function_privilege('anon', p.oid, 'EXECUTE')
order by 1;
```

Good: exactly 3 rows: get_nearby_retailers, get_retailers_by_province, is_user_deleted. Check the arguments of `is_user_deleted`: if a guest can pass an email or user id and get true or false back, it tells a stranger whether that person had an account.

### Q12. Definer functions with a missing or non-empty search_path

```sql
select n.nspname as schema_name,
       p.oid::regprocedure as function_signature,
       p.proconfig as settings
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where p.prosecdef
  and n.nspname not in ('pg_catalog', 'information_schema')
  and not exists (
        select 1
        from unnest(coalesce(p.proconfig, array[]::text[])) as s(setting)
        where s.setting in ('search_path=""', 'search_path=')
  )
order by 1, 2;
```

Good: 0 rows in schema `public`. Rows in schemas Supabase owns (such as `auth`, `storage`, `extensions`, `vault`, `realtime`, `net`, `cron`; the set differs by project age) belong to the platform; list them, propose no change to them. A `public` function set to a safe non-empty path (for example `pg_catalog`) also shows here; report it as it is.

### Q13. Flag function bodies that may hold a secret (run before Q14)

```sql
select p.oid::regprocedure as function_signature,
       (pg_get_functiondef(p.oid) ~* '(eyJ[A-Za-z0-9_-]{10,}|sb_secret_|sb_publishable_|\mre_[A-Za-z0-9_]{16,}|bearer\s+[A-Za-z0-9]|''[A-Za-z0-9+/_=-]{32,}'')') as possible_inline_secret,
       (pg_get_functiondef(p.oid) ~* '(net\.http_|http_post|http_get)') as makes_http_call,
       (pg_get_functiondef(p.oid) ~* '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}') as holds_email_address,
       length(pg_get_functiondef(p.oid)) as definition_length
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public'
  and p.prokind in ('f', 'p')
order by 1;
```

Good: `possible_inline_secret` and `holds_email_address` false everywhere. If either is true, do not paste that body anywhere; report the function name and which flag. Check the two `invoke_webhook_*` functions first: they need a secret to call the edge functions, and where they read it from is unverified. A key typed into a function body is a finding: the proposal is to read it from Vault or a setting and rotate the key after the move. The flags test the full definition text, so they cover the `SET` clauses and SQL-standard bodies as well as quoted bodies. The secret pattern looks for JWT-shaped strings, Supabase and Resend key prefixes, a bearer value, and any quoted string of 32 or more key-like characters; a short or oddly shaped key can still slip past. This block returns flags and a length only, never the text.

### Q14. One function's full definition

```sql
select p.oid::regprocedure as function_signature,
       pg_get_functiondef(p.oid) as definition
from pg_proc p
where p.pronamespace = 'public'::regnamespace
  and p.prokind in ('f', 'p')
  and p.proname = 'get_nearby_retailers';
```

Change the name in the last line and run again for: `get_retailers_by_province`, `is_user_deleted`, `create_match_request`, `submit_shopper_reply`, `is_review_account`, `check_and_log_anon_scan`, then the rest of the Q10 list as the audit needs them. Only for functions Q13 did not flag, and read the text before pasting it: if it holds a key, a token, an email address or a user id, redact that value or do not paste. An overloaded name returns one row per signature. Good: public retailer functions return no email column and filter on `is_active`; signed-in functions take the user from `auth.uid()`, never from an argument; counters check and insert in one statement or under a lock.

## C. Views

### Q15. Views and their security_invoker setting

```sql
select n.nspname as schema_name,
       c.relname as view_name,
       c.relkind as kind,
       c.reloptions as options,
       pg_get_userbyid(c.relowner) as owner,
       has_table_privilege('anon', c.oid, 'SELECT') as anon_select,
       has_table_privilege('authenticated', c.oid, 'SELECT') as auth_select
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where c.relkind in ('v', 'm')
  and n.nspname = 'public'
order by 1, 2;
```

Good: each view readable by anon or authenticated has `security_invoker=true` (may display as `security_invoker=on` or `=1`) in `options`. Bad: null options on a view those roles can read; that view runs with its owner's rights and skips RLS on the tables under it. Materialized views (kind `m`) never apply RLS, so anon and authenticated should both be false. 0 rows means there are no views in `public`. Version note: `security_invoker` exists from Postgres 15; on an older version no view can have it.

### Q16. View definitions

```sql
select c.relname as view_name,
       pg_get_viewdef(c.oid, true) as definition
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where c.relkind in ('v', 'm')
  and n.nspname = 'public'
order by 1;
```

Good: column lists are explicit, no email or user id columns in a view guests can read. 0 rows means there are no views. Read each definition before pasting; redact any literal email address or id in it.

## D. Triggers

### Q17. Triggers on public, auth and storage tables

```sql
select n.nspname as schema_name,
       c.relname as table_name,
       t.tgname as trigger_name,
       t.tgenabled as enabled,
       pn.nspname || '.' || p.proname as calls_function,
       p.prosecdef as function_is_definer
from pg_trigger t
join pg_class c on c.oid = t.tgrelid
join pg_namespace n on n.oid = c.relnamespace
join pg_proc p on p.oid = t.tgfoid
join pg_namespace pn on pn.oid = p.pronamespace
where not t.tgisinternal
  and n.nspname in ('public', 'auth', 'storage')
order by 1, 2, 3;
```

Good: no trigger on `public.waitlist` (removed on 2026-12-15). `invoke_webhook_notify_waitlist` appears on no trigger at all (its only trigger, `on_waitlist_signup`, was the one dropped). `handle_new_user` and `invoke_webhook_notify_retailer` each appear only on the table they are meant for (which tables: confirm against the migrations; `handle_new_user` is normally on `auth.users`). Bad: any trigger that sends email or makes an HTTP call on a table guests can insert into. `enabled`: O = on, D = disabled, R = replica only, A = always. Triggers on `storage` tables that call `storage.*` functions belong to the platform.

### Q18. Event triggers

```sql
select evtname as event_trigger,
       evtevent as fires_on,
       evtenabled as enabled,
       evtfoid::regproc as calls_function,
       pg_get_userbyid(evtowner) as owner
from pg_event_trigger
order by 1;
```

Good: only Supabase's own, whose functions live in platform schemas such as `extensions` (names often start with `issue_` or `pgrst_`, but differ by project age). One that calls a function in `public` needs an explanation.

## E. Cron jobs

### Q19. Jobs, without the command text

```sql
select jobid,
       jobname,
       schedule,
       active,
       username,
       database,
       length(command) as command_length,
       (command ~* '(eyJ[A-Za-z0-9_-]{10,}|sb_secret_|\mre_[A-Za-z0-9_]{16,}|bearer\s|apikey|authorization|''[A-Za-z0-9+/_=-]{32,}'')') as possible_inline_secret
from cron.job
order by jobname;
```

Good: the 5 jobs the audit context names are present and `active = true`: hard-delete-job, cleanup-otp-log, cleanup-info-cache, cleanup-price-cache, cleanup-anon-rate-limits (and `cleanup-scan-rate-limits`, both seen in repo files 2026-12-15; confirm with Q19). These names are not confirmed against production: the status record calls the guest scan cleanup `cleanup-anon-rate-limits` and has it running hourly (rows 34, 35), so either name counts for that job; record the live names and schedules. `possible_inline_secret` false everywhere. Bad: a missing job (a retention promise in the privacy policy then has nothing behind it); an unknown job; a flagged command. Version note: `jobname` exists in pg_cron 1.3 and later.

### Q20. Command text for jobs that were not flagged

```sql
select jobname, schedule, command
from cron.job
where not (command ~* '(eyJ[A-Za-z0-9_-]{10,}|sb_secret_|\mre_[A-Za-z0-9_]{16,}|bearer\s|apikey|authorization|''[A-Za-z0-9+/_=-]{32,}'')')
order by jobname;
```

Good: each cleanup command deletes by an age that matches what the privacy policy and the repo files say for that job. Record the age found for each of the 5 jobs. A job that is in Q19 but not here was flagged; report its name only. Read each command before pasting it; if it holds a key, a token or a URL with a token in it, redact that value or report the job name only.

### Q21. Did the jobs run (last 7 days)

```sql
select j.jobname,
       d.status,
       count(*) as runs,
       max(d.start_time) as last_start
from cron.job_run_details d
join cron.job j on j.jobid = d.jobid
where d.start_time > now() - interval '7 days'
group by 1, 2
order by 1, 2;
```

Good: every job has recent `succeeded` rows and no `failed` rows. A job with no rows did not run in the window, or its run history was cleared. Do not select `return_message` or `command` from this table. Version note: `cron.job_run_details` exists in recent pg_cron only; if the block errors, paste the error.

## F. Storage

### Q22. Buckets

```sql
select id, name, public, file_size_limit, allowed_mime_types, created_at
from storage.buckets
order by name;
```

Good: 0 rows if the app stores no files, or every bucket has `public = false` unless it holds only public images, with a size limit and a mime list set. Version note: `file_size_limit` and `allowed_mime_types` exist on current Supabase Storage; if the block errors, run it with only `id, name, public`.

### Q23. Storage policies

```sql
select tablename, policyname, roles, cmd, qual, with_check
from pg_policies
where schemaname = 'storage'
order by tablename, cmd, policyname;
```

Good: 0 rows when there are no buckets (nothing is reachable). With buckets: each policy names a bucket and ties the path to `auth.uid()`. Bad: an INSERT policy for anon; a policy with no bucket condition.

### Q24. Object counts per bucket

```sql
select bucket_id, count(*) as objects
from storage.objects
group by 1
order by 1;
```

Good: counts match what the app is known to store. Counts only; do not list object names (paths can contain user ids).

## G. Extensions, roles, realtime, vault

### Q25. Extensions

```sql
select e.extname, e.extversion, n.nspname as schema_name
from pg_extension e
join pg_namespace n on n.oid = e.extnamespace
order by 1;
```

Good: only what the project uses (pg_cron for the jobs, pg_net if the webhook functions call it, plus the set Supabase installs by default). Bad: an extension installed in `public` whose functions guests can call (cross-check with Q11); `http`, `dblink` or `postgres_fdw` present with no known use. If `pg_graphql` is listed, the `/graphql/v1` endpoint lets a guest read the names of every table and column that anon has a grant on; that is another reason to revoke unused grants (Q5, Q6).

### Q26. Roles

```sql
select rolname, rolsuper, rolbypassrls, rolcanlogin, rolcreaterole
from pg_roles
where rolname not like 'pg\_%'
order by 1;
```

Good: only Supabase's standard roles (such as anon, authenticated, authenticator, service_role, postgres, dashboard_user, pgbouncer and `supabase_*` names; the exact set differs by project age). `anon` and `authenticated` show false in every flag column. Bad: a custom login role nobody can explain; `rolbypassrls = true` on anything beyond service_role and the platform admin roles.

### Q27. Tables broadcast over Realtime

```sql
select pubname, schemaname, tablename
from pg_publication_tables
order by 1, 2, 3;
```

Good: 0 rows, or only tables the app subscribes to, each with RLS on in Q1. Bad: a table with personal data published that the app does not listen to. Supabase Realtime reads the publication named `supabase_realtime`; Q40 shows whether that publication exists and whether it is set to all tables.

### Q28. Vault secret names (names only)

```sql
select name, created_at, updated_at
from vault.secrets
order by name;
```

Read: whether the webhook functions use Vault is unverified; this shows which secret names exist, if any. Never query `vault.decrypted_secrets` and never select the `secret` column. Version note: column names are from current Supabase Vault. If the block errors with "relation does not exist", Vault is not enabled; say so, and then Q13 matters more because the webhook secret must live somewhere.

## H. Auth, counts only

### Q29. User counts

```sql
select count(*) as total_users,
       count(*) filter (where email_confirmed_at is null) as unconfirmed,
       count(*) filter (where coalesce(encrypted_password, '') <> '') as with_password,
       count(*) filter (where banned_until is not null) as banned,
       count(*) filter (where deleted_at is not null) as soft_deleted
from auth.users;
```

Good: `with_password` equals the number of accounts meant to have a password (retailer dashboard users and review accounts; confirm in code how each signs in), no more. Shoppers sign in by email code and should have none. `unconfirmed` should be 0 or close to it; a large number is worth a look at how those accounts were created. Version note: these `auth.users` columns are from current Supabase Auth; if one is missing, paste the error.

### Q30. Sign-in methods in use

```sql
select provider, count(*) as identities
from auth.identities
group by 1
order by 1;
```

Good: only `email` (and `apple` only if Sign in with Apple has been added). An unexpected provider means a sign-in method is switched on in Auth settings that nobody reviewed.

### Q31. MFA enrolment

```sql
select factor_type, status, count(*) as factors
from auth.mfa_factors
group by 1, 2
order by 1, 2;
```

Read: 0 rows confirms the open finding that no dashboard user has a second factor. This becomes a pass only when every retailer user has a `verified` factor and the dashboard enforces it. Version note: `auth.mfa_factors` exists on current Supabase Auth; an error on the table name also means no MFA.

## I. Matcha-specific checks

### Q32. Do the named objects exist

```sql
select t.name,
       to_regclass('public.' || t.name) is not null as exists_in_public
from unnest(array[
  'retailers', 'retailer_users', 'match_requests', 'points_ledger', 'scan_history',
  'review_accounts', 'otp_request_log', 'waitlist', 'product_info_cache',
  'user_profiles_backup', 'review_access'
]) as t(name)
order by 1;
```

Read: the first 9 names should be true. `user_profiles_backup` is unverified; this answers whether it exists. `review_access` comes from an earlier design for the review store that was not found live; true or false, it feeds Q33. The tables behind `cleanup-price-cache` and `cleanup-anon-rate-limits` are not named here because their names are unconfirmed; find them in Q1. If `user_profiles_backup` is true, check its row in Q1 and Q6: a backup of profiles with RLS off or a grant to anon is a high finding.

### Q33. How the Matcha Review Store is hidden (open item)

```sql
select count(*) as stores_named_review,
       count(*) filter (where is_active) as active,
       count(*) filter (where is_active is not true) as not_active,
       count(*) filter (where latitude is null or longitude is null) as without_location,
       count(*) filter (where email is not null) as with_email
from public.retailers
where name ilike '%review%';
```

Read: how the store is hidden is unverified, so this records the facts as counts. Expected if `is_active` is the mechanism: `stores_named_review = 1`, `active = 0`, and Q14 shows both public retailer functions filter on `is_active`. `active = 1` means it is hidden some other way (a missing location, a check inside the functions, a separate table such as `review_access` in Q32) or not at all; settle that from the function bodies in Q14 and the `retailers` policies in Q3. The store's email was reported as NULL on 2026-12-05 (status row 32, a vendor report, not Felipe SQL), so `with_email = 0` is expected; 1 means an address is stored on that row. `stores_named_review = 0` means the store has another name; ask Felipe for the name, do not widen the query. More than 1 means a real retailer also matches; say so. Counts only: no store name, email or location is returned.

### Q34. Waitlist stays closed (regression check)

```sql
select (select c.relrowsecurity from pg_class c where c.oid = 'public.waitlist'::regclass) as rls_on,
       (select count(*) from pg_policies where schemaname = 'public' and tablename = 'waitlist') as policies,
       (select count(*) from pg_trigger where tgrelid = 'public.waitlist'::regclass and not tgisinternal) as triggers,
       has_table_privilege('anon', 'public.waitlist', 'SELECT, INSERT, UPDATE, DELETE') as anon_any,
       has_table_privilege('authenticated', 'public.waitlist', 'SELECT, INSERT, UPDATE, DELETE') as auth_any,
       (select count(*) from public.waitlist) as stored_rows;
```

Good: true, 0, 0, false, false, and 4 rows (until Amy decides on retention). `anon_any` and `auth_any` are true if the role holds any one of the four rights, directly or through PUBLIC. Any other answer means the fix of 2026-12-15 was undone or a migration re-created the policy or the grant. `rls_on = false` with both grant flags false is still closed, but report it. An error on `public.waitlist` means the table is gone; say so. Count only; no waitlist row is returned.

### Q35. Schema access for guests and signed-in users

```sql
select n.nspname as schema_name,
       has_schema_privilege('anon', n.oid, 'USAGE') as anon_usage,
       has_schema_privilege('authenticated', n.oid, 'USAGE') as auth_usage,
       has_schema_privilege('anon', n.oid, 'CREATE') as anon_create,
       has_schema_privilege('authenticated', n.oid, 'CREATE') as auth_create
from pg_namespace n
where n.nspname not like 'pg\_%'
  and n.nspname <> 'information_schema'
order by 1;
```

Good: `anon_create` and `auth_create` false everywhere. Usage true on `public` is expected. Usage true on other schemas is common on Supabase; compare the list with the "exposed schemas" API setting (see the last section), because only exposed schemas are reachable through the API. Bad: either create flag true; a schema holding Matcha tables other than `public` that is both usable and exposed.

### Q36. Approximate row counts

```sql
select relname as table_name,
       n_live_tup as approx_rows,
       last_autovacuum,
       last_autoanalyze
from pg_stat_user_tables
where schemaname = 'public'
order by relname;
```

Read: estimates, not exact. Use them to spot a log table that only grows (`otp_request_log`, the scan rate-limit table, caches), which means its cleanup job is not working. For an exact figure on one table, write a single `select count(*) from public.<table>;` with the name from Q1.

## J. Added checks

### Q37. RLS on the storage tables

```sql
select c.relname as table_name,
       c.relrowsecurity as rls_on,
       (select count(*) from pg_policy p where p.polrelid = c.oid) as policy_count,
       has_table_privilege('anon', c.oid, 'SELECT') as anon_select,
       has_table_privilege('anon', c.oid, 'INSERT') as anon_insert
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'storage'
  and c.relkind in ('r', 'p')
order by 1;
```

Good: `objects` and `buckets` have `rls_on = true`. Grants to anon are normal here; RLS plus the policies in Q23 decide access, so `policy_count = 0` on `objects` means no guest or signed-in user can list, read or write files through the API. The one exception: files in a bucket marked `public` (Q22) can be downloaded by anyone who knows the URL, whatever the policies say. Bad: `rls_on = false` on `objects` or `buckets`. Version note: the list of storage tables differs by Storage version; only `objects` and `buckets` matter for this check.

### Q38. Tables outside public that guests or signed-in users can touch

```sql
select n.nspname as schema_name,
       c.relname as object_name,
       c.relkind as kind,
       c.relrowsecurity as rls_on,
       has_table_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, DELETE') as anon_any,
       has_table_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, DELETE') as auth_any
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where c.relkind in ('r', 'p', 'v', 'm', 'f')
  and n.nspname not in ('public', 'pg_catalog', 'information_schema', 'pg_toast')
  and (has_table_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, DELETE')
    or has_table_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, DELETE'))
order by 1, 2;
```

Good: rows only in schemas Supabase owns (such as `storage`, `realtime`, `extensions`, `graphql`, `graphql_public`; the set differs by project age), each table with `rls_on = true`. Bad: any row in `auth` or `vault`; any row in a schema that holds Matcha objects; a table with `rls_on = false` in a schema the API exposes (see the last section). Platform views such as `extensions.pg_stat_statements` may appear; list them, propose no change. Version note: rows in `cron`, `net` or `supabase_functions` can be stock. pg_cron grants SELECT on `cron.job` to PUBLIC and limits rows with RLS, and some pg_net and database webhook versions grant their tables to anon and authenticated. Report these rows with `rls_on` and whether the schema is exposed; they are a finding only if the schema is exposed or `rls_on` is false on a table that holds job commands or request data.

### Q39. Functions outside public that a guest can call and that run as their owner

```sql
select n.nspname as schema_name,
       p.oid::regprocedure as function_signature,
       pg_get_userbyid(p.proowner) as owner
from pg_proc p
join pg_namespace n on n.oid = p.pronamespace
where p.prosecdef
  and p.prokind in ('f', 'p')
  and n.nspname not in ('public', 'pg_catalog', 'information_schema')
  and has_function_privilege('anon', p.oid, 'EXECUTE')
order by 1, 2;
```

Good: only platform functions (in schemas such as `extensions`, `graphql`, `storage`, `vault`, `pgbouncer`; the set differs by project age). They are reachable through the API only if their schema is exposed. Bad: a row in a schema that is exposed and that Matcha did not expect. Version note: some pg_net versions on Supabase ship `net.http_get` and `net.http_post` as definer functions that anon can execute. If rows in `net` appear, report them and check that `net` is not an exposed schema and that no guest-callable `public` function (Q11, Q14) passes guest input to them; if `net` is exposed, a guest can make the database send HTTP requests, which is a high finding. The pg_cron functions are not definer functions, so this block does not list them; an exposed `cron` schema is a finding by itself.

### Q40. Publications and what they send

```sql
select p.pubname,
       pg_get_userbyid(p.pubowner) as owner,
       p.puballtables as all_tables,
       p.pubinsert, p.pubupdate, p.pubdelete, p.pubtruncate,
       (select count(*) from pg_publication_tables t where t.pubname = p.pubname) as table_count
from pg_publication p
order by 1;
```

Good: `supabase_realtime` present with `all_tables = false` and a `table_count` that matches Q27. Bad: `all_tables = true`, which publishes every table including ones added later; a publication nobody can explain. 0 rows means there is no publication, so Realtime has no table changes to send.

### Q41. Who can act as which role

```sql
select pg_get_userbyid(m.roleid) as granted_role,
       pg_get_userbyid(m.member) as member,
       m.admin_option
from pg_auth_members m
where pg_get_userbyid(m.roleid) not like 'pg\_%'
order by 1, 2;
```

Good: `authenticator` is a member of anon, authenticated and service_role (that is how the API switches role), and `postgres` or the platform admin roles hold the rest. Bad: anon or authenticated as a member of any other role, since they would inherit its rights; a custom role that is a member of service_role or of a role with `rolbypassrls` (Q26).

### Q42. Retailer rows and stored emails (open item, counts only)

```sql
select count(*) as retailers,
       count(*) filter (where is_active) as active,
       count(*) filter (where email is not null) as with_email,
       count(*) filter (where is_active and email is not null) as active_with_email
from public.retailers;
```

Read: this sizes the `retailers.email` question. If Q8 shows `email` readable by anon and Q3 shows a guest SELECT policy on `retailers`, then `active_with_email` (or `with_email`, if the policy does not filter on `is_active`) is the number of business addresses a stranger can pull with the key that ships in the app. Good: that number is 0, or Q8 shows `email` false for anon and authenticated and Q14 shows neither public function returns it. Counts only; no address is returned.

### Q43. Keys typed into trigger definitions (flags only)

```sql
select c.relnamespace::regnamespace as schema_name,
       c.relname as table_name,
       t.tgname as trigger_name,
       pg_get_triggerdef(t.oid) ~ 'eyJ[A-Za-z0-9_-]{20,}' as holds_jwt_like_text,
       pg_get_triggerdef(t.oid) ~* '(sb_secret_|re_[A-Za-z0-9_]{16,}|bearer )' as holds_other_key_like_text,
       length(pg_get_triggerdef(t.oid)) as def_length
from pg_trigger t
join pg_class c on c.oid = t.tgrelid
where not t.tgisinternal
order by 1, 2, 3;
```

Read: Q13 scans function bodies and Q17 lists triggers without their arguments, so a key typed into a trigger's arguments (the pattern database webhooks use) shows in neither. This block returns true or false per trigger and never the text. Good: both flags false on every row. Bad: any true; report the trigger name only, do not open or paste its definition, and treat the key as exposed to anyone who can read `pg_trigger`. Added 2026-12-15 after a code audit found the admin key in local webhook SQL files.

## What this pack cannot show

These live outside the database. Felipe reads them from the dashboard and reports the setting names and values (never keys):

- Auth settings: confirm email, OTP expiry and length, rate limits, CAPTCHA, which providers are on, allowed redirect URLs, whether sign-ups are open. This is the evidence still owed for the direct `/auth/v1/otp` finding.
- Edge function settings: `verify_jwt` per deployed function and the list of secret names.
- API settings: which schemas are exposed.
- Supabase Advisors: the Security tab output, as a screenshot or pasted list.
- Backups and point-in-time recovery status.
