"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblem(TestCase):
    longMessage = False  # 실패하면 아래에 적은 설명(화면 값)만 보인다

    def buy_walnut(self):
        """골드로 호두 깜빠뉴(정가 4,350원) 2개를 목록 → 상세 → 장바구니 → 주문까지 따라가며 본 값."""
        product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")
        return screen_prices(self.client, product.slug, quantity=2, tier="gold")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    @override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
    def test_c1_cart_equals_detail(self):
        # Given: 할인율 10%, 골드 등급, 호두 깜빠뉴 2개
        # When: 상세 → 장바구니 → 주문
        seen = self.buy_walnut()
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 (규칙: 3,910원 · 3,910 × 2 = 7,820원)
        shown = [seen["cart_unit"], seen["detail"], seen["cart_total"], seen["order_total"]]
        self.assertEqual(
            shown, ["3,910원", "3,910원", "7,820원", "7,820원"],
            f"장바구니 단가 {shown[0]} · 상세 회원가 {shown[1]}, 장바구니 합계 {shown[2]} · 주문 금액 {shown[3]}",
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    @override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15})
    def test_g1_setting_followed(self):
        # Given: 할인율만 15%로 덮어쓴다
        # When: 목록 → 상세 → 장바구니 → 주문
        report = follow_report(self.buy_walnut())
        # Then: 다섯 곳 모두 15%로 계산한 값이다 (4,350 × 85 ÷ 100 = 3,697.5 → 3,690원)
        self.assertEqual(sum(ok for ok, _ in report.values()), 5, describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_single_source(self):
        # Given: 앱 코드(화면이 아니라 코드를 보는 것은 검증 기준이 정한 예외다)
        # When: 설정을 읽는 곳과 할인 숫자를 적은 곳을 센다
        report = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        counts = (len(report["setting_reads"]), len(report["literals"]))
        self.assertEqual(counts, (1, 0), f"설정 참조 {counts[0]}곳(기준 1곳) · 하드코딩 {counts[1]}곳(기준 0곳) {report}")
