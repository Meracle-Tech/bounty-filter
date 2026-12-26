import unittest
from bounty import screen, shortlist


def issue(**changes):
    base = dict(title='Bounty: $50 to fix empty export', body='AI-assisted work allowed',
                html_url='https://github.com/example/demo/issues/1', state='open')
    return {**base, **changes}


class FilterTests(unittest.TestCase):
    def test_amount_formats(self):
        for value in ('$50', 'US$50', 'USD 50', '50 USDC', '50.00 USD'):
            self.assertEqual(screen(issue(title='Reward: ' + value))['amount'], 50)

    def test_budget(self):
        for value in ('S$50', '$9', '$1,050', '$100', '50 points', '$50 or $70'):
            self.assertIsNone(screen(issue(title='Reward: ' + value)))

    def test_disqualifiers(self):
        for body in ('No AI', 'AI is not allowed', 'Entry fee $5', 'Already paid',
                     'Bounty proposal', 'Deposit required', 'Prize pool'):
            self.assertIsNone(screen(issue(body=body)))

    def test_applicant_requests(self):
        for title in ("[Bounty] Docs $50 proposal", "[BOUNTY CLAIM] Translation US$50"):
            self.assertIsNone(screen(issue(title=title)))

    def test_repost(self):
        self.assertIsNone(screen(issue(title='Bounty $75: other/project#12')))

    def test_status(self):
        for option in (dict(assignees=['me']), dict(state='closed'), dict(pull_request={}),
                       dict(locked=True), dict(html_url='https://example.com')):
            self.assertIsNone(screen(issue(**option)))

    def test_ranking(self):
        other = issue(html_url='https://github.com/example/demo/issues/2',
                      author_association='OWNER', comments=4)
        rows = shortlist([issue(), issue(), other], 40, 80)
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[0]['project_author'])
        self.assertTrue(rows[0]['ai_signal'])

    def test_missing_body(self):
        self.assertFalse(screen(issue(body=None))['ai_signal'])

    def test_unrelated_money(self):
        self.assertIsNone(screen(issue(title='Reward for bug', body='My invoice was $50')))


if __name__ == '__main__':
    unittest.main()
