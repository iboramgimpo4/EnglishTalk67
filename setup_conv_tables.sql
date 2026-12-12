-- ============================================================
--  말하기 영어 90 · Supabase 테이블
--  기존 단어장 프로젝트(SNword2000, lrshkvzgbxefanylvbrw)에 그대로 추가한다.
--  Supabase 대시보드 → SQL Editor → 아래 전체를 붙여 넣고 RUN.
--  (실행 전에 백업을 권장합니다. 테이블 이름은 모두 conv_ 로 시작해
--   words / profiles / progress 등 기존 단어장 테이블은 건드리지 않습니다.)
-- ============================================================

begin;

-- ── 1. 학습 진행: 학생 × 토픽 × 학습종류 한 줄 ──────────────
create table if not exists public.conv_progress (
  id          bigserial primary key,
  learner     text not null check (char_length(learner) between 1 and 20),
  user_id     uuid references public.profiles(id) on delete set null,
  topic_id    text not null,
  kind        text not null check (kind in ('practice','match','find','read','order','quiz')),
  best        numeric(6,4),                       -- 0~1 비율 또는 점수
  detail      jsonb not null default '{}'::jsonb, -- 세트 수, 오답 수 등
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (learner, topic_id, kind)
);

create index if not exists conv_progress_user_idx  on public.conv_progress (user_id);
create index if not exists conv_progress_topic_idx on public.conv_progress (topic_id);

-- ── 2. 퀴즈 결과 한 판씩 기록 ────────────────────────────
create table if not exists public.conv_quiz_results (
  id          bigserial primary key,
  learner     text not null,
  user_id     uuid references public.profiles(id) on delete set null,
  topic_id    text not null,
  score       int  not null default 0,
  total       int  not null default 10,
  percent     int,
  answers     jsonb not null default '[]'::jsonb,  -- [{idx, ok}, ...]
  created_at  timestamptz not null default now()
);

create index if not exists conv_quiz_results_user_idx on public.conv_quiz_results (user_id, created_at desc);
create index if not exists conv_quiz_results_topic_idx on public.conv_quiz_results (topic_id);

-- ── 3. 구문 연습(따라 말하기) 기록 ───────────────────────
create table if not exists public.conv_practice_log (
  id          bigserial primary key,
  learner     text not null,
  user_id     uuid references public.profiles(id) on delete set null,
  topic_id    text not null,
  rounds      int not null default 4,     -- 따라 말하기 4회(2회 × 2바퀴)
  sentences   int not null default 30,
  seconds     int,
  created_at  timestamptz not null default now()
);

-- ── 4. updated_at 자동 갱신 ─────────────────────────────
create or replace function public.conv_touch_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists conv_progress_touch on public.conv_progress;
create trigger conv_progress_touch
before update on public.conv_progress
for each row execute function public.conv_touch_updated_at();

-- ── 5. 행 수준 보안(RLS) ────────────────────────────────
alter table public.conv_progress     enable row level security;
alter table public.conv_quiz_results enable row level security;
alter table public.conv_practice_log enable row level security;

-- 5-1. 학생: 자기 기록만 (단어장과 같은 Supabase Auth 로그인 사용)
drop policy if exists conv_progress_own on public.conv_progress;
create policy conv_progress_own on public.conv_progress
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

drop policy if exists conv_quiz_own on public.conv_quiz_results;
create policy conv_quiz_own on public.conv_quiz_results
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

drop policy if exists conv_practice_own on public.conv_practice_log;
create policy conv_practice_own on public.conv_practice_log
  for all to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

-- 5-2. 관리자(단어장 profiles.is_admin = true): 전체 읽기
drop policy if exists conv_progress_admin_read on public.conv_progress;
create policy conv_progress_admin_read on public.conv_progress
  for select to authenticated
  using (exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin));

drop policy if exists conv_quiz_admin_read on public.conv_quiz_results;
create policy conv_quiz_admin_read on public.conv_quiz_results
  for select to authenticated
  using (exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin));

drop policy if exists conv_practice_admin_read on public.conv_practice_log;
create policy conv_practice_admin_read on public.conv_practice_log
  for select to authenticated
  using (exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin));

-- 5-3. (선택) 로그인 없이 '이름'만으로 저장하는 교실용 설정
--      프로토타입을 교실에서 바로 쓰려면 아래 6줄의 주석을 풀어 실행하세요.
--      ※ 정책(policy)만으로는 동작하지 않습니다. 이 프로젝트는 anon 역할의
--        테이블 권한이 회수되어 있어 grant 까지 함께 줘야 합니다.
--      ※ 이름만 알면(anon 키를 가진 사람이면) 누구나 그 기록을 읽고 쓸 수 있고,
--        anon 키는 이 저장소(config.js)에 공개되어 있습니다. 정식 배포 전에는
--        아래 grant 와 정책을 다시 지우고 Supabase Auth 로그인으로 바꾸세요.
-- create policy conv_progress_class on public.conv_progress     for all to anon using (true) with check (true);
-- create policy conv_quiz_class     on public.conv_quiz_results for all to anon using (true) with check (true);
-- create policy conv_practice_class on public.conv_practice_log for all to anon using (true) with check (true);
-- grant select, insert, update on public.conv_progress     to anon;
-- grant select, insert         on public.conv_quiz_results to anon;
-- grant select, insert         on public.conv_practice_log to anon;
-- ※ id 가 bigserial 이라 시퀀스 권한도 필요합니다(없으면 42501 permission denied for sequence).
-- grant usage, select on sequence public.conv_progress_id_seq     to anon;
-- grant usage, select on sequence public.conv_quiz_results_id_seq to anon;
-- grant usage, select on sequence public.conv_practice_log_id_seq to anon;

-- ── 6. 선생님용 요약 뷰 ─────────────────────────────────
create or replace view public.conv_topic_summary
with (security_invoker = true) as
select
  learner,
  topic_id,
  bool_or(kind = 'practice')                                as practiced,
  max(case when kind = 'quiz'   then best end)              as quiz_best,
  max(case when kind = 'match'  then best end)              as match_best,
  max(case when kind = 'read'   then best end)              as read_best,
  max(updated_at)                                           as last_at
from public.conv_progress
group by learner, topic_id;

grant select on public.conv_topic_summary to authenticated;

-- ── 7. 로그인(authenticated) 권한 ─────────────────────────
-- 앱은 이제 학생·관리자 모두 Supabase Auth 로 로그인해서 기록을 남깁니다.
-- 정책(RLS)만으로는 동작하지 않고 테이블 권한도 함께 있어야 합니다.
-- Supabase 기본 설정이면 이미 들어 있지만, 저장이 'permission denied for table' 로
-- 거부되면 아래 줄만 따로 실행하세요. (여러 번 실행해도 안전합니다.)
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.conv_progress     to authenticated;
grant select, insert                 on public.conv_quiz_results to authenticated;
grant select, insert                 on public.conv_practice_log to authenticated;
grant usage, select on sequence public.conv_progress_id_seq     to authenticated;
grant usage, select on sequence public.conv_quiz_results_id_seq to authenticated;
grant usage, select on sequence public.conv_practice_log_id_seq to authenticated;

-- ── 8. (안내) 교실용 anon 정책이 켜져 있다면 이제 지우세요 ───────
-- 이 앱은 로그인 없이 저장하는 방식을 쓰지 않습니다. 예전에 프로토타입용으로
-- 5-3 의 anon 정책 + grant 를 실행했다면, anon 키를 가진 사람이 누구나 기록을
-- 읽고 쓸 수 있는 상태입니다. 정리하려면 아래를 실행하세요.
-- drop policy if exists conv_progress_class on public.conv_progress;
-- drop policy if exists conv_quiz_class     on public.conv_quiz_results;
-- drop policy if exists conv_practice_class on public.conv_practice_log;
-- revoke all on public.conv_progress     from anon;
-- revoke all on public.conv_quiz_results from anon;
-- revoke all on public.conv_practice_log from anon;

commit;

-- ============================================================
-- 적용 후 할 일
-- 0) 7번(로그인 사용자 권한)까지 함께 실행해야 저장이 됩니다.
-- 1) 프로토타입 config.js 의 supabase.enabled 를 true 로 바꾼다.
-- 2) 페이지에 supabase-js 를 싣는다(예:
--    <script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>).
-- 3) 로그인 없이 쓰려면 위 5-3 주석을 풀어 anon 정책과 grant 를 만든다.
--    (이 프로젝트는 anon 테이블 권한이 회수되어 있어 정책만으로는 동작하지 않는다.
--     테이블 grant 에 더해 bigserial 시퀀스 grant 까지 있어야 INSERT 가 된다.)
-- ============================================================
