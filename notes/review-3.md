# 문제 3 픽업 예약 — 코드 리뷰

**결론: 필수 수정 0개 · 참고 1개**

## 본 범위

- 비교한 태그: `fixed-2` (커밋하지 않은 변경과 새 파일 포함)
- 바뀐 파일: `reservations/views.py` 하나, 두 줄(`:51` 휴무 요일 비교 · `:66` 예약 합계 조회). 검증 기준의 「수정 파일」과 같다. 테스트 · 검증 기준 · 검증 도구 · 업무 문서 · 설정은 `baseline-3` 뒤로 바뀌지 않았다.
- 함께 읽은 곳: `reservations/views.py` 전체 · `reservations/models.py` · `reservations/status.py` · `reservations/urls.py` · `reservations/seeding.py` · `templates/reservations/` · `bakery/settings.py:59,61`과 `RESERVATION_*` · 문제 3 테스트 두 파일과 `flow.py`. 요일 · `pickup_at` · `reservation_new`를 쓰는 곳은 앱 전체를 검색해 확인했다.
- 확인한 명령
  - `harness/check.py 3`: `[회귀 테스트] 9개 중 9개 통과` · `[재현 테스트] 2개 중 2개 통과`
  - `harness/mutate.py 3`: `문제 3 — 6개 중 6개 잡았다`
  - 화면용 DB 조회(읽기만): 예약 0건, 픽업 설정이 없는 영업 매장 0곳

## 필수 수정

| 파일:줄 | 무엇이 틀리나 | 입력 → 틀린 결과 | 어긴 규칙 |
|---|---|---|---|
| 없음 | | | |

## 참고

- `reservations/views.py:65-78` — 합계 조회와 저장이 한 트랜잭션이나 잠금으로 묶여 있지 않다. 같은 날 예약 두 건이 동시에 들어오면 둘 다 저장 전의 합계를 보고 통과해 한도를 넘을 수 있다(추측 — 코드로만 판단했고 동시 요청으로 재현하지 않았다). 이번 수정 전부터 있던 구조이고, 요청서의 문제(시각이 다른 예약을 세지 않음)와는 원인이 다르다.

## 확인한 규칙

| 규칙 | 지키나 | 근거 |
|---|---|---|
| RP1 휴무 요일 | 지킨다 | `reservations/views.py:51` — `weekday()`와 저장값(`reservations/models.py:14`)이 모두 0 = 월요일. 휴무 요일이 다른 매장 네 곳도 C1 통과 |
| RP2 영업시간 · 마감 30분 전 | 지킨다 | `reservations/views.py:54-59` — 바뀌지 않았다. 양 끝 포함 |
| RP3 2시간 뒤부터 | 지킨다 | `reservations/views.py:60` — 바뀌지 않았다. 정확히 2시간 뒤 포함 |
| RP4 7일 이내 | 지킨다 | `reservations/views.py:49` — 바뀌지 않았다. 7일째 포함 |
| RP5 1~10개 | 지킨다 | `reservations/views.py:47` — 바뀌지 않았다 |
| RP6 하루 한도 | 지킨다(동시 요청은 「참고」) | `reservations/views.py:66` — 매장 · 상품 · 픽업 날짜가 같은 예약을 더한다. 시간대가 서울(`bakery/settings.py:59,61`)이라 날짜도 서울 기준이고, 08:00 예약(UTC로 전날)은 C2 · RP7 통과로 확인했다. 예약이 없으면 0(`:67`), 이미 넘었으면 남은 수량 0개(`:70`) |
| 제약 1 안내 우선순위 | 지킨다 | `reservations/views.py:47-70` — 수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도 순서 그대로 |
| 제약 2 저장과 알림 | 지킨다 | `reservations/views.py:72-84` — 거절은 저장 전에 돌아가고, 성공은 예약 1건 · 알림 1건 |
| 제약 3 문구 · 숫자 유지 | 지킨다 | diff에 문구와 `bakery/settings.py` 변경이 없다 |

- 원인: 요일 기준이 어긋난 비교와 시각까지 같은 예약만 더하던 조회가 모두 없어졌다. 앱에 `strftime("%w")`나 같은 방식의 합계 조회가 남은 곳은 없다.
- 함께 쓰는 곳: `reservation_new`는 `/reservations/new/`에서만 쓴다(`reservations/urls.py:8`). 「예약 현황」 표도 서울 날짜로 묶어(`reservations/status.py:25`) 한도 판단과 같은 기준이다.
- 속임수: 테스트 데이터의 값에 맞춘 분기나 상수는 없다.

---

# 두 번째 리뷰 (`code-review`)

**결론: 필수 수정 0개 · 참고 2개** (Standards 1개 · Spec 1개)

- 담당 서브에이전트가 첫 리뷰를 읽지 않고 따로 판단한 결과를 메인 대화가 옮겨 적었다.
- 범위: `fixed-2`(`2b00a89`) → `579814b`(`fixed-3`), 앱 파일은 `reservations/views.py` 두 줄
- 명세: `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md` / 규칙: `CLAUDE.md`
- 확인한 명령: `harness/check.py 3` — `[회귀 테스트] 9개 중 9개 통과` · `[재현 테스트] 2개 중 2개 통과`, `harness/mutate.py 3` — `6개 중 6개 잡았다`, `manage.py check` — 문제 없음, `manage.py test` — 40개 통과

## 필수 수정

없음

## 참고

둘 다 이번 수정이 만든 문제가 아니다.

- Spec · `reservations/views.py:65-78` — 합계 조회와 저장이 트랜잭션이나 잠금으로 묶여 있지 않아, 동시에 들어온 두 예약이 한도를 넘길 수 있다(추측, 재현하지 않음). 업무 규칙에 동시 접수 조건은 없다. (첫 리뷰와 같은 지적)
- Standards · `harness/CONTRACT-3.md` 「재현」 표 — 「화면 결과」 · 「규칙과 같나」 칸과 「규칙과 다른 경우」가 비어 있다. CLAUDE.md 「폴더」는 1단계에 채우라고 한다. 「문제 기록」 절이라 베이스라인 뒤에도 채울 수 있다. (새 지적)

## 확인한 규칙

| 축 | 규칙 | 지키나 | 근거 |
|---|---|---|---|
| Standards | 확정한 수정 파일만, 원인에 관련된 코드만 고친다 | 지킨다 | 비교식 두 곳(`reservations/views.py:51` · `:66`)만 바뀌었다 |
| Standards | 테스트 · 업무 문서 · 검증 도구 · seed를 고치지 않는다 | 지킨다 | `baseline-3` 뒤로 해당 경로에 변경이 없다 |
| Standards | 테스트 데이터에 맞춘 분기 · 상수가 없다 | 지킨다 | 저장된 휴무 요일과 입력 날짜로만 판단한다 |
| Spec | RP1 | 지킨다 | `weekday()`와 저장값(`reservations/models.py:14`)이 모두 0 = 월요일 |
| Spec | RP2~RP5 | 지킨다 | `reservations/views.py:47-50` · `:54-61`은 바뀌지 않았고 회귀 테스트가 통과한다 |
| Spec | RP6 · 서울 날짜 | 지킨다 | `reservations/views.py:66`, `bakery/settings.py:59,61`. 08:00 예약(UTC로 전날)도 통과한다 |
| Spec | 제약 1~3 | 지킨다 | 판단 순서(`:47-70`)와 저장(`:72-83`)이 그대로이고, 문구 · 설정 변경이 없다 |
