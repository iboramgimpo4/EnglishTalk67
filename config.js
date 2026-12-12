/* ============================================================
   설정 파일
   - Supabase: 기존 단어장(SNword2000)과 같은 프로젝트를 씁니다.
     setup_conv_tables.sql 을 대시보드 SQL 편집기에서 실행한 뒤
     enabled 를 true 로 바꾸면 학습 기록이 서버에 저장됩니다.
     (anon public 키는 원래 브라우저에 들어가는 공개 키입니다.
      service_role 키는 절대 넣지 마세요.)
   ============================================================ */
window.CONV_CONFIG = {
  supabase: {
    url: "https://lrshkvzgbxefanylvbrw.supabase.co",
    key: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imxyc2hrdnpnYnhlZmFueWx2YnJ3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY1MDc5NzMsImV4cCI6MjExMjA4Mzk3M30.NZgtj1Wj5Z632Ix86CxL0K79bjSF-DJfw1-OF7IigX4",
    enabled: true, // conv_ 테이블과 anon 정책 생성 후 켬
  },
  // 따라 말하기 대기 시간: 2.3~3.1초 (문장 길이에 비례, 조금 짧게 조정)
  talkSeconds: { min: 2.3, max: 3.1 },
  // 음성 인식 통과 기준 (읽기·롤플레이 모두 75%)
  thresholds: { read: 0.75, roleplay: 0.75 },
};
