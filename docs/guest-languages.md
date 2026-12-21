# Guest languages — Preview testing

Guests can use English, Thai, Dutch, Spanish, French, German, or Danish. Automatic
selection follows the browser's supported language preferences. The selector
overrides that choice on the same browser; unavailable translations fall back
to English. Administration remains in English.

In the page editor, open **Optional guest translations** and select a language.
Enter an optional room title, welcome message, and names for selected devices.
Blank fields preserve the original owner wording. These names do not rename
Home Assistant entities or change commands, permissions, or schedules. Area
names and integration-provided content, such as radio station names, remain
as configured in Home Assistant.

Choose **Invitation language** for an invitation or **Email language** for a schedule. Email
cannot infer the recipient's browser language. The invitation's saved language
also determines its verification emails; selecting another language on the
guest page does not change its recipient or authorization. Existing invitations
default to English. Non-English scheduled emails use numeric dates with the
explicit timezone and UTC offset.

The catalog covers controls, connection and expiry states, verification,
location instructions, public guest errors, and invitation/verification emails.
Unknown integration-specific labels retain their original text. The Thai font
is bundled under the SIL Open Font License; no font or translation service is
contacted by guest browsers.

## Review before release

All six non-English translations require fluent-speaker review, especially
climate modes, security/expiry wording, and the tone of Thai guest instructions.
Automated completeness and placeholder checks do not establish translation
quality. No physical Samsung device or Peter's light integrations were tested.

Validation includes catalog completeness, owner-copy bounds and escaping,
stored invitation/verification language, browser automatic/manual selection and
persistence, English fallback without the catalog, unchanged expiry behavior,
both appearances, phone/tablet orientations, 200% text, Thai font loading, and
owner editing through the Home Assistant ingress frame.

These features are included in the combined Items 1–3 Preview. Stable release
remains subject to owner review and the protected-branch release procedure.
