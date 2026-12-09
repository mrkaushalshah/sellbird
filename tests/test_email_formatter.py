from email.message import EmailMessage
from types import SimpleNamespace

from sellbird.email_formatter import format_email_html, format_email_text, prepare_email_message


def test_replaces_bare_first_name_with_full_signature():
    persona = SimpleNamespace(name="Kaushal Shah", role="Founder & Principal", company="Sparqal")
    raw = (
        "Hi Kathy,\n\n"
        "Your sitemap is outdated.\n\n"
        "Kaushal\n\n"
        "---\n"
        "221, Laxmi Arcade, Surat\n"
        'Not interested? Reply "no thanks" and I won\'t email again.'
    )
    plain = format_email_text(
        raw,
        persona=persona,
        opt_out_line='Not interested? Reply "no thanks" and I won\'t email again.',
        postal_address="221, Laxmi Arcade, Surat",
    )
    assert "Best,\nKaushal Shah\nFounder & Principal, Sparqal" in plain
    assert plain.count("Kaushal") == 1

    html = format_email_html(
        raw,
        persona=persona,
        opt_out_line='Not interested? Reply "no thanks" and I won\'t email again.',
        postal_address="221, Laxmi Arcade, Surat",
    )
    assert "Founder &amp; Principal, Sparqal" in html
    assert "221, Laxmi Arcade, Surat" in html


def test_prepare_email_message_attaches_plain_and_html():
    msg = EmailMessage()
    persona = SimpleNamespace(name="Kaushal Shah", role="Founder & Principal", company="Sparqal")
    prepare_email_message(msg, "Hello there.\n\nKaushal", persona=persona)
    assert msg.is_multipart()
    parts = [p.get_content_type() for p in msg.get_payload()]
    assert parts == ["text/plain", "text/html"]
