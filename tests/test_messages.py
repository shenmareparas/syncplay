import re

from syncplay import constants, messages


_PLACEHOLDER_RE = re.compile(r"\{(\d*)\}")


def _positional_placeholders(text):
    return _PLACEHOLDER_RE.findall(text)


class TestMessages:
    def test_set_language_and_fallback_to_english(self):
        messages.setLanguage("en")
        assert messages.isValidLanguage("en") is True
        assert messages.isValidLanguage("nonexistent_locale") is False
        assert messages.getMessage("LANGUAGE") == "English"

        # Inject a temporary minimal locale to verify fallback to English
        messages.messages["test_partial"] = {"LANGUAGE": "TestPartial"}
        try:
            messages.setLanguage("test_partial")
            assert messages.getMessage("LANGUAGE") == "TestPartial"
            assert (
                messages.getMessage("connected-successful-notification")
                == messages.messages["en"]["connected-successful-notification"]
            )
        finally:
            messages.messages.pop("test_partial", None)

    def test_tooltips_disabled_returns_empty_string(self):
        messages.setLanguage("en")
        constants.SHOW_TOOLTIPS = False
        assert messages.getMessage("username-tooltip") == ""

    def test_languages_and_tags_populated(self):
        langs = messages.getLanguages()
        tags = messages.getLanguageTags()
        assert "en" in langs and langs["en"] == "English"
        assert "en" in tags and tags["en"] == "en"
        for code in messages.messages:
            if code != "CURRENT":
                assert code in langs
                assert code in tags

    def test_is_no_osd_message(self):
        messages.setLanguage("en")
        slowdown_msg = messages.getMessage("slowdown-notification").format("bob")
        revert_msg = messages.getMessage("revert-notification")
        assert messages.isNoOSDMessage(slowdown_msg) is True
        assert messages.isNoOSDMessage(revert_msg) is True
        assert messages.isNoOSDMessage("bob paused at 01:23") is False

    def test_get_missing_strings_runs_cleanly(self):
        result = messages.getMissingStrings()
        assert isinstance(result, str)

    def test_english_messages_have_valid_format_strings(self):
        import string

        formatter = string.Formatter()
        en_dict = messages.messages["en"]
        for key, en_val in en_dict.items():
            if not isinstance(en_val, str):
                continue
            fields = [
                field_name
                for _, field_name, _, _ in formatter.parse(en_val)
                if field_name is not None
            ]
            if not fields:
                continue
            if all(f == "" or f.isdigit() for f in fields):
                args = [1] * (
                    max([int(f) for f in fields if f.isdigit()], default=len(fields))
                    + len(fields)
                    + 1
                )
                assert isinstance(en_val.format(*args), str)
