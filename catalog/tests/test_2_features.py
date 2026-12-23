"""문제 2 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기대값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 데이터는 notes/keep-2.md의 정답 데이터셋이다.
할인율은 테스트 안에서 10%로 고정한다 — 운영팀이 설정값을 바꿔도 정답이 흔들리지 않는다.
장바구니의 골드 단가 · 합계는 지금 틀린 값이라 여기서 보지 않는다(재현 테스트 C1).
"""

import re

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier

HEADER_TIER = re.compile(r'id="tier-select".*?<option[^>]*\bselected\b[^>]*>(.*?)</option>', re.S)
HEADER_URLS = ["/", "/reservations/new/"]  # 상품과 무관한 화면의 머리글: 홈 · 픽업 예약


@override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
class MemberPriceFeatures(TestCase):
    longMessage = False  # 실패하면 아래에 적은 설명(넣은 데이터 · 기대한 값 · 화면 값)만 보인다

    def html(self, url, client=None):
        response = (client or self.client).get(url)
        self.assertEqual(response.status_code, 200, f"{url} 화면이 열리지 않는다")
        return response.content.decode("utf-8")

    def add_to_cart(self, client, items):
        """items: [(정가, 수량)] — 정가마다 상품을 하나 만들어 담고, 만든 상품의 slug를 순서대로 돌려준다."""
        slugs = []
        for price, quantity in items:
            slug = make_product("빵", make_category(), price=price).slug
            client.post(f"/cart/add/{slug}/", {"quantity": quantity})
            slugs.append(slug)
        return slugs

    def six_screens(self, tier):
        """그 등급으로 연 여섯 화면의 HTML — 머리글은 모든 화면이 함께 쓴다."""
        set_tier(self.client, tier)
        slug = self.add_to_cart(self.client, [(5000, 1)])[0]
        screens = {
            "홈": self.html("/"),
            "상품 목록": self.html("/products/"),
            "상품 상세": self.html(f"/products/{slug}/"),
            "장바구니": self.html("/cart/"),
            "픽업 예약": self.html("/reservations/new/"),
        }
        screens["주문 완료"] = self.client.post("/order/", follow=True).content.decode("utf-8")
        self.assertIn('id="order-total"', screens["주문 완료"], "주문 완료 화면이 열리지 않는다")
        return screens

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_price_by_tier(self):
        cases = [
            ("basic", ["list", "detail", "cart_unit", "order_unit"], "4,350원"),
            ("gold", ["list", "detail", "order_unit"], "3,910원"),
        ]
        for tier, screens, expected in cases:
            with self.subTest(tier=tier):
                # Given: 정가 4,350원 상품
                product = make_product("호두 깜빠뉴", make_category(), price=4350)
                # When: 그 등급으로 목록 → 상세 → 장바구니 → 주문
                seen = screen_prices(self.client, product.slug, tier=tier)
                # Then: 화면마다 정답 단가가 보인다
                shown = {screen: seen[screen] for screen in screens}
                self.assertEqual(shown, dict.fromkeys(screens, expected), f"4,350원 · {tier} → 기대 {expected}, 화면 {shown}")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floor(self):
        cases = [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원"), (4355, "3,910원"), (4356, "3,920원")]
        for price, expected in cases:
            with self.subTest(price=price):
                # Given: 정가가 price인 상품
                product = make_product("빵", make_category(), price=price)
                # When: 골드로 목록 → 상세 → 주문
                seen = screen_prices(self.client, product.slug, tier="gold")
                # Then: 세 화면 모두 정답
                shown = [seen["list"], seen["detail"], seen["order_unit"]]
                self.assertEqual(shown, [expected] * 3, f"정가 {price}원 → 기대 {expected}, 화면 {shown}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_and_total(self):
        cases = [
            ("basic", [(4350, 2)], ["장바구니", "주문 완료"], ["8,700원"], "8,700원"),
            ("basic", [(4350, 2), (5000, 3)], ["장바구니", "주문 완료"], ["8,700원", "15,000원"], "23,700원"),
            ("gold", [(4350, 2), (2990, 3)], ["주문 완료"], ["7,820원", "8,070원"], "15,890원"),
        ]
        for tier, items, screens, lines, total in cases:
            with self.subTest(tier=tier, items=items):
                # Given: 그 등급으로 상품을 담은 장바구니
                set_tier(self.client, tier)
                slugs = self.add_to_cart(self.client, items)
                # When: 장바구니를 열고 주문한다
                pages = {
                    "장바구니": (self.html("/cart/"), "cart-total"),
                    "주문 완료": (self.client.post("/order/", follow=True).content.decode("utf-8"), "order-total"),
                }
                # Then: 화면마다 줄 금액과 합계가 정답이다
                shown = {}
                for screen in screens:
                    html, total_id = pages[screen]
                    line_of = {row["slug"]: row["line_total"] for row in _rows(html, "data-line")}
                    shown[screen] = ([line_of.get(slug) for slug in slugs], _text(html, total_id))
                expected = dict.fromkeys(screens, (lines, total))
                self.assertEqual(shown, expected, f"{tier} {items} → 기대 {lines} 합계 {total}, 화면 {shown}")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_every_screen(self):
        # Given: 골드 등급, 할인율 10%
        expected = "골드 회원 10% 할인"
        # When: 머리글이 있는 여섯 화면을 연다
        screens = self.six_screens("gold")
        # Then: 화면마다 배너에 10%가 보인다
        for screen in ["홈", "상품 목록", "상품 상세", "장바구니", "주문 완료", "픽업 예약"]:
            with self.subTest(screen=screen):
                shown = _text(screens[screen], "member-banner")
                self.assertEqual(shown, expected, f"골드 · {screen} → 기대 「{expected}」, 화면 「{shown}」")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-002
    def test_p4_banner_equals_applied_rate(self):
        for price, member_price, banner in [(5000, "4,500원", "골드 회원 10% 할인")]:
            with self.subTest(price=price):
                # Given: 버릴 끝자리가 없어 회원가에서 할인율이 그대로 드러나는 상품
                product = make_product("빵", make_category(), price=price)
                # When: 골드로 목록 → 상세 → 주문
                seen = screen_prices(self.client, product.slug, tier="gold")
                # Then: 적용한 금액도 배너도 10%다
                shown = [seen["list"], seen["detail"], seen["order_unit"], seen["banner"]]
                expected = [member_price] * 3 + [banner]
                self.assertEqual(shown, expected, f"정가 {price}원 → 기대 {expected}, 화면 {shown}")

    # 기능: 일반 등급에는 헤더 배너가 보이지 않는다 (P5) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_p5_no_banner_every_screen(self):
        # Given: 일반 등급
        # When: 머리글이 있는 여섯 화면을 연다
        screens = self.six_screens("basic")
        # Then: 어느 화면에도 배너가 없다(「0% 할인」 같은 배너도 안 된다)
        for screen in ["홈", "상품 목록", "상품 상세", "장바구니", "주문 완료", "픽업 예약"]:
            with self.subTest(screen=screen):
                shown = _text(screens[screen], "member-banner")
                self.assertNotIn('id="member-banner"', screens[screen], f"일반 · {screen} → 기대 배너 없음, 화면 「{shown}」")

    # 기능: 일반 등급에는 헤더 배너가 보이지 않는다 (P5) · F-PRICING-009 · T-PRICING-009-FUNC-002
    def test_p5_no_banner_after_tier_change(self):
        for data, tiers in [("등급을 고르지 않은 첫 방문", []), ("골드에서 일반으로 되돌림", ["gold", "basic"])]:
            with self.subTest(data=data):
                # Given: 새 방문자가 등급을 차례로 고른다
                client = self.client_class()
                for tier in tiers:
                    set_tier(client, tier)
                # When: 홈과 픽업 예약을 연다
                pages = {url: self.html(url, client) for url in HEADER_URLS}
                # Then: 두 화면 모두 배너가 없다
                shown = [url for url, html in pages.items() if 'id="member-banner"' in html]
                self.assertEqual(shown, [], f"{data} → 기대 배너 없음, 배너가 보인 화면 {shown}")

    # 기능: 머리글에 고른 등급과 장바구니 개수가 보인다 (P6) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_p6_header_tier(self):
        cases = [
            ("등급을 고르지 않은 첫 방문", [], "일반"),
            ("골드를 고름", ["gold"], "골드"),
            ("골드에서 일반으로 되돌림", ["gold", "basic"], "일반"),
        ]
        for data, tiers, expected in cases:
            with self.subTest(data=data):
                # Given: 새 방문자가 등급을 차례로 고른다
                client = self.client_class()
                for tier in tiers:
                    set_tier(client, tier)
                # When: 홈과 픽업 예약을 연다
                found = [HEADER_TIER.search(self.html(url, client)) for url in HEADER_URLS]
                # Then: 머리글의 등급 선택에 고른 등급이 보인다
                shown = [match.group(1).strip() if match else "" for match in found]
                self.assertEqual(shown, [expected] * 2, f"{data} → 기대 「{expected}」, 화면 {shown}")

    # 기능: 머리글에 고른 등급과 장바구니 개수가 보인다 (P6) · F-COMMON-001 · T-COMMON-001-INT-001
    def test_p6_header_cart_count(self):
        cases = [
            ("아무것도 담지 않음", [], False, "장바구니 (0)"),
            ("두 상품을 2개와 3개 담음", [(4350, 2), (5000, 3)], False, "장바구니 (5)"),
            ("두 상품을 2개와 3개 담아 주문함", [(4350, 2), (5000, 3)], True, "장바구니 (0)"),
        ]
        for data, items, order, expected in cases:
            with self.subTest(data=data):
                # Given: 새 방문자가 상품을 담고, 필요하면 주문까지 한다
                client = self.client_class()
                self.add_to_cart(client, items)
                if order:
                    done = client.post("/order/", follow=True).content.decode("utf-8")
                    self.assertIn('id="order-total"', done, "주문 완료 화면이 열리지 않는다")
                # When: 홈과 픽업 예약을 연다
                shown = [_text(self.html(url, client), "nav-cart") for url in HEADER_URLS]
                # Then: 머리글에 담은 수량의 합이 보인다
                self.assertEqual(shown, [expected] * 2, f"{data} → 기대 「{expected}」, 화면 {shown}")
