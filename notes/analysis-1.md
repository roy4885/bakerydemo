# 문제 1 상품 목록 — 원인 분석

- 읽은 자료: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md`(요청 1은 아직 초안 한 문장) · `harness/CONTRACT-1.md` 「재현」
- 앱 코드는 고치지 않았다. 아래 확인은 화면용 DB를 읽기만 했다.

## 1. 왜 느린가

상품을 한 번에 가져온 뒤, 표의 줄마다 종류 · 재료 · 재고 · 별점을 DB에 다시 묻는다(N+1 쿼리). 상품 1개에 쿼리 5개다.

코드를 따라간 길: `catalog/urls.py:9` → `catalog/views.py:27` `product_list` → `templates/catalog/product_list.html:17` 반복문 → `catalog/models.py`의 속성

| 언제 | 템플릿 · 뷰 | 쿼리가 나가는 코드 | 쿼리 수 |
|---|---|---|---|
| 상품마다 | `product_list.html:20` 종류 이름 | 외래 키 `category`를 미리 가져오지 않음(`catalog/views.py:29`) | 1 |
| 상품마다 | `product_list.html:23` 주요 재료 | `catalog/models.py:54` `ingredients.order_by("name")` | 1 |
| 상품마다 | `product_list.html:24` 재고 | `catalog/models.py:62` `stocks.filter(…).aggregate(…)` | 1 |
| 상품마다 | `product_list.html:27` 별점 | `catalog/models.py:68` `reviews.filter(…).aggregate(…)` — 같은 줄에서 두 번 읽는다(글자 색 조건, 값) | 2 |
| 요청마다 | 상품 조회 | `catalog/views.py:29` | 1 |
| 요청마다 | 종류 필터 | `catalog/views.py:11` `category_nav` | 1 |
| 종류를 골랐을 때만 | 고른 종류 조회 | `catalog/views.py:33` | 1 |

### 계산한 값과 잰 값

| 화면 | 코드로 계산한 식 | 계산 | 잰 값 | 같나 |
|---|---|---|---|---|
| 케이크 | 5 × 20 + 3 | 103 | 103 | 같다 |
| 식빵·하드빵 | 5 × 120 + 3 | 603 | 603 | 같다 |
| 전체 | 5 × 600 + 2 | 3,002 | 3,002 | 같다 |

실제 SQL을 종류별로 세어도 같다. 전체 목록: 별점 1,200 · 종류 600 · 재료 600 · 재고 600 · 상품 1 · 종류 필터 1.

## 2. 어떻게 고치나

| 비교 | 방법 A: 관련 데이터를 묶어 가져오고 모델 속성이 그것으로 계산 (추천) | 방법 B: DB에서 상품별 값을 계산해 붙이기 |
|---|---|---|
| 내용 | 뷰에 `select_related("category")` · `prefetch_related("ingredients", "stocks__store", "reviews")`. 세 속성은 `.all()`로 읽어 Python에서 거르고 정렬 · 합산 | 뷰에서 재고 합 · 별점 합 · 리뷰 수를 서브쿼리로 `annotate`, 재료는 `prefetch_related`. 템플릿은 새 값을 읽음 |
| 바꾸는 파일 | 2개: `catalog/views.py` · `catalog/models.py` | 최소 2개(뷰 · 템플릿)이나 별점 · 재료 규칙이 두 곳에 생긴다. 규칙을 한 곳에 두려면 모델까지 3개 |
| 쿼리 수 | 전체 6개, 종류별 7개 | 전체 3개, 종류별 4개(추측 — 실행하지 않음) |
| 장점 | 템플릿은 그대로다. 규칙 계산이 한 곳에 남아 목록과 상세의 별점이 갈리지 않는다 | 쿼리와 메모리를 더 적게 쓴다 |
| 위험 | 리뷰 · 재고 행을 메모리에 올린다(지금 리뷰 2,093 · 재고 2,792행). 숨김 리뷰 · 휴업 매장 제외와 반올림을 Python에서 지켜야 한다 | 재고와 리뷰를 한 번에 조인해 더하면 값이 부풀 수 있어 서브쿼리가 필요하다 |

**추천: 방법 A.** 규칙을 한 곳에 둔 채 바꾸는 파일이 더 적고, 완료 조건(상품 수와 무관, 8개 이하)을 채운다.

- 두 파일을 함께 바꿔야 한다. 뷰에 `prefetch_related`만 더하면 모델의 `order_by` · `filter`가 쿼리를 새로 내보내 상품별 쿼리가 남는다.
- 미리 확인한 것: 앱 파일은 그대로 두고 방법 A의 조회와 계산을 Django 셸에서 흉내 냈다. 상품 600개의 종류 · 재료 · 재고 · 별점이 지금 속성값과 모두 같았고, 쿼리는 5개였다(종류 필터 1개를 더하면 전체 화면 6개). 이 데이터에서 같다는 뜻이며, 경계 값은 테스트로 지켜야 한다.
- 제외한 방법: 페이지 나누기(제약 1 위반) · 화면 결과 캐시(제약 2, R7 위반).

## 3. 어디까지 영향이 가나

| 바꿀 코드 | 영향을 받는 기능 | 쓰는 곳 |
|---|---|---|
| `catalog/views.py:product_list` | 목록에 나오는 상품(R1), 나열 순서(R2), 종류 칸의 이름(새 기능), 변경의 즉시 반영(R7) | `catalog/urls.py:9` · `product_list.html:17,20` |
| `catalog/models.py:Product.ingredient_names` | 목록의 주요 재료 칸(R3) | `product_list.html:23` |
| `catalog/models.py:Product.stock_total` | 목록의 재고 칸(R4) | `product_list.html:24-25` |
| `catalog/models.py:Product.rating_summary` | 목록의 별점 칸(R5)과 **상품 상세의 리뷰 머리 별점**(R5) | `product_list.html:27` · `product_detail.html:21` |

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `reservations/` 전체 · seed · 검증 도구
- 함께 영향받는 화면: 상품 상세 `/products/<slug>/`의 별점. 상세의 재료 목록과 매장 재고는 `catalog/shop_views.py:24-25`가 따로 조회하므로 영향이 없다.
- 영향 없음: 홈(`category_nav`는 바꾸지 않는다) · 장바구니 · 주문 · 픽업 예약(세 속성을 쓰지 않는다) · 상세 링크(R6, 템플릿을 바꾸지 않는다). R6은 회귀 테스트로는 그대로 지킨다.

## 4. 테스트로 지킬 기능 후보

`notes/keep-1.md`에는 지금 「재고가 없으면 품절」 하나만 있다. 아래가 빠져 있다.

- 판매 중인 상품만 보인다(R1)
- 종류 순서, 같은 종류 안에서는 상품명 가나다순(R2)
- 종류 칸에 그 상품의 종류 이름이 보인다(새 기능)
- 주요 재료는 가나다순 3개까지, 나머지는 「외 N개」(R3) — 3개와 4개
- 재고는 영업 중인 매장만 더한다(R4) — 영업 0 + 휴업 5 → 「품절」
- 별점은 숨김 리뷰를 빼고 반올림한다(R5) — 4.25 → 「4.3 (4)」, 숨김 리뷰만 있으면 「리뷰 없음」
- 상품 상세의 별점도 목록과 같다(R5)
- 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다(R7)
