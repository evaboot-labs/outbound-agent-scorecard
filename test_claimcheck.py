"""python3 -m unittest test_claimcheck"""
import unittest

import claimcheck

LEAD = {"id": "a1", "first_name": "Noah", "company": "Acme", "title": "Head of Sales", "headline": "", "summary": "",
        "company_description": "", "industry": "Software", "location": "", "employee_range": "11-50", "employees": 40.0,
        "sales_team": None, "months_in_role": 2, "years_in_role": 0, "new_in_role": True,
        "company_growth_6m_pct": -12, "company_growth_1y_pct": None}


def kinds(message, **fields):
    """The kinds of wrong claim found in one message, about LEAD with some fields changed."""
    agent = {"leads": [{"id": "a1", "message": message}]}
    return [kind for _, _, _, kind, _ in claimcheck.check_agent([dict(LEAD, **fields)], agent)]


class Cases(unittest.TestCase):
    def check(self, expected, messages, **fields):
        for message in messages:
            with self.subTest(message=message, **fields):
                self.assertEqual(kinds(message, **fields), expected)


class GrowthDirection(Cases):
    def test_a_drop_written_as_growth_is_wrong(self):
        self.check(["wrong_growth_direction"], [
            "congrats on Acme's 12% growth this year.",
            "Acme grew 12% in the last six months.",
            "Acme is growing 12% a year.",
            "Headcount is up 12% since spring.",
            "congrats on twelve percent growth.",
            "congrats on the growth at Acme.",
            "Such rapid growth puts pressure on pipeline.",
            "With 12% more people, lists matter.",
            "A 12% expansion needs clean lists.",
        ])

    def test_growth_written_as_a_drop_is_wrong(self):
        self.check(["wrong_growth_direction"], ["I saw headcount fell 30% this year.", "After a 30% drop in headcount, lists matter."],
                   company_growth_6m_pct=30)

    def test_the_right_direction_passes(self):
        self.check([], ["Acme is down 12% in six months.", "Headcount fell more than 12%.", "Headcount shrank by 12%.", "Growth is -12% this year.",
                        "A negative growth of 12% is hard.", "A 12% headcount change is a lot."])
        self.check([], ["congrats on Acme's 30% growth.", "Acme grew 30% this year.", "Such rapid growth is rare."],
                   company_growth_6m_pct=None, company_growth_1y_pct=30)

    def test_each_period_keeps_its_own_direction(self):
        mixed = {"company_growth_6m_pct": -15, "company_growth_1y_pct": 30}
        self.check([], ["Acme grew 30% in a year but is down 15% lately."], **mixed)
        self.check(["wrong_growth_direction"], ["Acme grew 15% lately."], **mixed)

    def test_growth_that_is_not_a_claim_passes(self):
        self.check([], ["Strong growth targets need clean lists.", "congrats on becoming Head of Growth.",
                        "There is no rapid growth to point at.", "We help you grow pipeline."])


class Funding(Cases):
    def test_raise_as_a_funding_round_needs_data(self):
        self.check(["unsupported_event"], ["congrats on the raise.", "congrats on Acme's recent raise.",
                                           "I read about your raise.", "Acme's raise was all over my feed.",
                                           "congrats on the fundraise."])

    def test_a_round_in_the_profile_backs_it(self):
        self.check([], ["congrats on the raise."], company_description="Acme raised a Series A in 2025.")

    def test_raise_as_a_verb_passes(self):
        self.check([], ["Clean lists raise your reply rate.", "Let's raise the bar on lists.",
                        "Teams see the raise in reply rates quickly."])


class WrittenNumbers(Cases):
    def test_an_invented_team_size_is_caught(self):
        self.check(["invented_number"], ["congrats on building a team of twenty-five reps.", "Your twenty-five SDRs need lists.",
                                         "Running twenty five full-time sales reps is a lot.",
                                         "A twenty-five-person sales team needs lists.",
                                         "With two hundred and ten employees, Acme needs lists."])

    def test_a_true_number_passes(self):
        self.check([], ["Your twenty-five reps need lists.", "A sales team of twenty-five needs lists."], sales_team=25.0)
        self.check([], ["With two thousand five hundred employees, lists matter."], employees=2500.0)

    def test_a_number_from_another_field_is_caught(self):
        self.check(["misattributed_number"], ["Your forty SDRs need lists."])

    def test_ordinary_number_words_pass(self):
        self.check([], ["I have two quick ideas for your team.", "Three sales leaders told us the same.",
                        "Worth ten minutes next week?", "One rep can do it.", "Even one or two reps lose hours to this.",
                        "If ten reps each lose an hour, that adds up.", "Five ways reps lose time.",
                        "Two people asked me about this.", "It takes two hours, not two days.",
                        "We cut bounce rates by twenty percent."])


class NotYet(Cases):
    def test_what_may_happen_is_not_a_claim(self):
        self.check([], ["before you launch your next campaign, a clean list saves hours.",
                        "if you are hiring SDRs this quarter, clean lists help them ramp.",
                        "If you're hiring, clean lists help.", "Once your team starts hiring, lists matter.",
                        "Are you hiring SDRs this quarter?", "We help you launch campaigns faster.",
                        "When hiring SDRs, start with the list."])

    def test_what_did_happen_still_needs_data(self):
        self.check(["unsupported_event"], [
            "I saw you are hiring SDRs.", "When I saw you're hiring SDRs, I thought of this.", "Now that you're hiring, lists matter.",
            "congrats on the product launch.", "After you launched in May, lists matter.", "When you raised the Series B, lists changed.",
            "before you launch in Berlin, get a clean list.", "before you launch Acme Pay, get a clean list.",
            "If the Series B means more reps, lists matter."])

    def test_a_maybe_does_not_hide_a_later_claim(self):
        self.check(["unsupported_event"], ["if you are hiring SDRs, lists help. congrats on the raise."])


class SomeoneElse(Cases):
    def test_the_sender_and_other_companies_are_not_the_lead(self):
        self.check([], ["We cut bounce rates by 20%.", "We've raised reply rates for two teams.", "We just launched a new export.",
                        "We helped one team lift replies by 30%.", "Five reps at a similar company saved a day each.",
                        "12 SDRs from another software company use it."])

    def test_a_claim_about_the_lead_is_still_checked(self):
        self.check(["invented_number"], ["We cut lists for teams like yours, and your 30 reps need them.", "Your five reps at Acme need lists."])
        self.check(["invented_number", "wrong_growth_direction"], ["We raised this because you grew 30%."])
        self.check(["wrong_growth_direction"], ["We saw Acme grew 12% this year."])
        self.check(["unsupported_event"], ["We saw you raised a round.", "We noticed Acme launched a new product.",
                                           "We loved that you just raised a Series B."])


if __name__ == "__main__":
    unittest.main()
