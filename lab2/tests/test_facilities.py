import unittest
from datetime import datetime, timedelta

from sportsclub.exceptions import HallOverbookedError, InvalidScheduleError, LockerUnavailableError
from sportsclub.facilities import Address, HallCalendar, Reservation
from tests import factories
from tests.factories import NOW


class AddressTests(unittest.TestCase):
    def setUp(self):
        self.address = factories.make_address()

    def test_full_address_contains_city(self):
        self.assertIn("Минск", self.address.full_address())

    def test_is_same_city_ignores_case(self):
        other = Address(street="пр. Победы", city="минск", postal_code="1", country="Беларусь")
        self.assertTrue(self.address.is_same_city(other))

    def test_is_complete_detects_empty_fields(self):
        self.assertTrue(self.address.is_complete())
        self.address.postal_code = ""
        self.assertFalse(self.address.is_complete())


class HallTests(unittest.TestCase):
    def setUp(self):
        self.hall = factories.make_hall(capacity=10)

    def test_fits_checks_capacity(self):
        self.assertTrue(self.hall.fits(10))
        self.assertFalse(self.hall.fits(11))
        self.assertFalse(self.hall.fits(0))

    def test_area_per_person(self):
        self.assertEqual(self.hall.area_per_person(4), 25.0)
        with self.assertRaises(InvalidScheduleError):
            self.hall.area_per_person(0)

    def test_equipment_installation_and_usability(self):
        working = factories.make_equipment("A")
        broken = factories.make_equipment("B")
        broken.mark_broken()
        self.hall.install_equipment(working)
        self.hall.install_equipment(broken)
        self.assertEqual(self.hall.usable_equipment(), [working])


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.pool = factories.make_pool()

    def test_swimmers_per_lane(self):
        self.assertEqual(self.pool.swimmers_per_lane(), 5)

    def test_is_safe_requires_lifeguard_and_temperature(self):
        self.assertFalse(self.pool.is_safe())
        self.pool.assign_lifeguard(factories.make_receptionist())
        self.assertTrue(self.pool.is_safe())
        self.pool.water_temperature = 35.0
        self.assertFalse(self.pool.is_safe())


class LockerTests(unittest.TestCase):
    def test_assign_and_release(self):
        locker = factories.make_locker_room().lockers[0]
        member = factories.make_member()
        locker.assign(member)
        self.assertFalse(locker.is_free())
        with self.assertRaises(LockerUnavailableError):
            locker.assign(factories.make_member(2))
        locker.release()
        self.assertTrue(locker.is_free())


class LockerRoomTests(unittest.TestCase):
    def setUp(self):
        self.room = factories.make_locker_room(size=1)
        self.member = factories.make_member()

    def test_issue_occupies_locker(self):
        locker = self.room.issue(self.member)
        self.assertEqual(self.room.free_lockers(), [])
        self.assertIs(self.room.find_locker_of(self.member), locker)

    def test_issue_fails_when_no_free_lockers(self):
        self.room.issue(self.member)
        with self.assertRaises(LockerUnavailableError):
            self.room.issue(factories.make_member(2))

    def test_release_member(self):
        self.assertFalse(self.room.release_member(self.member))
        self.room.issue(self.member)
        self.assertTrue(self.room.release_member(self.member))


class ReservationTests(unittest.TestCase):
    def setUp(self):
        self.hall = factories.make_hall(capacity=5)
        self.member = factories.make_member()

    def make_reservation(self, minutes: int = 60, attendees: int = 3, offset: int = 0) -> Reservation:
        start = NOW + timedelta(minutes=offset)
        return Reservation(
            hall=self.hall, member=self.member, start=start, end=start + timedelta(minutes=minutes), attendees=attendees
        )

    def test_duration_minutes(self):
        self.assertEqual(self.make_reservation(45).duration_minutes(), 45)

    def test_overlaps_only_in_same_hall(self):
        first = self.make_reservation()
        second = self.make_reservation(offset=30)
        third = self.make_reservation(offset=60)
        self.assertTrue(first.overlaps(second))
        self.assertFalse(first.overlaps(third))
        second.hall = factories.make_hall(name="Другой")
        self.assertFalse(first.overlaps(second))

    def test_validate_rejects_bad_duration_and_overflow(self):
        with self.assertRaises(InvalidScheduleError):
            self.make_reservation(minutes=10).validate()
        with self.assertRaises(HallOverbookedError):
            self.make_reservation(attendees=6).validate()


class HallCalendarTests(unittest.TestCase):
    def setUp(self):
        self.hall = factories.make_hall(capacity=5)
        self.calendar = HallCalendar(hall=self.hall)
        self.member = factories.make_member()

    def reserve(self, offset: int, hall=None) -> Reservation:
        start = NOW + timedelta(minutes=offset)
        return Reservation(
            hall=hall or self.hall, member=self.member, start=start, end=start + timedelta(minutes=60), attendees=2
        )

    def test_add_and_query_reservations(self):
        self.calendar.add(self.reserve(0))
        self.calendar.add(self.reserve(60))
        day = NOW.date()
        self.assertEqual(len(self.calendar.reservations_on(day)), 2)
        self.assertEqual(self.calendar.booked_minutes(day), 120)
        self.assertEqual(self.calendar.reservations_on(day + timedelta(days=1)), [])

    def test_add_rejects_overlap(self):
        self.calendar.add(self.reserve(0))
        with self.assertRaises(HallOverbookedError):
            self.calendar.add(self.reserve(30))

    def test_add_rejects_foreign_hall(self):
        with self.assertRaises(InvalidScheduleError):
            self.calendar.add(self.reserve(0, hall=factories.make_hall(name="Другой")))

    def test_cancel_removes_reservation(self):
        reservation = self.reserve(0)
        self.calendar.add(reservation)
        self.calendar.cancel(reservation)
        self.assertEqual(self.calendar.reservations, [])
        with self.assertRaises(InvalidScheduleError):
            self.calendar.cancel(reservation)


class DatetimeSanityTests(unittest.TestCase):
    def test_now_constant_is_datetime(self):
        self.assertIsInstance(NOW, datetime)
