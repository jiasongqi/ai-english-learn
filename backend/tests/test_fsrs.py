"""FSRS-4.5：答错缩短稳定度，答对拉长间隔。"""

from datetime import date, timedelta

from app.services.srs_service import apply_fsrs, rating_from_correct


class TestApplyFsrs:
    def test_first_correct_schedules_ahead(self):
        today = date(2026, 8, 20)
        result = apply_fsrs(
            stability=0, difficulty=5, interval=0, repetitions=0, rating=3, today=today
        )
        assert result.repetitions == 1
        assert result.interval >= 1
        assert result.next_review == today + timedelta(days=result.interval)
        assert 1 <= result.difficulty <= 10

    def test_first_wrong_reviews_tomorrow(self):
        today = date(2026, 8, 20)
        result = apply_fsrs(
            stability=0, difficulty=5, interval=0, repetitions=0, rating=1, today=today
        )
        assert result.repetitions == 0
        assert result.interval == 1
        assert result.next_review == today + timedelta(days=1)

    def test_later_correct_grows_interval(self):
        today = date(2026, 8, 20)
        first = apply_fsrs(0, 5, 0, 0, 3, today)
        second = apply_fsrs(
            first.stability,
            first.difficulty,
            first.interval,
            first.repetitions,
            3,
            today + timedelta(days=first.interval),
            elapsed_days=first.interval,
        )
        assert second.interval > first.interval
        assert second.repetitions == first.repetitions + 1

    def test_wrong_after_review_shrinks_stability(self):
        today = date(2026, 8, 20)
        learned = apply_fsrs(0, 5, 0, 0, 3, today)
        failed = apply_fsrs(
            learned.stability,
            learned.difficulty,
            learned.interval,
            learned.repetitions,
            1,
            today,
            elapsed_days=learned.interval,
        )
        assert failed.stability < learned.stability
        assert failed.repetitions == 0

    def test_rating_from_correct(self):
        assert rating_from_correct(True) == 3
        assert rating_from_correct(False) == 1
