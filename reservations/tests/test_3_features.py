"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

기대값은 업무 규칙(docs/rules-3.md)으로 정한 값이다. 데이터는 notes/keep-3.md의 정답 데이터셋이다.
지금 시각은 2026-12-01(화) 14:00으로 고정한다. 본점은 08:00~20:00, 월요일 휴무다.
"""

import re

from django.test import TestCase
from django.utils.html import strip_tags

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DATE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupCase(TestCase):
    """두 테스트 파일이 함께 쓰는 준비와 비교(테스트는 없다)."""

    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.bread = make_category("식빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", self.bread, slug="walnut-campagne")

    def limit_walnut(self, limit):
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=limit)

    def already(self, *booked):
        """먼저 있던 예약을 이것만 남긴다(앞 행의 예약이 한도에 섞이지 않게). booked: (픽업 일시, 수량[, 매장, 상품])"""
        Reservation.objects.all().delete()
        for pickup, quantity, *other in booked:
            store, product = other or (self.store, self.walnut)
            Reservation.objects.create(store=store, product=product, quantity=quantity, pickup_at=at(pickup), created_at=at(NOW))

    def send(self, pickup, quantity=2, store=None):
        """화면에서 예약하고 (결과 문구, 늘어난 예약 수, 늘어난 알림 수)를 돌려준다. 확인 번호는 형식만 보고 뗀다."""
        before = saved_counts()
        with frozen_now(NOW):
            message = reserve(self.client, store or self.store, self.walnut.slug, quantity, *pickup.split(" "))["message"]
        after = saved_counts()
        shown = DONE if re.fullmatch(r"예약 완료: 확인 번호 P\d{5}", message) else message
        return shown, after["reservations"] - before["reservations"], after["notifications"] - before["notifications"]

    def check(self, data, result, expected):
        """받으면 예약 1건 · 알림 1건, 거절하면 안내 문구 그대로이고 0건 · 0건이다(제약 2)."""
        saved = 1 if expected == DONE else 0
        self.assertEqual(
            result, (expected, saved, saved),
            f"{data} → 기대 「{expected}」 예약 {saved}건 · 알림 {saved}건, "
            f"화면 「{result[0]}」 예약 {result[1]}건 · 알림 {result[2]}건",
        )


class PickupFeatures(PickupCase):
    def status_rows(self):
        """예약 화면을 새로 열어 「예약 현황」 표를 (날짜, 매장, 상품, 합계, 한도, 상태) 줄 목록으로 읽는다."""
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        table = re.search(r'<table[^>]*id="reservation-status">(.*?)</table>', html, re.S).group(1)
        cells = [strip_tags(cell).strip() for cell in re.findall(r'<td[^>]*data-col="\w+"[^>]*>(.*?)</td>', table, re.S)]
        return [tuple(cells[i:i + 6]) for i in range(0, len(cells), 6)]

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_saved(self):
        for quantity, expected in [(2, DONE), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                self.already()  # Given: 먼저 있던 예약이 없다
                result = self.send("2026-12-02 11:00", quantity)  # When: 수요일 11:00에 예약한다
                self.check(f"12-02(수) 11:00 {quantity}개", result, expected)  # Then: 문구와 저장된 수

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_hours(self):
        for time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:
            with self.subTest(time=time):
                self.already()  # Given: 먼저 있던 예약이 없다
                result = self.send(f"2026-12-02 {time}")  # When: 수요일 그 시각에 예약한다
                self.check(f"12-02(수) {time}", result, expected)  # Then: 문구와 저장된 수

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time(self):
        for time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:
            with self.subTest(time=time):
                self.already()  # Given: 먼저 있던 예약이 없다
                result = self.send(f"2026-12-01 {time}")  # When: 오늘 그 시각에 예약한다(지금 14:00)
                self.check(f"지금 14:00, 오늘 {time}", result, expected)  # Then: 문구와 저장된 수

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_date_range(self):
        # 어제(11-30)는 휴무인 월요일이지만 날짜 범위를 휴무보다 먼저 보므로 안내는 날짜 범위다(제약 1)
        for day, pickup, expected in [
            ("오늘 12-01(화)", "2026-12-01 17:00", DONE),
            ("어제 11-30(월)", "2026-11-30 17:00", MSG_DATE),
            ("7일째 12-08(화)", "2026-12-08 11:00", DONE),
            ("8일째 12-09(수)", "2026-12-09 11:00", MSG_DATE),
        ]:
            with self.subTest(day=day):
                self.already()  # Given: 먼저 있던 예약이 없다
                result = self.send(pickup)  # When: 그날로 예약한다
                self.check(day, result, expected)  # Then: 문구와 저장된 수

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity(self):
        for quantity, expected in [(1, DONE), (0, MSG_QUANTITY), (10, DONE), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                self.already()  # Given: 먼저 있던 예약이 없다
                result = self.send("2026-12-02 11:00", quantity)  # When: 그 수량으로 예약한다
                self.check(f"{quantity}개", result, expected)  # Then: 문구와 저장된 수

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time(self):
        self.limit_walnut(12)
        for booked, quantity, expected in [
            ([10], 2, DONE),
            ([10], 3, msg_over(2)),
            ([10, 2], 1, msg_over(0)),
            ([10, 10], 1, msg_over(0)),
        ]:
            with self.subTest(booked=booked, quantity=quantity):
                self.already(*[("2026-12-02 11:00", n) for n in booked])  # Given: 한도 12, 같은 시각의 예약
                result = self.send("2026-12-02 11:00", quantity)  # When: 같은 시각에 더 예약한다
                self.check(f"한도 12개, 이미 {sum(booked)}개, 이번 {quantity}개", result, expected)  # Then: 문구와 저장된 수

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    def test_rp6_default_limit(self):
        for quantity, expected in [(2, DONE), (3, msg_over(2))]:
            with self.subTest(quantity=quantity):
                self.already(("2026-12-02 11:00", 10), ("2026-12-02 11:00", 8))  # Given: 한도를 정하지 않은 상품에 18개
                result = self.send("2026-12-02 11:00", quantity)  # When: 같은 시각에 더 예약한다
                self.check(f"기본 한도 20개, 이미 18개, 이번 {quantity}개", result, expected)  # Then: 문구와 저장된 수

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-003
    def test_rp6_other_store_product(self):
        self.limit_walnut(12)
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        milk = make_product("우유 식빵", self.bread, slug="milk-loaf")
        for other, store, product in [("강남점 호두 깜빠뉴", gangnam, self.walnut), ("본점 우유 식빵", self.store, milk)]:
            with self.subTest(other=other):
                self.already(("2026-12-02 11:00", 10, store, product))  # Given: 다른 매장이나 다른 상품에 10개
                result = self.send("2026-12-02 11:00", 10)  # When: 본점 호두 깜빠뉴를 10개 예약한다
                self.check(f"한도 12개, {other} 10개, 이번 10개", result, DONE)  # Then: 문구와 저장된 수

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_only(self):
        # 휴무와 영업시간을 함께 어기는 월요일 19:45는 지금 틀리므로 재현 테스트 C1이 본다
        self.limit_walnut(12)
        ilsan = make_pickup_store("일산점", opens=9, closes=19, closed_weekday=2)
        for broken, store, booked, pickup, quantity, expected in [
            ("수량 · 날짜", self.store, [], "2026-12-09 11:00", 11, MSG_QUANTITY),
            ("날짜 · 휴무(수요일)", ilsan, [], "2026-12-09 11:00", 2, MSG_DATE),
            ("영업시간 · 2시간", self.store, [], "2026-12-01 07:59", 2, MSG_HOURS),
            ("2시간 · 한도", self.store, [("2026-12-01 15:59", 10)], "2026-12-01 15:59", 3, MSG_LEAD),
        ]:
            with self.subTest(broken=broken):
                self.already(*booked)  # Given: 한도까지 어기는 행에만 먼저 있던 예약 10개
                result = self.send(pickup, quantity, store)  # When: 두 규칙을 함께 어기는 예약
                self.check(f"{broken}: {store.name} {pickup} {quantity}개", result, expected)  # Then: 앞 규칙의 안내 하나

    # 기능: 다른 날의 예약은 하루 한도에 세지 않는다(서울 시각의 날짜로 나눈다) (RP7) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_rp7_other_days(self):
        # 서울 08:00은 UTC로 전날 23:00이다: UTC 날짜로 묶는 코드는 둘째 · 셋째 행에서 다른 날을 더한다
        self.limit_walnut(12)
        for booked, pickup in [
            ("2026-12-03 11:00", "2026-12-02 12:00"),
            ("2026-12-03 08:00", "2026-12-02 12:00"),
            ("2026-12-01 19:30", "2026-12-02 08:00"),
        ]:
            with self.subTest(booked=booked, pickup=pickup):
                self.already((booked, 10))  # Given: 한도 12, 다른 날에 10개
                result = self.send(pickup, 10)  # When: 이번 날에 10개를 예약한다
                self.check(f"한도 12개, {booked}에 10개, 이번 {pickup}에 10개", result, DONE)  # Then: 문구와 저장된 수

    # 기능: 「예약 현황」 표가 날짜 · 매장 · 상품별 예약 합계와 「한도 초과」를 보여 준다 (RP8) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_rp8_status_table(self):
        self.limit_walnut(12)
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        milk = make_product("우유 식빵", self.bread, slug="milk-loaf")
        main_label, gangnam_label = "본점 (08:00~20:00, 월요일 휴무)", "강남점 (09:00~21:00, 일요일 휴무)"
        for data, booked, expected in [
            ("같은 날 10 + 2", [("2026-12-02 11:00", 10), ("2026-12-02 12:00", 2)],
             [("12-02(수)", main_label, "호두 깜빠뉴", "12개", "12개", "정상")]),
            ("같은 날 10 + 3", [("2026-12-02 11:00", 10), ("2026-12-02 12:00", 3)],
             [("12-02(수)", main_label, "호두 깜빠뉴", "13개", "12개", "한도 초과")]),
            ("이틀의 08:00에 10 · 3", [("2026-12-02 08:00", 10), ("2026-12-03 08:00", 3)],
             [("12-02(수)", main_label, "호두 깜빠뉴", "10개", "12개", "정상"),
              ("12-03(목)", main_label, "호두 깜빠뉴", "3개", "12개", "정상")]),
            ("매장 · 상품이 다른 2 · 3 · 4",
             [("2026-12-02 11:00", 2), ("2026-12-02 11:00", 3, gangnam, self.walnut),("2026-12-02 11:00", 4, self.store, milk)],
             [("12-02(수)", main_label, "호두 깜빠뉴", "2개", "12개", "정상"),
              ("12-02(수)", gangnam_label, "호두 깜빠뉴", "3개", "20개", "정상"),
              ("12-02(수)", main_label, "우유 식빵", "4개", "20개", "정상")]),
        ]:
            with self.subTest(data=data):
                self.already(*booked)  # Given: 저장된 예약
                rows = self.status_rows()  # When: 예약 화면을 연다
                self.assertCountEqual(rows, expected, f"{data} → 기대 {expected}, 화면 {rows}")  # Then: 표의 줄

    # 기능: 「예약 현황」 표가 날짜 · 매장 · 상품별 예약 합계와 「한도 초과」를 보여 준다 (RP8) · F-PICKUP-011 · T-PICKUP-011-INT-001
    def test_rp8_status_after_reserve(self):
        self.limit_walnut(12)
        for quantity, expected in [(2, "12개"), (3, "10개")]:
            with self.subTest(quantity=quantity):
                self.already(("2026-12-02 11:00", 10))  # Given: 한도 12, 같은 시각에 10개
                shown = self.send("2026-12-02 11:00", quantity)[0]  # When: 예약한 뒤 화면을 다시 연다
                totals = [row[3] for row in self.status_rows()]
                # Then: 받으면 합계가 늘고, 거절하면 그대로다
                self.assertEqual(totals, [expected], f"10개에 {quantity}개 예약(「{shown}」) → 기대 {expected}, 표 {totals}")
