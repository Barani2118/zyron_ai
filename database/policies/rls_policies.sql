-- PREPARED FOR SUPABASE. Row Level Security: every user can only touch their own rows.
-- Run after database/migrations/001_supabase_postgres.sql.

alter table public.scans         enable row level security;
alter table public.findings      enable row level security;
alter table public.scan_events   enable row level security;
alter table public.notifications enable row level security;
alter table public.test_runs     enable row level security;

create policy "own scans" on public.scans
    for all using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy "own findings" on public.findings
    for all using (exists (select 1 from public.scans s where s.id = findings.scan_id and s.user_id = auth.uid()))
    with check (exists (select 1 from public.scans s where s.id = findings.scan_id and s.user_id = auth.uid()));

create policy "own scan events" on public.scan_events
    for select using (exists (select 1 from public.scans s where s.id = scan_events.scan_id and s.user_id = auth.uid()));

create policy "own notifications" on public.notifications
    for all using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy "own test runs" on public.test_runs
    for select using (exists (select 1 from public.scans s where s.id = test_runs.scan_id and s.user_id = auth.uid()));
