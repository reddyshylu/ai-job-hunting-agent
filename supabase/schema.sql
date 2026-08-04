-- Run this once in Supabase: your project -> SQL Editor -> paste -> Run.

create table if not exists agent_jobs (
  id bigint generated always as identity primary key,
  job_url text unique not null,
  title text not null,
  company text,
  location text,
  description text,
  source text,
  posted_at text,
  score int,
  score_reasoning text,
  status text default 'new',
  scraped_at timestamptz default now()
);

create table if not exists agent_decisions (
  id bigint generated always as identity primary key,
  job_id bigint references agent_jobs(id),
  action text not null,          -- 'skip' | 'applied'
  note text,
  created_at timestamptz default now()
);

create table if not exists agent_resume_versions (
  id bigint generated always as identity primary key,
  job_id bigint references agent_jobs(id),
  company text,
  file_name text,
  created_at timestamptz default now()
);

-- Row-level security: the agent uses the publishable (anon) key only.
-- It may read/insert/update its own working data, but nothing can be deleted
-- through the anon key, and the service_role secret is never given to the agent.
alter table agent_jobs enable row level security;
alter table agent_decisions enable row level security;
alter table agent_resume_versions enable row level security;

create policy "agent read agent_jobs"    on agent_jobs for select to anon using (true);
create policy "agent insert agent_jobs"  on agent_jobs for insert to anon with check (true);
create policy "agent update agent_jobs"  on agent_jobs for update to anon using (true) with check (true);

create policy "agent read agent_decisions"   on agent_decisions for select to anon using (true);
create policy "agent insert agent_decisions" on agent_decisions for insert to anon with check (true);

create policy "agent read resumes"   on agent_resume_versions for select to anon using (true);
create policy "agent insert resumes" on agent_resume_versions for insert to anon with check (true);
