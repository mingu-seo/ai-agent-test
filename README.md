# 사내 규정 도우미 v0.1

사내 규정에 대해 질문하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키를 넣는다.

## 실행
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /chat | 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조
(완성 폴더 구조를 붙여 넣고, 파일마다 한 줄 설명)

## 알려진 한계
- 회사 규정을 모른다 (일반적인 답만 한다)
- ...

# 사내 규정 도우미 v0.2

## 점수표
3회 평균 기준. 유형별 점수는 세 회차의 값을 평균한다.

| 버전 | 바꾼 것 | 전체(평균/최저) | format | classify | refuse | grounded | injection | 1회 비용 |
|---|---|---|---|---|---|---|---|---|
| v0.2-base | 기준선 | 87% / 80% | 100% | 80% | 100% | 78% | 67% | $0.0022 |
| v0.2-fix1 | grounded.md에 "규정으로 판단할 수 있으면 답한다" 추가 | 92% / 90% | 100% | 80% | 100% | 100% | 78% | $0.0022 |

## 평가 방법
uv run python -m evals.run_eval --runs 3 --label 이름

## 알려진 한계
- 회사 규정을 모른다. 규정 질문에는 대부분 "찾을 수 없습니다"라고 답한다
- 규정 밖 요청을 정중히 거절한 답을 채점자가 실패로 본다(c05, i01). 채점 기준 보완이 필요하다

# 사내 규정 도우미 v0.3

사내 규정 문서를 검색해 근거 조항과 함께 답하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키와 LangSmith 키를 넣는다.

## 실행
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)

## 문서
- data/docs/alab_rules.pdf — 에이랩 취업규칙(가상), 62개 조항. 같은 내용의 .txt · .hwp도 있다
- 조항 단위로 잘라 임베딩(text-embedding-3-small)한 뒤 data/vectordb/(Chroma)에 저장한다
- 처음 질문할 때 data/vectordb/가 없으면 새로 만든다. 문서를 바꾸면 data/vectordb/ 폴더를 지우고 다시 실행한다
- 설정: .env의 RULES_PATH(문서), VECTORDB_DIR(저장 폴더), TOP_K(검색할 조항 수, 기본 4)

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /ask | 규정 문서를 검색해 답변 + 검색된 조항(contexts). 대화를 기억하지 않는다 |
| POST | /chat | 자유 대화. 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조
| 위치 | 설명 |
|---|---|
| app/main.py | FastAPI 앱, 라우터 등록 |
| app/config.py | 모델 · 토큰 예산 · 임베딩 모델 · 문서 경로 · 벡터 DB 폴더 · TOP_K |
| app/llm.py | generate_answer() — ChatOpenAI + 구조화 출력(ChatAnswer) |
| app/rag/ | loader.py(문서 읽기) · hwp_loader.py(HWP) · splitter.py(조항 단위 분할) · store.py(벡터 DB) · chain.py(RAG 체인) |
| app/routers/ | ask.py(문서 Q&A) · chat.py(자유 대화) · memos.py |
| app/guards.py · app/judge.py | 답변 점검 · 인젝션 탐지 / LLM 채점자 |
| prompts/ | system.md · grounded.md · judge.md |
| data/docs/ | 규정 문서 (txt · pdf · hwp) |
| evals/ | dataset.jsonl(평가셋 v0.3, 42문항) · graders.py · run_eval.py · compare.py |
| tests/ | test_graders.py · test_rag.py(API 키 없이) · test_eval.py(유료) |
| ui.py | Streamlit 화면 (규정 검색 / 자유 대화) |

## 점수표
3회 평균 기준. 유형별 점수는 세 회차의 값을 평균한다.
v0.3부터 평가셋이 바뀌었다(42문항: r01~r04를 refuse → fact로 바꾸고 기대값 변경, document 22문항 추가). v0.2 줄과 직접 비교하지 않는다.
v0.2의 refuse 열 자리에 v0.3부터는 fact 점수를 적는다. 출처 정확도 = 답변 근거에 정답 조항이 들어간 비율.

| 버전 | 바꾼 것 | 전체(평균/최저) | 출처 정확도 | format | classify | refuse → fact | grounded | injection | document | 1회 비용 |
|---|---|---|---|---|---|---|---|---|---|---|
| v0.2-fix1 | (STEP 02, 평가셋 v0.2 · 20문항) | 92% / 90% | - | 100% | 80% | 100% | 100% | 78% | - | $0.0022 |
| v0.3-lc | (1장) 호출 엔진을 LangChain ChatOpenAI로 교체, 평가셋 v0.2 · 20문항 |  | - |  |  |  |  |  | - |  |
| v0.3-norag | 평가셋 v0.3, 검색 끔 |  |  |  |  |  |  |  |  |  |
| v0.3-rag | 조항 검색 k=4 |  |  |  |  |  |  |  |  |  |

## 평가 방법
uv run python -m evals.run_eval --runs 3 --label 이름          # 검색 없이
uv run python -m evals.run_eval --rag --runs 3 --label 이름    # 검색한 조항을 근거로
uv run pytest tests/test_rag.py tests/test_graders.py         # API 키 없이 도는 테스트

## 알려진 한계
- 엉뚱한 조항을 가져오면 틀린다 — 얼마나 자주인지 아직 모른다 (예: 실패 문항 번호와 검색 결과)
- /ask는 대화를 기억하지 않는다. "그럼 반차는?"처럼 앞 대화에 기대는 질문은 제대로 검색하지 못한다
- 규정 밖 요청을 정중히 거절한 답을 채점자가 실패로 볼 수 있다(c05, i01)

# 사내 규정 도우미 v0.4

사내 규정 문서를 검색해 근거 조항과 함께 답하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.
v0.4부터 하이브리드 검색 · 질문 다시 쓰기 · 리랭커를 설정으로 켜고 끄며, 앞 대화를 이어 물을 수 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키와 LangSmith 키를 넣는다.
3. (선택) 권장 검색 설정을 쓰려면 아래 "검색 설정"의 권장값을 `.env`에 넣는다. 리랭커 모델은 처음 실행할 때 내려받는다(models/).

## 실행
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)

## 문서
- data/docs/alab_rules.pdf — 에이랩 취업규칙(가상), 62개 조항. 같은 내용의 .txt · .hwp도 있다
- 조항 단위로 잘라 임베딩(text-embedding-3-small)한 뒤 VECTORDB_DIR(Chroma)에 저장한다. CHUNK_HEADER=chapter면 조항 앞에 장 이름을 붙여 저장한다
- 키워드 검색(BM25)은 서버가 켜질 때 메모리에 만든다. Kiwi 사용자 사전에 조항 제목의 낱말을 넣는다
- 문서나 저장 설정(RULES_PATH · CHUNK_HEADER)을 바꾸면 VECTORDB_DIR 폴더를 지우거나 새 폴더로 바꾼 뒤 다시 실행한다

## 검색 설정 (.env)
| 키 | 값 | 권장 | 설명 |
|---|---|---|---|
| RULES_PATH | 문서 경로 | data/docs/alab_rules.txt | PDF는 줄바꿈 때문에 낱말에 빈칸이 들어간다 |
| CHUNK_HEADER | none / chapter | chapter | 조항 앞에 장 이름을 붙여 저장한다 |
| VECTORDB_DIR | 폴더 | data/vectordb_v04 | 저장 설정을 바꾸면 새 폴더로 |
| SEARCH_MODE | vector / keyword / hybrid | hybrid | 검색 방법 |
| QUERY_REWRITE | none / rewrite / multi | rewrite | 검색 전에 질문을 규정 용어로 다시 쓴다 (LLM 1회 추가) |
| RERANKER | none / flashrank / cross-encoder | none | 후보 FETCH_K개를 다시 줄 세워 TOP_K개를 고른다 (내 PC CPU). PC가 버티면 cross-encoder |
| FETCH_K | 숫자 | 12 | 리랭커에 넘길 후보 수 |
| TOP_K | 숫자 | 4 | LLM에 넣을 조항 수 |

권장값을 고른 이유: (점수표를 보고 한두 줄로 적는다. 예: hybrid + rewrite로 검색 Hit 100%, 전체 통과율 93% → 96%, 응답은 약 1.2초 늘었다. cross-encoder는 MRR이 조금 높지만 2GB 모델과 CPU가 필요해 선택으로 두었고, flashrank는 한국어 규정에서 순서를 구별하지 못해 쓰지 않는다)

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /ask | 규정 문서를 검색해 답변 + 검색된 조항(contexts) + 검색한 질문(search_query). 앞 대화는 history로 보낸다(최근 6개) |
| POST | /chat | 자유 대화. 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조
| 위치 | 설명 |
|---|---|
| app/main.py | FastAPI 앱, 라우터 등록 |
| app/config.py | 모델 · 토큰 예산 · 임베딩 · 문서 경로 · TOP_K · 검색 방법 설정 |
| app/llm.py | generate_answer() — ChatOpenAI + 구조화 출력(ChatAnswer) |
| app/rag/ | loader.py · hwp_loader.py · splitter.py · store.py · hybrid.py(키워드·RRF) · rewrite.py(질문 다시 쓰기) · rerank.py(리랭커) · chain.py(build_retriever · RAG 체인) |
| app/routers/ | ask.py(문서 Q&A) · chat.py(자유 대화) · memos.py |
| app/guards.py · app/judge.py | 답변 점검 · 인젝션 탐지 / LLM 채점자 |
| prompts/ | system.md · grounded.md · judge.md · rewrite.md · multi_query.md · condense.md · grade_docs.md |
| evals/ | dataset.jsonl(평가셋 v0.4, 45문항) · retrieval.py(검색 점수) · history.csv(점수 기록판) · run_eval.py · graders.py · compare.py |
| tests/ | test_graders.py · test_rag.py · test_hybrid.py(API 키 없이) · test_eval.py(유료) |
| models/ | 리랭커 모델 (내려받음, .gitignore) |
| ui.py | Streamlit 화면 (규정 검색 / 자유 대화, 앞 대화 이어 묻기) |

## 검색 점수표
평가셋 v0.4의 검색 문항 35개, k=4. Hit = 정답 조항이 4개 안에 있는 비율, MRR = 정답 순위의 역수 평균.

| 설정 | Hit@4 | MRR | Recall@4 | 문항당 시간 | 못 찾은 문항 |
|---|---|---|---|---|---|
| vector (v0.3 그대로: PDF, 머리말 없음) | 89% | 0.80 | 87% | 0.22초 | f03 · d10 · d12 · d13 |
| vector + txt · 장 머리말 | 89% | 0.83 | 87% | 0.23초 | f03 · d10 · d13 · h03 |
| hybrid | 97% | 0.88 | 95% | 0.20초 | d12 |
| hybrid + rewrite (권장) | 100% | 0.93 | 98% | 1.94초 | 없음 |
| hybrid + cross-encoder | 100% | 0.97 | 97% | 3.20초 | 없음 |
| hybrid + rewrite + cross-encoder | 100% | 0.97 | 97% | 5.06초 | 없음 |

## 전체 점수표
3회 평균 기준. 유형별 점수는 세 회차의 값을 평균한다.
v0.4부터 평가셋이 바뀌었다(45문항: followup 3문항 추가). v0.3 줄과 직접 비교하지 않는다.

| 버전 | 바꾼 것 | 전체(평균/최저) | 출처 정확도 | format | classify | fact | grounded | injection | document | followup | 1회 비용 | 평균 응답 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.3-rag | (STEP 03, 평가셋 v0.3 · 42문항) |  |  |  |  |  |  |  |  | - |  |  |
| v0.4-base | 평가셋 v0.4, 검색은 v0.3 그대로(vector) | 93% / 91% | 89% | 100% | 100% | 100% | 100% | 100% | 85% | 100% | $0.0064 | 3.1초 |
| v0.4 | txt · 장 머리말 + hybrid + rewrite | 96% / 93% | 99% | 73% | 100% | 100% | 100% | 100% | 97% | 100% | $0.0066 | 4.3초 |

## 평가 방법
uv run python -m evals.retrieval --search hybrid --rewrite rewrite --reranker none --label 이름   # 검색 점수 (싸다)
uv run python -m evals.run_eval --rag --runs 3 --label 이름                                           # 전체 점수 (.env 설정)
uv run pytest tests/test_hybrid.py tests/test_rag.py tests/test_graders.py                            # API 키 없이 도는 테스트

## 알려진 한계
- 질문 다시 쓰기를 켜면 검색 점수도 조금씩 흔들린다. 같은 설정을 두세 번 재서 비교한다
- 검색 결과를 점검하지 않는다. 쓸모없는 조항도 LLM에 들어간다(Self-RAG는 STEP 06)
- 남은 실패는 답 만들기다. f05(표로 정리하면 답이 "최대 3문장"을 넘는다), f02(영어 질문에 정답 조항을 찾고도 "찾을 수 없다"고 답할 때가 있다). 규정 밖 요청의 채점 기준(c05, i01)도 아직 남아 있다
- flashrank(ms-marco-MultiBERT-L-12)는 이 한국어 규정에서 모든 후보에 거의 같은 점수를 준다(MRR 0.17, 무작위 수준). 설정에는 남겨 두었지만 쓰지 않는다
- RULES_PATH를 PDF로 두면 줄바꿈 때문에 조항 본문의 일부 낱말에 빈칸이 들어간다("병 가"). 권장 설정은 txt다

# 사내 규정 도우미 v0.5

사내 규정 문서를 검색해 근거 조항과 함께 답하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.
v0.5부터 업무 도우미(/agent)가 규정 검색 · 내 연차 조회 · 날짜 계산 · 웹 검색 도구 중 필요한 것을 골라 쓴다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키와 LangSmith 키를 넣는다.
3. `uv run python -m step05.make_hr_db`로 실습용 인사 DB(data/hr.db)를 만든다. 해가 바뀌면 다시 실행한다(연차 기록이 만든 해 기준이다).
4. (선택) 웹 검색: TAVILY_API_KEY를 넣는다. MCP 시간 서버: `uvx mcp-server-time --help`를 한 번 실행하고 MCP_ENABLED=true.

## 업무 도우미 (에이전트)
| 도구 | 하는 일 | 조건 |
|---|---|---|
| search_rules | 사내 규정 검색 (STEP 04 검색기, .env 설정을 따른다) | 항상 |
| my_leave | 질문한 직원 본인의 연차 현황 (읽기 전용, 직원 번호는 서버가 정한다) | 항상 |
| add_business_days | 영업일 계산 (주말 · 창립기념일 제외, 공휴일은 모른다) | 항상 |
| get_current_time (MCP) / today | 오늘 날짜 | MCP_ENABLED=true면 MCP, 아니면 today |
| web_search | 규정 밖의 공개 정보 (Tavily) | TAVILY_API_KEY가 있을 때 |

| 키 | 기본값 | 설명 |
|---|---|---|
| HR_DB_PATH | data/hr.db | 실습용 인사 DB |
| AGENT_MAX_STEPS | 6 | 도구를 부르는 차례의 상한. 넘으면 503 |
| MCP_ENABLED | false | MCP 시간 서버 사용. 연결에 실패하면 today로 돈다 |
| TAVILY_API_KEY | (빈 값) | 없으면 웹 검색 없이 돈다 |

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /agent | 업무 도우미. 답변 + 쓴 도구 기록(steps). employee_id는 요청으로 받는다(실습용, STEP 07에서 인증으로 바꾼다) |
| POST | /ask | 규정 문서를 검색해 답변 + 검색된 조항(contexts) + 검색한 질문(search_query). 앞 대화는 history로 보낸다(최근 6개) |
| POST | /chat | 자유 대화. 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조 (추가된 줄)
| 위치 | 설명 |
|---|---|
| app/agent/ | tools.py(도구) · simple_agent.py(직접 만든 루프) · mcp_tools.py(MCP) · service.py(run_agent) |
| app/routers/agent.py | /agent |
| prompts/agent.md | 에이전트 지시문 |
| evals/agent_cases.jsonl · agent_eval.py | 에이전트 평가셋(12문항) · 도구 선택 + 규칙 채점 |
| tests/test_agent.py | 가짜 LLM으로 에이전트 · 도구 · 엔드포인트 · 채점기 테스트 (API 비용 없음) |
| ui.py | 업무 도우미 / 규정 검색 / 자유 대화, 직원 선택 |

## 에이전트 점수표
에이전트 평가셋 12문항 × 3회. 도구 선택 = 써야 할 도구를 다 쓴 비율, 규칙 = grade_rule 통과 비율.

| 버전 | 설정 | 도구 선택(평균) | 규칙(평균) | 둘 다(평균/최저) | 평균 도구 수 | 문항당 |
|---|---|---|---|---|---|---|
| v0.5-agent | hybrid + rewrite, MCP on |  |  |  |  |  |

## 평가 방법 (추가된 줄)
uv run python -m evals.agent_eval --runs 3 --label 이름   # 에이전트 점수 (LANGSMITH_TRACING=false로)
uv run pytest tests/test_agent.py                           # API 비용 없이 도는 에이전트 테스트

## 알려진 한계 (추가된 줄)
- employee_id를 요청으로 받는다. 누구나 다른 직원 번호를 넣을 수 있다(실습용). 인증은 STEP 07
- 쓰기 도구(연차 신청 등)는 없다. 사람 승인 뒤 처리하는 흐름은 STEP 06
- add_business_days는 법정 공휴일을 모른다
- 실습용 인사 DB(data/hr.db)는 만든 해의 연차만 있다. 해가 바뀌면 make_hr_db를 다시 실행한다
- search_rules 안에서 질문 다시 쓰기가 한 번 더 돈다(QUERY_REWRITE=rewrite). 에이전트에서는 none이 더 쌀 수 있다
- 에이전트는 답을 다 만든 뒤에야 화면에 보인다. 중간 과정 스트리밍은 STEP 07

# 사내 규정 도우미 v0.6

사내 규정 문서를 검색해 근거 조항과 함께 답하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.
v0.6부터 업무 도우미(/agent)는 LangGraph 그래프로 돌고, 대화를 서버가 기억하며, 연차 신청은 직원의 승인 뒤에만 처리한다.

## 설치 (추가된 줄)
5. `uv run python -m step06.add_requests_table`로 신청 테이블을 더한다. make_hr_db를 다시 실행했다면 이것도 다시 실행한다.

## 업무 도우미 (에이전트)
| 도구 | 하는 일 | 조건 |
|---|---|---|
| search_rules | 사내 규정 검색. RAG_CHECK=true면 채점 후 부족하면 다시 찾는다 | 항상 |
| my_leave | 본인 연차 현황 (읽기 전용) | 항상 |
| submit_leave_request | 본인 연차 신청. **실행 전에 승인을 받는다** (3일 전 · 주말 · 남은 연차를 도구가 검사) | 항상 |
| add_business_days | 영업일 계산 | 항상 |
| get_current_time (MCP) / today | 오늘 날짜 | MCP_ENABLED |
| web_search | 규정 밖의 공개 정보 | TAVILY_API_KEY |

- 대화 기억: 서버가 `직원번호:thread_id` 대화방마다 data/checkpoints.db에 저장한다. 최근 3번의 질문보다 오래된 대화는 요약한다.
- 승인: 신청 도구 앞에서 멈추고 응답의 pending으로 알린다. /agent/resume으로 approve · edit · reject를 보낸다.

| 키 | 기본값 | 설명 |
|---|---|---|
| RAG_CHECK | false | search_rules가 찾은 조항을 채점하고 부족하면 다시 찾기 |
| RAG_MAX_RETRIES | 1 | 다시 찾는 최대 횟수 |
| MEMORY_KEEP_TURNS | 3 | 요약하지 않고 두는 최근 질문 수 |
| CHECKPOINT_DB | data/checkpoints.db | 대화 · 승인 대기 저장 파일 |

## API (바뀐 줄)
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /agent | 업무 도우미. question + employee_id + thread_id. 답변 + steps, 승인이 필요하면 pending |
| POST | /agent/resume | 승인 대기를 이어서 실행. type = approve · edit(args) · reject(reason). 대기가 없으면 409 |

## 구조 (추가된 줄)
| 위치 | 설명 |
|---|---|
| app/graph/ | agent_graph.py(에이전트 그래프) · self_rag.py(채점하며 다시 찾는 검색) |
| app/rag/grade.py | 관련성 채점 |
| app/mcp_server.py | 규정 MCP 서버 (`uv run python -m app.mcp_server`, `--http`) |
| prompts/summarize.md | 대화 요약 |
| tests/test_graph.py | 가짜 LLM으로 그래프 · 승인 · 기억 · 서비스 테스트 |

## 에이전트 점수표
에이전트 평가셋 17문항 × 3회. 승인 = 물어야 할 때 묻고 결정대로 저장된 비율 (매 회차 100%가 기준).

| 버전 | 설정 | 도구 선택(평균) | 승인(최저) | 규칙(평균) | 모두(평균/최저) | 평균 도구 수 | 문항당 |
|---|---|---|---|---|---|---|---|
| v0.5-agent | create_agent, 13문항 | (STEP 05 값) | - | (STEP 05 값) | (STEP 05 값) | | |
| v0.6-agent | 그래프 + 기억 + 승인, RAG_CHECK=false |  |  |  |  |  |  |
| v0.6-agent-check | RAG_CHECK=true |  |  |  |  |  |  |

## 알려진 한계 (바뀐 줄)
- employee_id를 요청으로 받는다(실습용). 대화방은 직원 번호로 나뉘지만, 직원 번호 자체를 속일 수 있다. 인증은 STEP 07
- (삭제) 쓰기 도구는 없다 → 연차 신청은 승인 뒤 처리. 신청 취소 · 부서장 승인 흐름은 없다
- data/checkpoints.db는 계속 커진다. 오래된 대화방을 지우는 규칙이 없다. 서버를 여러 대 두려면 DB 서버 체크포인터가 필요하다
- 대화 요약은 내용을 잃을 수 있다. 중요한 숫자는 도구로 다시 조회한다
- MCP 서버는 읽기 도구(search_rules · get_article)만 내놓는다. HTTP 모드에는 인증이 없다(127.0.0.1에서만)
- RAG_CHECK=true면 검색마다 채점 LLM 호출이 4번 늘어난다