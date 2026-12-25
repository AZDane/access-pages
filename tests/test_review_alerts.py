"""Review alerts must arrive early, remain quiet unchanged, and never renew evidence."""

from copy import deepcopy
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from security.applicability_decisions import REVIEWED_CVES
from security.review_alerts import alerts, GitHub, synchronize, hardened_reviews


class ReviewAlertTests(unittest.TestCase):
    def setUp(self):
        self.baseline = {"dispositions": [{
            "id": "CVE-2026-119374", "type": "debian", "review_due": "2026-11-26",
            "reviewed_on": "2026-11-09", "owner": "AZDane",
            "packages": [{"name": "libsqlite3-0", "version": "3.46.1-7+deb13u2"}],
        }]}

    def test_fourteen_day_boundary_and_overdue_catchup(self):
        original = deepcopy(self.baseline)
        self.assertEqual(alerts(self.baseline, date(2026, 11, 11)), {})
        for day in (12, 25, 26, 30):
            planned = alerts(self.baseline, date(2026, 11, day))
            self.assertEqual(len(planned), 1)
            self.assertIn("expired" if day >= 26 else "due within fourteen days", next(iter(planned.values()))["body"])
        self.assertEqual(self.baseline, original)

    def test_hardened_and_both_backport_reviews_follow_approved_dates(self):
        entries = hardened_reviews(Path('packaging'))
        self.assertEqual(len(entries), len(REVIEWED_CVES) + 6)
        self.assertEqual({e['id'] for e in entries if e['type'] == 'hardened-runtime'},
                         REVIEWED_CVES)
        self.assertEqual({e['review_due'] for e in entries}, {'2027-02-26'})
        self.assertEqual(sum(e['type'].endswith('-backport') for e in entries), 1)
        self.assertEqual([e['id'] for e in entries if e['type'] == 'standalone-vendor-fix'],
                         ['CVE-2026-103995', 'CVE-2026-115559', 'GH-161104'])
        self.assertEqual({p['version'] for e in entries if e['type'] == 'standalone-backport'
                          for p in e['packages']}, {'3.15.3'})
        self.assertEqual([e['id'] for e in entries if e['type'] == 'hardened-vendor-fix'],
                         ['CVE-2026-115559', 'CVE-2026-147483'])
        planned = alerts({'dispositions': entries}, date(2027, 2, 12))
        self.assertEqual(len(planned), 1)
        body = '\n'.join(item['body'] for item in planned.values())
        self.assertIn('due within fourteen days', body)
        for entry in entries:
            self.assertIn(entry['id'], body)
        self.assertIn('standalone Python backport', body)
        self.assertIn('hardened Python vendor fix', body)

    def test_groups_dates_and_includes_all_due_findings(self):
        second = deepcopy(self.baseline["dispositions"][0])
        second["id"] = "CVE-2026-119379"
        self.baseline["dispositions"].append(second)
        third = deepcopy(second)
        third["review_due"] = "2026-12-20"
        self.baseline["dispositions"].append(third)
        planned = alerts(self.baseline, date(2026, 11, 12))
        self.assertEqual(len(planned), 1)
        body = next(iter(planned.values()))["body"]
        self.assertIn("CVE-2026-119374", body)
        self.assertIn("CVE-2026-119379", body)
        self.assertNotIn("2026-12-20", body)

    def test_no_due_reviews_closes_stale_alert(self):
        old = next(iter(alerts(self.baseline, date(2026, 11, 12)).values()))
        api = Mock()
        api.base = "repos/AZDane/access-pages/issues"
        api.issues.return_value = [{**old, "number": 97, "state": "open"}]
        synchronize({}, api)
        api.request.assert_called_once_with("PATCH", api.base + "/97",
                                            {"state": "closed", "state_reason": "completed"})
        api.request.reset_mock()
        api.issues.return_value[0]["state"] = "closed"
        synchronize({}, api)
        api.request.assert_not_called()

    def test_only_stale_managed_alerts_are_closed(self):
        current = next(iter(alerts(self.baseline, date(2026, 11, 12)).values()))
        old = {**current, "body": current["body"].replace("2026-11-26", "2026-10-26")}
        api = Mock(base="repos/AZDane/access-pages/issues")
        api.issues.return_value = [
            {**current, "number": 100, "state": "open"},
            {**old, "number": 97, "state": "open"},
            {"number": 96, "state": "open", "body": "A different bot issue"},
        ]
        synchronize(alerts(self.baseline, date(2026, 11, 12)), api)
        api.request.assert_called_once_with("PATCH", api.base + "/97",
                                            {"state": "closed", "state_reason": "completed"})

    def test_create_deduplicate_and_reopen(self):
        planned = alerts(self.baseline, date(2026, 11, 12))
        content = next(iter(planned.values()))
        api = Mock(base="repos/AZDane/access-pages/issues")
        api.issues.return_value = []
        synchronize(planned, api)
        api.request.assert_called_once_with("POST", api.base, {**content, "assignees": ["AZDane"]})
        api.reset_mock()
        api.issues.return_value = [{**content, "number": 100, "state": "open"}]
        synchronize(planned, api)
        api.request.assert_not_called()
        api.issues.return_value[0]["state"] = "closed"
        synchronize(planned, api)
        api.request.assert_called_once_with("PATCH", api.base + "/100", {**content, "state": "open"})

    def test_changed_assessment_updates_same_issue(self):
        old = next(iter(alerts(self.baseline, date(2026, 11, 12)).values()))
        self.baseline["dispositions"][0]["packages"][0]["version"] = "reviewed-new-version"
        planned = alerts(self.baseline, date(2026, 11, 12))
        api = Mock(base="repos/AZDane/access-pages/issues")
        api.issues.return_value = [{**old, "number": 100, "state": "open"}]
        synchronize(planned, api)
        api.request.assert_called_once_with("PATCH", api.base + "/100", {**next(iter(planned.values())), "state": "open"})

    def test_invalid_date_fails_instead_of_suppressing_alert(self):
        self.baseline["dispositions"][0]["review_due"] = "bad-date"
        with self.assertRaises(ValueError):
            alerts(self.baseline, date(2026, 11, 12))

    def test_duplicate_managed_issues_fail_without_writes(self):
        planned = alerts(self.baseline, date(2026, 11, 12))
        issue = {**next(iter(planned.values())), "number": 100, "state": "open"}
        api = Mock()
        api.issues.return_value = [issue, {**issue, "number": 101}]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            synchronize(planned, api)
        api.request.assert_not_called()

    def test_repository_cannot_inject_api_arguments(self):
        for repository in ("--hostname=example.org", "owner/repo/issues", "owner/repo?state=all"):
            with self.assertRaises(ValueError):
                GitHub(repository)

    def test_paginated_lookup_ignores_human_issues_and_pull_requests(self):
        with patch("security.review_alerts.shutil.which", return_value="/usr/bin/gh"):
            api = GitHub("AZDane/access-pages")
        human = {"number": 1, "user": {"login": "AZDane"}}
        bot = {"number": 2, "user": {"login": "github-actions[bot]"}}
        api.request = Mock(side_effect=[[human] * 100, [bot, {**bot, "pull_request": {}}]])
        self.assertEqual(api.issues(), [bot])
        self.assertEqual(api.request.call_count, 2)
        self.assertIn("page=2", api.request.call_args.args[1])
