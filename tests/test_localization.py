import ast
import json
from pathlib import Path
import re
import unittest

from email_delivery import guest_invitation_email_content, verification_email_content
from ha import CURATED_ACTIONS
from localization import LANGUAGES, browser_language, translate, validate_translations

ROOT = Path(__file__).resolve().parents[1]


class LocalizationTests(unittest.TestCase):
    def test_catalogue_is_complete_and_preserves_placeholders(self):
        catalog = json.loads((ROOT / "static/guest-translations.json").read_text())
        self.assertEqual(set(catalog), set(LANGUAGES))
        for language, entries in catalog.items():
            self.assertEqual(set(entries), set(catalog["en"]), language)
            for key, value in entries.items():
                self.assertTrue(value.strip(), (language, key))
                self.assertEqual(set(re.findall(r"\{[a-z_]+\}", key)), set(re.findall(r"\{[a-z_]+\}", value)), (language, key))
        for source in ("access.js", "access.html", "guest-i18n.js"):
            text = (ROOT / "static" / source).read_text()
            keys = re.findall(r'\bt\("([^"\n]+)"', text) + re.findall(r'data-i18n(?:-aria)?="([^"]+)"', text)
            self.assertEqual(set(keys) - set(catalog["en"]), set(), source)
        tree = ast.parse((ROOT / "guest_service.py").read_text())
        errors = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "PUBLIC_GUEST_ERRORS" for target in node.targets))
        self.assertEqual(set(errors.values()) - set(catalog["en"]), set())
        action_labels = {label for actions in CURATED_ACTIONS.values() for label in actions.values()}
        self.assertEqual(action_labels - set(catalog["en"]), set())

    def test_language_negotiation_and_english_fallback(self):
        self.assertEqual(browser_language("ja, th-TH;q=0.9, en;q=0.5"), "th")
        self.assertEqual(browser_language("fr;q=0, de-DE;q=0.8"), "de")
        self.assertEqual(browser_language("unsupported;q=1"), "en")
        self.assertEqual(browser_language("da-DK, en;q=0.5"), "da")
        self.assertEqual(translate("Turn on", "da"), "Tænd")
        self.assertEqual(translate("Close", "unsupported"), "Close")
        self.assertEqual(translate("Unknown integration label", "th"), "Unknown integration label")
        self.assertIn("23", translate("Set to {value}", "nl", value=23))

    def test_optional_owner_copy_is_scoped_and_bounded(self):
        original = {"th": {"title": "ห้องพัก", "description": "ยินดีต้อนรับ", "resource_names": {"light": "ไฟ", "removed": "old"}}}
        result = validate_translations(original, {"light"})
        self.assertEqual(result["th"]["resource_names"], {"light": "ไฟ"})
        self.assertIn("removed", original["th"]["resource_names"])
        for bad in ({"ja": {}}, {"th": {"entity_id": "light.private"}}, {"th": {"title": "a" * 81}}, {"th": {"description": []}}):
            with self.assertRaises(ValueError):
                validate_translations(bad, {"light"})

    def test_all_invitation_and_verification_emails_are_localized_and_escaped(self):
        for language in LANGUAGES:
            text, html = guest_invitation_email_content("https://example.test/?a=1&b=2", language=language,
                                                       access_window=("<start>", "<end>", "UTC"))
            self.assertIn(translate("Open your private guest link:", language), text)
            self.assertIn(f'lang="{language}"', html)
            self.assertIn("&lt;start&gt;", html)
            self.assertNotIn("<start>", html)
            self.assertIn("a=1&amp;b=2", html)
            text, html = verification_email_content("123456", language=language)
            self.assertIn("123456", text)
            self.assertIn(translate("Your verification code", language), html)
            self.assertIn(f'lang="{language}"', html)
