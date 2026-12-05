import pytest

from services import contact


def test_validation_rules():
    assert contact.validate("Jane", "jane@example.com", "Hello", "A sufficiently long message.") == []
    errs = contact.validate("J", "not-an-email", "x", "short")
    assert len(errs) == 4
    assert contact.validate("Jane", "j@e.co", "Hi there", "x" * 6000)


def test_cooldown():
    assert contact.cooldown_remaining(None) == 0
    assert contact.cooldown_remaining(100.0, now=130.0) == contact.COOLDOWN_SECONDS - 30
    assert contact.cooldown_remaining(100.0, now=1000.0) == 0


def test_message_headers_cannot_be_injected():
    with pytest.raises(ValueError):
        contact.build_message("me@x.com", "Jane", "a@b.co", "Hi\nBcc: evil@x.com", "body body body")


def test_missing_credentials_error_does_not_leak_keys():
    with pytest.raises(contact.MissingCredentials) as exc:
        contact.send_email({}, "Jane", "a@b.co", "Hello", "A long enough message")
    assert str(exc.value) == ""


def test_smtp_setting_reads_flat_and_section():
    assert contact.smtp_setting("user", {"smtp": {"user": "a@b.co"}}) == "a@b.co"
    assert contact.smtp_setting("user", {"EMAIL_USER": "c@d.co"}) == "c@d.co"
