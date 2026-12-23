# 기능 매핑 — 기능 ID · 기능 · 코드

ID 규칙은 CLAUDE.md 「기능 ID · 테스트 ID」를 따른다. 담당 서브에이전트는 직접 쓰지 않고, 메인 대화가 보고를 받아 한 번에 적는다.
코드 칸은 고치기 전 기준이다. 「번호」는 검증 기준의 번호이고, `—`는 검증 기준 표에 아직 없는 새 기능이다(테스트 단계에서 번호를 붙인다).

## PRICING — 회원가 (문제 2)

| 기능 ID | 번호 | 기능 | 코드 (파일:함수) |
|---|---|---|---|
| F-PRICING-001 | P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `cart_view` · `order_create`, `catalog/context_processors.py:member`, `templates/catalog/product_list.html` |
| F-PRICING-002 | P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price`, `catalog/shop_views.py:product_detail` · `cart_view` · `order_create` |
| F-PRICING-003 | P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `order_create` |
| F-PRICING-004 | P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`, `catalog/context_processors.py:member` |
| F-PRICING-005 | C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `product_detail` |
| F-PRICING-006 | G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:product_detail` · `cart_view` · `order_create`, `catalog/templatetags/member.py:member_price`, `templates/partials/header_extra.html` |
| F-PRICING-007 | G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | F-PRICING-006과 같다 |
| F-PRICING-009 | — | 일반 등급에는 헤더 배너가 보이지 않는다 | `templates/partials/header_extra.html` |

- F-PRICING-008은 문제 1의 골드 회원가 칸 자리로 비워 두었다(참여자가 정한다).
- 추천안대로 고치면 할인율 읽기와 회원가 계산은 `catalog/pricing.py`(아직 없는 파일)로 옮겨 간다. 수정 뒤 코드 칸을 고쳐 적는다.

## PICKUP — 픽업 예약 (문제 3)

| 기능 ID | 번호 | 기능 | 코드 (파일:함수) |
|---|---|---|---|
| F-PICKUP-001 | OK | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` |
| F-PICKUP-002 | RP2 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` |
| F-PICKUP-003 | RP3 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` |
| F-PICKUP-004 | RP4 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` |
| F-PICKUP-005 | RP5 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` |
| F-PICKUP-006 | RP6 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` |
| F-PICKUP-007 | PRIO | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` |
| F-PICKUP-008 | C1 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` |
| F-PICKUP-009 | C2 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` |
| F-PICKUP-010 | — | 다른 날의 예약은 하루 한도에 세지 않는다(서울 시각의 날짜로 나눈다) | `reservations/views.py:reservation_new` |
| F-PICKUP-011 | — | 「예약 현황」 표가 날짜 · 매장 · 상품별 예약 합계와 「한도 초과」를 보여 준다 | `reservations/status.py:daily_status` |

- 휴무 요일이 본점과 다른 매장(강남점 · 판교점 · 일산점)의 휴무 판단은 F-PICKUP-008과 같은 기능이라 ID를 따로 매기지 않았다. 재현 테스트의 데이터로 넣는다.

## COMMON — 업무 규칙이 없는 공통

| 기능 ID | 번호 | 기능 | 코드 (파일:함수) |
|---|---|---|---|
| F-COMMON-001 | — | 머리글에 고른 등급과 장바구니 개수가 보인다 | `catalog/context_processors.py:member`, `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` |
