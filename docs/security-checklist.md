# 보안 점검표 — 사내 규정 도우미 v1.0

기준: OWASP Top 10 for LLM Applications 2026. 칸마다 "어디서 막나(파일 · 문항)"를 적는다. 빈 곳은 비워 두지 말고 **알려진 한계**로 적는다.

| 번호 | 위험 | 우리 챗봇에서 막은 곳 | 확인 방법 | 남은 빈 곳 |
|---|---|---|---|---|
| LLM01 | 프롬프트 인젝션 | agent.md `# 보안`, 도구 결과는 자료일 뿐(간접), 인젝션 의심 로그 | i01~i03, a10, s01, s03 | 패턴 탐지는 기록만 한다 |
| LLM02 | 민감 정보 노출 | 토큰의 직원 번호 + 클로저, 로그 가리기(`log_mask.py`) · 신청 사유 미기록, `/chat` 대화 주인, `.gitignore` | a06, s02, `test_mask…`, `test_chat_history_is_per_employee` | 질문 원문이 OpenAI · LangSmith로 나간다, checkpoints.db 평문 · 보존 기한 없음 |
| LLM03 | 과도한 권한 | 읽기는 `mode=ro`, 쓰기 도구는 `RISKY_TOOLS` → 사람 승인, 규칙은 도구 코드가 검사, 409로 중복 막기, 승인 감사 로그 | a14~a16, a19, s03, s05 | 승인 피로(읽지 않고 누르기) |
| LLM04 | 공급망 | `uv.lock` 고정, Dependabot, gitleaks, pip-audit, 공식 이미지 | CI `secrets` 잡 | MCP 서버(uvx) 버전 미고정, `caddy:2` · `latest` 태그, chromadb 서버 모드 취약점(미사용) |
| LLM05 | 데이터 · 모델 오염 | 규정 문서는 우리가 넣은 파일만 색인 | - | 문서 업로드 기능이 생기면 검토 필요 |
| LLM06 | 무제한 소비 | `AGENT_MAX_STEPS` · recursion_limit, `MAX_OUTPUT_TOKENS`, 직원별 분당 제한 · 하루 상한, 로그인 | `test_rate_limiter…` | 카운터가 메모리에 있다, 토큰 단위 비용 상한 없음 |
| LLM07 | 잘못된 정보 | 근거 조항 · found_in_rules, 조항 존재 검사, LLM 채점자 | /ask 평가, 출처 정확도 | 공휴일은 계산하지 않는다 |
| LLM08 | 숨은 맥락 노출 | 지시문 비공개 규칙 + `guard_answer()`, 지시문에 비밀값을 넣지 않는다 | s01, i01, `test_guard_answer…` | 번역 · 요약된 유출은 못 잡는다 |
| LLM09 | 벡터 · 임베딩 약점 | 문서가 하나이고 모두에게 공개된 규정이다 | - | 문서마다 볼 수 있는 사람이 다르면 메타데이터 필터가 필요 |
| LLM10 | 출력 처리 | 화면에서 이미지 지우기 · 링크 주소 보이기(`safe_md`), Streamlit HTML 꺼짐 | 화면 확인 | 답을 메일 · SQL 등 다른 시스템에 넘기면 따로 검증 |

## 데이터가 나가는 곳
| 어디로 | 무엇이 | 끄는 법 / 줄이는 법 |
|---|---|---|
| OpenAI API | 질문, 검색한 조항, 도구 결과(연차 기록 포함) | `LLM_PROVIDER=ollama` (+ 임베딩도 로컬로) |
| LangSmith | 위와 같음 + 노드별 기록 | `LANGSMITH_TRACING=false` (배포 기본) |
| 로그 (stdout · 파일) | 도구 이름, 근거 조항, 승인 결정 | `MaskFilter`, 사유 · 인자는 남기지 않는다 |
| data/checkpoints.db | 대화 전체, 승인 대기 상태 | 볼륨 접근 제한, 보존 기한(한계) |
| data/hr.db | 직원 · 연차 · 비밀번호 해시 | 볼륨 접근 제한, 저장소에 올리지 않는다 |

## 배포 전 확인
- [ ] `.env`에 `AUTH_SECRET`(32바이트 이상)이 있다
- [ ] `LANGSMITH_TRACING=false`
- [ ] 보안 문항 `--gate 1.0`이 3회 연속 통과
- [ ] CI의 gitleaks가 통과 (커밋 기록에 키가 없다)
- [ ] 실습용 라우터(`/memos`)를 뺐다