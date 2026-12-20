-- PREPARED FOR SUPABASE (Postgres). Not used by the app today: Zyron-AI runs on SQLite (database/schema.sql).
-- Run this in the Supabase SQL editor if you later move the data layer to Supabase.
-- Users live in Supabase Auth (auth.users), so there is no users table here.

create table if not exists public.scans (
    id             bigint generated always as identity primary key,
    user_id        uuid not null references auth.users(id) on delete cascade,
    kind           text not null check (kind in ('website', 'repo', 'folder', 'upload')),
    target         text not null,
    label          text not null,
    parent_scan_id bigint references public.scans(id) on delete set null,
    status         text not null default 'queued' check (status in ('queued', 'running', 'done', 'failed')),
    stage          text not null default 'Queued',
    progress       integer not null default 0 check (progress between 0 and 100),
    total          integer not null default 0,
    note           text not null default '',
    created_at     timestamptz not null default now(),
    finished_at    timestamptz
);

create table if not exists public.findings (
    id             bigint generated always as identity primary key,
    scan_id        bigint not null references public.scans(id) on delete cascade,
    source         text not null,
    title          text not null,
    severity       text not null check (severity in ('critical', 'high', 'medium', 'low', 'info')),
    location       text not null,
    description    text not null default '',
    fingerprint    text not null default '',
    code_snippet   text not null default '',
    ai_explanation text not null default '',
    ai_fix         text not null default '',
    ai_provider    text not null default '',
    decision       text not null default 'pending' check (decision in ('pending', 'approved', 'rejected')),
    retest_result  text not null default 'not run'
);

create table if not exists public.scan_events (
    id      bigint generated always as identity primary key,
    scan_id bigint not null references public.scans(id) on delete cascade,
    at      timestamptz not null default now(),
    message text not null
);

create table if not exists public.notifications (
    id         bigint generated always as identity primary key,
    user_id    uuid not null references auth.users(id) on delete cascade,
    scan_id    bigint references public.scans(id) on delete cascade,
    level      text not null default 'info',
    message    text not null,
    created_at timestamptz not null default now(),
    is_read    boolean not null default false
);

create table if not exists public.test_runs (
    id         bigint generated always as identity primary key,
    scan_id    bigint not null references public.scans(id) on delete cascade,
    status     text not null,
    output     text not null default '',
    created_at timestamptz not null default now()
);
