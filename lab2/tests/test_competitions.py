import unittest
from datetime import timedelta
from decimal import Decimal

from sportsclub.competitions import Award, CompetitionEntry, Match, Ranking
from sportsclub.enums import PaymentMethod
from sportsclub.exceptions import CompetitionEntryError, InvalidMemberDataError, PaymentDeclinedError
from sportsclub.finance import Payment
from tests import factories
from tests.factories import TODAY


class CompetitionTests(unittest.TestCase):
    def setUp(self):
        self.competition = factories.make_competition(max_entries=1)

    def make_entry(self, member, registered_on=TODAY) -> CompetitionEntry:
        return CompetitionEntry(competition=self.competition, member=member, registered_on=registered_on)

    def test_registration_window(self):
        self.assertTrue(self.competition.is_registration_open(TODAY))
        self.assertFalse(self.competition.is_registration_open(self.competition.held_on))

    def test_register_reduces_open_places(self):
        self.competition.register(self.make_entry(factories.make_member()))
        self.assertEqual(self.competition.open_places(), 0)

    def test_register_rejects_closed_registration(self):
        late = self.make_entry(factories.make_member(), self.competition.held_on + timedelta(days=1))
        with self.assertRaises(CompetitionEntryError):
            self.competition.register(late)

    def test_register_rejects_duplicate_member(self):
        competition = factories.make_competition(max_entries=3)
        member = factories.make_member()
        competition.register(CompetitionEntry(competition=competition, member=member, registered_on=TODAY))
        with self.assertRaises(CompetitionEntryError):
            competition.register(CompetitionEntry(competition=competition, member=member, registered_on=TODAY))


class CompetitionEntryTests(unittest.TestCase):
    def setUp(self):
        self.competition = factories.make_competition()
        self.member = factories.make_member()
        self.entry = CompetitionEntry(competition=self.competition, member=self.member, registered_on=TODAY)

    def pay(self, amount: str, member=None) -> Payment:
        return Payment(member=member or self.member, amount=Decimal(amount), method=PaymentMethod.CARD)

    def test_confirm_and_state(self):
        self.competition.register(self.entry)
        self.assertFalse(self.entry.is_confirmed())
        self.entry.confirm(self.pay("20"))
        self.assertTrue(self.entry.is_confirmed())

    def test_confirm_rejects_small_or_foreign_payment(self):
        with self.assertRaises(PaymentDeclinedError):
            self.entry.confirm(self.pay("5"))
        with self.assertRaises(PaymentDeclinedError):
            self.entry.confirm(self.pay("20", factories.make_member(2)))

    def test_withdraw_removes_entry(self):
        self.competition.register(self.entry)
        self.entry.withdraw()
        self.assertEqual(self.competition.entries, [])
        with self.assertRaises(CompetitionEntryError):
            self.entry.withdraw()


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.team = factories.make_team()

    def test_add_and_remove_players(self):
        first = factories.make_member(1)
        self.team.add_player(first)
        self.assertEqual(self.team.roster_size(), 1)
        self.assertFalse(self.team.is_complete())
        self.team.add_player(factories.make_member(2))
        self.assertTrue(self.team.is_complete())
        self.team.remove_player(first)
        self.assertEqual(self.team.roster_size(), 1)

    def test_add_player_rejects_duplicate_and_overflow(self):
        member = factories.make_member(1)
        self.team.add_player(member)
        with self.assertRaises(CompetitionEntryError):
            self.team.add_player(member)
        self.team.add_player(factories.make_member(2))
        with self.assertRaises(CompetitionEntryError):
            self.team.add_player(factories.make_member(3))

    def test_remove_unknown_player_fails(self):
        with self.assertRaises(CompetitionEntryError):
            self.team.remove_player(factories.make_member(9))


class MatchTests(unittest.TestCase):
    def setUp(self):
        sport = factories.make_sport("Футбол", team_size=2)
        self.home = factories.make_team(sport, "Орлы")
        self.away = factories.make_team(sport, "Волки")
        self.match = Match(competition=factories.make_competition(sport), home=self.home, away=self.away)

    def test_unplayed_match_has_no_winner(self):
        self.assertIsNone(self.match.winner())
        self.assertFalse(self.match.is_draw())

    def test_home_win(self):
        self.match.record_result(3, 1)
        self.assertIs(self.match.winner(), self.home)
        self.assertEqual(self.match.total_goals(), 4)
        self.assertEqual(self.match.points_for(self.home), 3)
        self.assertEqual(self.match.points_for(self.away), 0)

    def test_away_win(self):
        self.match.record_result(0, 2)
        self.assertIs(self.match.winner(), self.away)

    def test_draw_gives_one_point(self):
        self.match.record_result(1, 1)
        self.assertTrue(self.match.is_draw())
        self.assertEqual(self.match.points_for(self.home), 1)

    def test_negative_score_is_rejected(self):
        with self.assertRaises(InvalidMemberDataError):
            self.match.record_result(-1, 0)


class AwardTests(unittest.TestCase):
    def make_award(self, place: int) -> Award:
        member = factories.make_member()
        return Award(member=member, competition=factories.make_competition(), place=place, awarded_on=TODAY)

    def test_podium_award(self):
        award = self.make_award(1)
        self.assertEqual(award.medal_name(), "золото")
        self.assertTrue(award.is_podium())
        self.assertEqual(award.bonus_points(), 100)

    def test_participation_award(self):
        award = self.make_award(7)
        self.assertEqual(award.medal_name(), "участие")
        self.assertFalse(award.is_podium())
        self.assertEqual(award.bonus_points(), 0)


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.ranking = Ranking(sport=factories.make_sport())
        self.first = factories.make_member(1)
        self.second = factories.make_member(2)
        self.ranking.add_score(self.first, 5)
        self.ranking.add_score(self.second, 9)
        self.ranking.add_score(self.first, 2)

    def test_top_orders_by_score(self):
        self.assertEqual(self.ranking.top(1), [self.second])
        self.assertEqual(self.ranking.top(5), [self.second, self.first])

    def test_position_of_member(self):
        self.assertEqual(self.ranking.position_of(self.first), 2)

    def test_unknown_member_and_negative_points_are_rejected(self):
        with self.assertRaises(InvalidMemberDataError):
            self.ranking.position_of(factories.make_member(3))
        with self.assertRaises(InvalidMemberDataError):
            self.ranking.add_score(self.first, -1)
