"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기대값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 데이터는 notes/keep-1.md의 정답 데이터셋이다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListFeatures(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 화면이 열리지 않는다")
        return read_rows(response.content)

    def check_cells(self, column, cases):
        """cases: [(상품명, 넣은 데이터 설명, 기대한 화면 글자)] — 목록의 그 칸을 읽어 비교한다."""
        rows = by_name(self.rows())
        for name, data, expected in cases:
            with self.subTest(data=data):
                actual = rows[name][column]
                self.assertEqual(actual, expected, f"{data} → 기대 「{expected}」, 화면 「{actual}」")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_active_only(self):
        cake = make_category("케이크", "cake")
        for name in ["녹차 롤", "딸기 롤", "호두 롤"]:
            make_product(name, cake)
        make_product("단종 롤", cake, is_active=False)

        for url in ["/products/", "/products/?category=cake"]:
            with self.subTest(url=url):
                shown = names(self.rows(url))
                self.assertEqual(len(shown), 3, f"{url} 판매 중 3개 + 중지 1개 → 기대 3줄, 화면 {len(shown)}줄")
                self.assertNotIn("단종 롤", shown, f"{url} 판매 중지 상품 「단종 롤」이 보인다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order(self):
        # 넣은 순서 그대로 보여 주는 코드가 통과하지 않게, 종류와 상품을 정답과 다른 순서로 넣는다
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)

        expected = ["녹차 롤", "호두 롤", "우유 식빵"]
        shown = names(self.rows())
        self.assertEqual(shown, expected, f"기대 {', '.join(expected)} / 화면 {', '.join(shown)}")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_boundary(self):
        cake = make_category()
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])

        self.check_cells("ingredients", [
            ("재료 셋", "재료 3개", "밀가루, 버터, 호두"),
            ("재료 넷", "재료 4개", "밀가루, 버터, 설탕 외 1개"),
            ("재료 다섯", "재료 5개", "달걀, 밀가루, 버터 외 2개"),
        ])

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary(self):
        cake, main = make_category(), make_store("본점")
        make_product("영개", cake, stocks=[(main, 0)])
        make_product("한개", cake, stocks=[(main, 1)])

        self.check_cells("stock", [
            ("영개", "영업 매장 재고 0개", "품절"),
            ("한개", "영업 매장 재고 1개", "1개"),
        ])

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only(self):
        cake = make_category()
        main, gangnam, closed = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰를 여러 개 둔다: 재고와 리뷰를 한 쿼리에서 조인하면 합계가 부푼다
        make_product("세 매장", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[4, 5, 3])
        make_product("휴업만", cake, stocks=[(main, 0), (closed, 5)])

        self.check_cells("stock", [
            ("세 매장", "영업 3 + 4, 휴업 10", "7개"),
            ("휴업만", "영업 0, 휴업 5", "품절"),
        ])

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_list_rating(self):
        cake = make_category()
        # 재고를 두 행 둔다: 재고와 리뷰를 한 쿼리에서 조인하면 리뷰 수가 부푼다
        stocks = [(make_store("본점"), 3), (make_store("강남점"), 4)]
        make_product("올림", cake, stocks=stocks, reviews=[4, 4, 5, 4, (1, True)])
        make_product("버림", cake, reviews=[5, 4, 4, 4, 4, 4, 4])
        make_product("리뷰 0개", cake)
        make_product("숨김만", cake, reviews=[(1, True)])

        self.check_cells("rating", [
            ("올림", "리뷰 4 · 4 · 5 · 4 + 숨김 1", "4.3 (4)"),
            ("버림", "리뷰 5점 1개 + 4점 6개", "4.1 (7)"),
            ("리뷰 0개", "리뷰 0개", "리뷰 없음"),
            ("숨김만", "숨김 리뷰만 1개", "리뷰 없음"),
        ])

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_rating(self):
        cake = make_category()
        cases = [
            (make_product("올림", cake, reviews=[4, 4, 5, 4, (1, True)]), "리뷰 4 · 4 · 5 · 4 + 숨김 1", "4.3 (4)"),
            (make_product("숨김만", cake, reviews=[(1, True)]), "숨김 리뷰만 1개", "리뷰 없음"),
        ]
        for product, data, expected in cases:
            with self.subTest(data=data):
                html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
                head = RATING_HEAD.search(html)
                self.assertIsNotNone(head, "상품 상세에 리뷰 머리의 별점이 없다")
                actual = head.group(1).strip()
                self.assertEqual(actual, expected, f"상세 {data} → 기대 「{expected}」, 화면 「{actual}」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_detail_link(self):
        make_product("녹차 롤", make_category("케이크", "cake"), slug="cake-001")

        href = by_name(self.rows())["녹차 롤"]["href"]
        self.assertEqual(href, "/products/cake-001/", f"기대 /products/cake-001/, 화면 {href}")
        self.assertContains(self.client.get(href), '<h1 id="product-name">녹차 롤</h1>', html=True)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("녹차 롤", make_category(), stocks=[(main, 3), (gangnam, 4)])

        self.check_cells("stock", [("녹차 롤", "본점 3 + 강남점 4", "7개")])
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.check_cells("stock", [("녹차 롤", "본점을 8로 바꾼 뒤", "12개")])

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change(self):
        product = make_product("녹차 롤", make_category(), reviews=[4, 4, 5, 4])

        self.check_cells("rating", [("녹차 롤", "리뷰 4 · 4 · 5 · 4", "4.3 (4)")])
        Review.objects.filter(product=product, rating=5).update(is_hidden=True)
        self.check_cells("rating", [("녹차 롤", "5점 리뷰를 숨긴 뒤", "4.0 (3)")])

    # 종류 칸에 그 상품의 종류 이름이 보인다
    def test_r8_category_name(self):
        make_product("우유 식빵", make_category("식빵", "bread", display_order=2))
        make_product("녹차 롤", make_category("케이크", "cake", display_order=1))

        self.check_cells("category", [
            ("녹차 롤", "케이크 상품", "케이크"),
            ("우유 식빵", "식빵 상품", "식빵"),
        ])
