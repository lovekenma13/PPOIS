import unittest
from datetime import timedelta

from sportsclub.enums import TrainingLevel
from sportsclub.exceptions import (
    AgeRestrictionError,
    DuplicateRecordError,
    HallOverbookedError,
    InvalidScheduleError,
    SessionFullError,
    TrainerUnavailableError,
)
from sportsclub.training import Attendance, PersonalPlan, Schedule
from tests import factories
from tests.factories import NOW, TODAY


class SportTests(unittest.TestCase):
    def test_team_and_individual_sport(self):
        self.assertTrue(factories.make_sport("Футбол", team_size=11).is_team_sport())
        self.assertTrue(factories.make_sport().is_individual())

    def test_minimum_players_for_match(self):
        self.assertEqual(factories.make_sport("Футбол", team_size=11).minimum_players_for_match(), 22)


class ExerciseTests(unittest.TestCase):
    def setUp(self):
        self.exercise = factories.make_exercise()

    def test_total_repetitions(self):
        self.assertEqual(self.exercise.total_repetitions(), 30)

    def test_estimated_minutes(self):
        self.assertEqual(self.exercise.estimated_minutes(), 3.0)

    def test_scale_changes_repetitions(self):
        self.assertEqual(self.exercise.scale(50).repetitions, 5)
        self.assertEqual(self.exercise.scale(1).repetitions, 1)

    def test_scale_rejects_non_positive_percent(self):
        with self.assertRaises(InvalidScheduleError):
            self.exercise.scale(0)


class TrainingProgramTests(unittest.TestCase):
    def setUp(self):
        self.program = factories.make_program(level=TrainingLevel.INTERMEDIATE)

    def test_add_exercise_and_total_minutes(self):
        self.program.add_exercise(factories.make_exercise())
        self.program.add_exercise(factories.make_exercise())
        self.assertEqual(self.program.total_minutes(), 6.0)
        self.assertEqual(self.program.weekly_load_minutes(3), 18.0)

    def test_add_exercise_rejects_other_sport(self):
        with self.assertRaises(InvalidScheduleError):
            self.program.add_exercise(factories.make_exercise(factories.make_sport("Бокс")))

    def test_is_suitable_for_level(self):
        self.assertTrue(self.program.is_suitable_for(TrainingLevel.ADVANCED))
        self.assertFalse(self.program.is_suitable_for(TrainingLevel.BEGINNER))


class TrainingSessionTests(unittest.TestCase):
    def setUp(self):
        self.session = factories.make_session(capacity=1)
        self.member = factories.make_member()

    def test_end_time_and_places(self):
        self.assertEqual(self.session.end_time(), NOW + timedelta(minutes=60))
        self.assertEqual(self.session.free_places(), 1)
        self.assertFalse(self.session.is_full())

    def test_enroll_and_unenroll(self):
        self.session.enroll(self.member, TODAY)
        self.assertTrue(self.session.is_full())
        self.session.unenroll(self.member)
        self.assertEqual(self.session.participants, [])

    def test_enroll_rejects_duplicate_and_full_session(self):
        self.session.enroll(self.member, TODAY)
        with self.assertRaises(DuplicateRecordError):
            self.session.enroll(self.member, TODAY)
        with self.assertRaises(SessionFullError):
            self.session.enroll(factories.make_member(2), TODAY)

    def test_enroll_rejects_minor_on_advanced_level(self):
        advanced = factories.make_session(level=TrainingLevel.ADVANCED)
        with self.assertRaises(AgeRestrictionError):
            advanced.enroll(factories.make_member(birth_year=2015), TODAY)

    def test_unenroll_unknown_member_fails(self):
        with self.assertRaises(InvalidScheduleError):
            self.session.unenroll(self.member)

    def test_overlaps(self):
        near = factories.make_session(start=NOW + timedelta(minutes=30))
        far = factories.make_session(start=NOW + timedelta(hours=3))
        self.assertTrue(self.session.overlaps(near))
        self.assertFalse(self.session.overlaps(far))


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.schedule = Schedule(club_name="Атлет")
        self.trainer = factories.make_trainer()
        self.hall = factories.make_hall()

    def test_add_queries_and_cancel(self):
        session = factories.make_session(trainer=self.trainer, hall=self.hall)
        later = factories.make_session(trainer=self.trainer, hall=self.hall, start=NOW + timedelta(days=1))
        self.schedule.add(session)
        self.schedule.add(later)
        self.assertEqual(len(self.schedule.sessions_for_trainer(self.trainer)), 2)
        self.assertEqual(self.schedule.sessions_on(NOW.date()), [session])
        self.assertIs(self.schedule.next_session(NOW), session)
        self.schedule.cancel(session)
        self.assertEqual(self.schedule.sessions, [later])

    def test_next_session_is_none_when_nothing_upcoming(self):
        self.assertIsNone(self.schedule.next_session(NOW))

    def test_add_rejects_trainer_conflict(self):
        self.schedule.add(factories.make_session(trainer=self.trainer, hall=self.hall))
        with self.assertRaises(TrainerUnavailableError):
            self.schedule.add(factories.make_session(trainer=self.trainer, hall=factories.make_hall(name="Б")))

    def test_add_rejects_hall_conflict(self):
        self.schedule.add(factories.make_session(trainer=self.trainer, hall=self.hall))
        with self.assertRaises(HallOverbookedError):
            self.schedule.add(factories.make_session(hall=self.hall))

    def test_add_allows_parallel_sessions_in_different_places(self):
        self.schedule.add(factories.make_session(trainer=self.trainer, hall=self.hall))
        self.schedule.add(factories.make_session(hall=factories.make_hall(name="Б")))
        self.assertEqual(len(self.schedule.sessions), 2)

    def test_add_rejects_capacity_above_hall_capacity(self):
        with self.assertRaises(HallOverbookedError):
            self.schedule.add(factories.make_session(hall=factories.make_hall(capacity=1), capacity=5))

    def test_cancel_unknown_session_fails(self):
        with self.assertRaises(InvalidScheduleError):
            self.schedule.cancel(factories.make_session())


class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.session = factories.make_session()
        self.member = factories.make_member()
        self.attendance = Attendance(member=self.member, session=self.session)

    def test_mark_present_requires_enrollment(self):
        with self.assertRaises(InvalidScheduleError):
            self.attendance.mark_present(NOW)

    def test_mark_present_and_absent(self):
        self.session.enroll(self.member, TODAY)
        self.attendance.mark_present(NOW)
        self.assertTrue(self.attendance.attended)
        self.attendance.mark_absent()
        self.assertFalse(self.attendance.attended)
        self.assertIsNone(self.attendance.marked_at)

    def test_was_late(self):
        self.assertFalse(self.attendance.was_late())
        self.session.enroll(self.member, TODAY)
        self.attendance.mark_present(NOW + timedelta(minutes=30))
        self.assertTrue(self.attendance.was_late())
        self.attendance.mark_present(NOW + timedelta(minutes=5))
        self.assertFalse(self.attendance.was_late())


class PersonalPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = PersonalPlan(
            member=factories.make_member(),
            trainer=factories.make_trainer(),
            program=factories.make_program(),
            goal="похудение",
            start_date=TODAY,
        )

    def test_end_date_and_activity(self):
        self.assertEqual(self.plan.end_date(), TODAY + timedelta(days=28))
        self.assertTrue(self.plan.is_active_on(TODAY))
        self.assertFalse(self.plan.is_active_on(TODAY + timedelta(days=29)))

    def test_total_sessions_and_progress(self):
        self.assertEqual(self.plan.total_sessions(), 12)
        self.assertEqual(self.plan.progress_percent(6), 50.0)
        self.assertEqual(self.plan.progress_percent(99), 100)
