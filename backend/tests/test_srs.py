"""间隔重复 SM-2：错词推迟复习，对了拉长间隔。"""

from datetime import date, timedelta

from app.services.srs_service import apply_sm2, quality_from_correct


class TestApplySm2:
    def test_wrong_answer_resets_to_tomorrow(self):
        today = date(2026, 8, 20)
        result = apply_sm2(ef=2.5, interval=6, repetitions=3, quality=1, today=today)
        assert result.repetitions == 0
        assert result.interval == 1
        assert result.next_review == today + timedelta(days=1)
        assert result.ef >= 1.3

    def test_first_correct_is_one_day(self):
        today = date(2026, 8, 20)
        result = apply_sm2(ef=2.5, interval=0, repetitions=0, quality=4, today=today)
        assert result.repetitions == 1
        assert result.interval == 1
        assert result.next_review == today + timedelta(days=1)

    def test_second_correct_is_six_days(self):
        today = date(2026, 8, 20)
        result = apply_sm2(ef=2.5, interval=1, repetitions=1, quality=4, today=today)
        assert result.repetitions == 2
        assert result.interval == 6

    def test_later_correct_multiplies_interval(self):
        today = date(2026, 8, 20)
        result = apply_sm2(ef=2.5, interval=6, repetitions=2, quality=4, today=today)
        assert result.repetitions == 3
        assert result.interval == 15
        assert result.next_review == today + timedelta(days=15)

    def test_quality_from_correct(self):
        assert quality_from_correct(True) == 4
        assert quality_from_correct(False) == 1
