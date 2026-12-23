"""문제 3 픽업 예약 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

기대값은 업무 규칙(docs/rules-3.md)의 RP1 · RP6 · 제약 1 · 제약 2로 정한 값이다. 지금 = 2026-12-01(화) 14:00.
"""

from reservations.tests.flow import make_pickup_store
from reservations.tests.test_3_features import DONE, PickupCase, msg_over


def msg_closed(weekday, store):
    return f"선택한 날({weekday}요일)은 {store} 휴무일입니다."


class PickupProblem(PickupCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_main_store(self):
        for day, pickup, expected in [
            ("월요일 11:00", "2026-12-07 11:00", msg_closed("월", "본점")),
            ("일요일 11:00", "2026-12-06 11:00", DONE),
            ("월요일 19:45(영업시간도 어김)", "2026-12-07 19:45", msg_closed("월", "본점")),
        ]:
            with self.subTest(day=day):
                self.already()  # Given: 월요일 휴무인 본점, 먼저 있던 예약이 없다
                result = self.send(pickup)  # When: 그날로 예약한다
                self.check(f"본점(월요일 휴무) {day}", result, expected)  # Then: 문구와 저장된 수

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_other_stores(self):
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)
        pangyo = make_pickup_store("판교점", opens=10, closes=20, closed_weekday=1)
        ilsan = make_pickup_store("일산점", opens=9, closes=19, closed_weekday=2)
        for store, day, pickup, expected in [
            (gangnam, "일요일", "2026-12-06 11:00", msg_closed("일", "강남점")),
            (gangnam, "토요일", "2026-12-05 11:00", DONE),
            (pangyo, "화요일", "2026-12-08 11:00", msg_closed("화", "판교점")),
            (pangyo, "월요일", "2026-12-07 11:00", DONE),
            (ilsan, "수요일", "2026-12-02 11:00", msg_closed("수", "일산점")),
            (ilsan, "화요일", "2026-12-08 11:00", DONE),
        ]:
            with self.subTest(store=store.name, day=day):
                self.already()  # Given: 휴무 요일이 본점과 다른 매장, 먼저 있던 예약이 없다
                result = self.send(pickup, store=store)  # When: 휴무일이나 그 전날로 예약한다
                self.check(f"{store.name} {day}", result, expected)  # Then: 문구와 저장된 수

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_day_total(self):
        # 서울 08:00은 UTC로 전날 23:00이다: UTC 날짜로 묶는 코드는 08:00의 10개를 놓친다
        self.limit_walnut(12)
        for booked, quantity, expected in [
            ([("11:00", 10)], 3, msg_over(2)),
            ([("11:00", 10)], 2, DONE),
            ([("08:00", 10)], 3, msg_over(2)),
            ([("08:00", 10)], 2, DONE),
            ([("11:00", 5), ("15:00", 5)], 3, msg_over(2)),
        ]:
            with self.subTest(booked=booked, quantity=quantity):
                self.already(*[(f"2026-12-02 {time}", n) for time, n in booked])  # Given: 한도 12, 같은 날 다른 시각의 예약
                result = self.send("2026-12-02 12:00", quantity)  # When: 같은 날 12:00에 예약한다
                data = " + ".join(f"{time} {n}개" for time, n in booked)
                self.check(f"한도 12개, 12-02 {data}, 이번 12:00에 {quantity}개", result, expected)  # Then: 문구와 저장된 수
