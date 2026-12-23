# 문제 2 회원가 — 코드 리뷰

**결론: 필수 수정 0개 · 참고 2개**

## 본 범위

- 비교한 태그: `baseline-2` (커밋하지 않은 변경과 새 파일 포함)
- 바뀐 앱 파일: `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` — 검증 기준의 「수정 파일」 5개와 같다. 테스트 · 검증 기준 · 검증 도구 · 업무 문서 · `bakery/settings.py`는 바뀌지 않았다.
- 함께 읽은 곳: `catalog/shop_views.py` 전체 · `catalog/templatetags/bakery_format.py` · `bakery/settings.py:43,69` · 장바구니와 주문 완료 템플릿 · `harness/problems/p2_member_price.py`. 회원가 · 할인율을 쓰는 곳은 앱 전체를 검색해 확인했다.
- 확인한 명령
  - `harness/check.py 2`: `[회귀 테스트] 6개 중 6개 통과` · `[재현 테스트] 3개 중 3개 통과`
  - `harness/mutate.py 2`: `문제 2 — 2개 중 2개 잡았다` (고친 뒤 코드용 2개만 돌았고, 둘 다 G2를 보는 버그다)
  - 계산 함수 조회(데이터 변경 없음): 할인율 0 · 10 · 12.5 · 15 · 100%와 정가 0 · 9 · 2,990 · 4,350 · 4,355 · 4,356 · 5,000원

## 필수 수정

| 파일:줄 | 무엇이 틀리나 | 입력 → 틀린 결과 | 어긴 규칙 |
|---|---|---|---|
| 없음 | | | |

## 참고

- `catalog/pricing.py:14-15` — 할인율이 0이면 등급과 관계없이 정가를 그대로 돌려준다. 골드 할인율을 0%로 두고 정가가 4,355원이면 4,355원이 나온다. P2 식을 글자대로 쓰면 4,350원이다. 지금 설정은 10%이고 화면용 DB의 상품 615개는 모두 정가가 10원 단위라 지금은 차이가 없다. 할인이 0%일 때도 버릴지는 업무 규칙에 따로 적혀 있지 않다.
- `catalog/context_processors.py:5` — `TIER_LABELS = {`가 `TIER_LABELS ={`로 바뀌었다. 동작은 같지만 원인과 관계없는 변경이라 되돌리면 diff가 깨끗해진다.

## 확인한 규칙

| 규칙 | 지키나 | 근거 |
|---|---|---|
| P1 일반은 정가 | 지킨다 | `catalog/pricing.py:14-15` — 할인율 0이면 정가 그대로(4,355원도 4,355원). `bakery/settings.py:69`의 일반 할인율은 0 |
| P2 골드 회원가, 10원 미만 버림 | 지킨다(0%일 때는 「참고」) | `catalog/pricing.py:16-17`. 목록 `catalog/templatetags/member.py:17` · 상세 `catalog/shop_views.py:17` · 장바구니 `:63` · 주문 `:82`가 같은 함수를 쓴다. 10%에서 4,350 → 3,910 · 4,355 → 3,910 · 4,356 → 3,920원 |
| P3 줄 금액과 합계 | 지킨다 | `catalog/shop_views.py:64-65`(장바구니) · `:83-87`(주문) |
| P4 배너 할인율 = 적용 할인율 | 지킨다 | `templates/partials/header_extra.html:11` ← `catalog/context_processors.py:13` ← `catalog/pricing.py:8`. 회원가 계산과 같은 함수로 읽는다 |
| 제약 1 설정 한 곳 | 지킨다 | 설정을 읽는 곳은 `catalog/pricing.py:8`뿐이다(G2 통과) |
| 제약 2 화면 코드에 숫자 · 버림 규칙 없음 | 지킨다 | 뷰 · 템플릿 · 필터에 할인 숫자와 버림 계산이 없다. 버림은 `catalog/pricing.py:17` 한 곳 |
| 제약 3 설정값 유지 | 지킨다 | `bakery/settings.py:69`는 10% 그대로 |
| 제약 4 표시 형식 · 화면 구성 유지 | 지킨다 | 템플릿 변경은 배너의 숫자 자리 하나뿐이고, 금액은 그대로 `won` 필터로 보인다 |

- 원인: 장바구니의 반올림, 장바구니 · 주문 · 배너의 직접 적은 할인 숫자가 모두 없어졌다.
- 함께 쓰는 곳: 홈과 픽업 예약의 머리글 배너 · 등급 · 장바구니 개수는 P4 · P5 · P6 통과로 확인했다.
- 속임수: 테스트 데이터의 값에 맞춘 분기나 상수는 없다.

---

# 두 번째 리뷰 (`code-review`)

**결론: 필수 수정 0개 · 참고 2개** (Standards 0개 · Spec 2개)

- 담당 서브에이전트가 첫 리뷰를 읽지 않고 따로 판단한 결과를 메인 대화가 옮겨 적었다.
- 범위: `baseline-2` → `fixed-2`(`2b00a89`), 앱 파일 5개
- 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md` / 규칙: `CLAUDE.md`
- 확인한 명령: `harness/check.py 2` — `[회귀 테스트] 6개 중 6개 통과` · `[재현 테스트] 3개 중 3개 통과`, `manage.py check` — 문제 없음. 뮤테이션은 돌리지 않았다.

## 필수 수정

없음

## 참고

아래 결과는 코드를 읽고 계산한 것이고, 실행해서 재현하지는 않았다.

- Spec · `catalog/pricing.py:14-15` — 골드 할인율 0%, 정가 4,355원이면 코드는 4,355원, P2 식은 4,350원이다. 고치기 전 목록 · 상세는 4,350원이었다. 지금 설정(10%)과 요청(15%)에서는 생기지 않는다. 0%일 때의 뜻은 운영팀이 정할 일이다. 이 분기는 일반 등급의 정가(P1)를 지키므로 그냥 지우면 안 된다. (첫 리뷰와 같은 지적)
- Spec · `catalog/context_processors.py:13` · `catalog/pricing.py:8` — 설정에서 `"basic"` 키를 지우면 일반 등급은 홈과 픽업 예약까지 모든 화면에서 `KeyError`가 난다. 고치기 전에는 상세 화면만 그랬다. 골드 숫자만 바꾸면 생기지 않는다. (새 지적)

## 확인한 규칙

| 축 | 규칙 | 지키나 | 근거 |
|---|---|---|---|
| Standards | 확정한 수정 파일만, 원인에 관련된 코드만 고친다 | 지킨다 | 바뀐 앱 파일 5개가 「수정 파일」과 같고, 금액 계산 · 할인율 읽기 · 배너 문구와 딸린 import만 바뀌었다 |
| Standards | 테스트 · 검증 기준 · 업무 문서 · 검증 도구 · seed를 고치지 않는다 | 지킨다 | 해당 경로에 변경이 없다 |
| Standards | 테스트 데이터에 맞춘 분기 · 상수가 없다 | 지킨다 | `catalog/pricing.py:11-17` |
| Spec | P1 · P2 | 지킨다(골드 0%는 「참고」) | `catalog/pricing.py:14-17`, 네 화면이 같은 함수를 쓴다 |
| Spec | P3 | 지킨다 | `catalog/shop_views.py:64-65` · `:83-87` |
| Spec | P4 | 지킨다 | `templates/partials/header_extra.html:11` ← `catalog/context_processors.py:13` |
| Spec | 제약 1~4 | 지킨다 | 설정을 읽는 곳은 `catalog/pricing.py:8` 하나, 뷰 · 템플릿에 할인 숫자 없음, `bakery/settings.py` 변경 없음, 템플릿 변경은 배너 숫자 하나 |
