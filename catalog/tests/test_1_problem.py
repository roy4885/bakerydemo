"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products
from catalog.tests.pages import read_rows

MAX_QUERIES = 8  # 검증 기준 「재현 테스트」 표의 통과 조건


class ProductListProblem(TestCase):
    def open_list(self, expected_rows):
        """목록을 한 번 열 때의 쿼리 수. 상품이 모두 보이는지도 확인한다(나눠 보이면 비교가 뜻을 잃는다)."""
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        shown = len(read_rows(response.content))
        self.assertEqual(shown, expected_rows, f"상품 {expected_rows}개를 넣었는데 화면에 {shown}줄")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count(self):
        make_products(5)
        few = self.open_list(5)
        make_products(20)
        many = self.open_list(25)

        message = f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)"
        self.assertEqual(many - few, 0, message)
        self.assertLessEqual(many, MAX_QUERIES, f"{message}, 기준 {MAX_QUERIES}개 이하")
