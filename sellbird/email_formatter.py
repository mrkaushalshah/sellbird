"""Email formatter — produces clean, professional plain-text and HTML emails."""

from email.message import EmailMessage
from html import escape as html_escape
import re

SIGN_OFF_RES = [
    re.compile(r"^(?:best|regards|best regards|warm regards|cheers|thanks|thank you|sincerely|yours),?\s*$", re.I),
]

OPT_OUT_KEYWORDS = (
    "not interested",
    'reply "no thanks"',
    "reply 'no thanks'",
    "reply stop",
    "unsubscribe",
    "opt out",
    "opt-out",
)


def _split_footer(text: str, opt_out_line: str = "", postal_address: str = "") -> tuple[str, str, str]:
    """Separate main body from trailing postal address and opt-out footer."""
    text = (text or "").strip()
    if not text:
        return "", "", ""

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    found_addr = ""
    found_opt = ""

    # Pop trailing opt-out / postal address / separator lines from the bottom
    while paragraphs:
        last = paragraphs[-1]
        last_lower = last.lower()
        lines = [l.strip() for l in last.split("\n") if l.strip()]

        # Handle combined footer block (e.g. "---\n<address>\n<opt-out>")
        non_sep = [l for l in lines if not set(l) <= {"-", "_", "—", " "}]
        if not non_sep:
            paragraphs.pop()
            continue

        is_opt = (opt_out_line and opt_out_line.strip().lower() in last_lower) or any(
            kw in last_lower for kw in OPT_OUT_KEYWORDS
        )
        is_addr = bool(postal_address and postal_address.strip().lower() in last_lower)

        if is_opt or is_addr:
            paragraphs.pop()
            for l in non_sep:
                ll = l.lower()
                if postal_address and postal_address.strip().lower() in ll:
                    found_addr = l
                elif (opt_out_line and opt_out_line.strip().lower() in ll) or any(
                    kw in ll for kw in OPT_OUT_KEYWORDS
                ):
                    found_opt = l
            continue
        break

    if not found_opt and opt_out_line:
        found_opt = opt_out_line.strip()
    if not found_addr and postal_address:
        found_addr = postal_address.strip()

    return "\n\n".join(paragraphs).strip(), found_addr, found_opt


def _strip_bare_name_signoff(main_body: str, persona) -> tuple[str, bool]:
    """Return (body, needs_formatted_signoff).

    If the body ends with just the sender's bare first/full name (e.g. 'Kaushal'),
    strip that bare line so we can replace it with a full formatted signature.
    If it already has a multi-line/greeting sign-off (e.g. 'Best,\\nKaushal'), keep it.
    """
    if not main_body:
        return "", True
    paragraphs = [p.strip() for p in main_body.split("\n\n") if p.strip()]
    if not paragraphs:
        return "", True

    last = paragraphs[-1]
    lines = [l.strip() for l in last.split("\n") if l.strip()]
    first_line = lines[0] if lines else ""

    for pat in SIGN_OFF_RES:
        if pat.match(first_line):
            return main_body, False

    p_name = (getattr(persona, "name", "") or "").strip() if persona else ""
    first_name = p_name.split()[0] if p_name else ""
    if len(lines) == 1 and p_name and first_line.lower() in (p_name.lower(), first_name.lower()):
        return "\n\n".join(paragraphs[:-1]).strip(), True

    if p_name and p_name.lower() in last.lower():
        return main_body, False

    return main_body, True


def build_sign_off(persona) -> str:
    """Create a clean sign-off block from persona."""
    if not persona:
        return ""
    name = getattr(persona, "name", "") or ""
    company = getattr(persona, "company", "") or ""
    role = getattr(persona, "role", "") or ""
    if not name and not company:
        return ""

    lines = ["Best,"]
    if name:
        lines.append(name)
    if role and company:
        lines.append(f"{role}, {company}")
    elif company:
        lines.append(company)
    return "\n".join(lines)


def format_email_text(body: str, persona=None, opt_out_line: str = "", postal_address: str = "") -> str:
    """Format clean, readable plain-text email."""
    main_body, addr, opt_out = _split_footer(body, opt_out_line, postal_address)
    main_body, need_sign_off = _strip_bare_name_signoff(main_body, persona)
    if need_sign_off:
        sign_off = build_sign_off(persona)
        if sign_off:
            main_body = f"{main_body}\n\n{sign_off}" if main_body else sign_off

    footer_lines = [x for x in (addr, opt_out) if x]
    if footer_lines:
        return f"{main_body}\n\n---\n" + "\n".join(footer_lines)
    return main_body.strip()


def format_email_html(body: str, persona=None, opt_out_line: str = "", postal_address: str = "") -> str:
    """Format responsive HTML email with clean typography, signature, and muted footer."""
    main_body, addr, opt_out = _split_footer(body, opt_out_line, postal_address)
    main_body, need_sign_off = _strip_bare_name_signoff(main_body, persona)

    paragraphs = [p.strip() for p in main_body.split("\n\n") if p.strip()]
    p_html_list = []
    for p in paragraphs:
        lines = [html_escape(l.strip()) for l in p.split("\n") if l.strip()]
        p_html_list.append(f'<p style="margin: 0 0 16px 0; color: #202124;">{"<br>".join(lines)}</p>')
    body_html = "\n    ".join(p_html_list)

    sign_off_html = ""
    if need_sign_off and persona:
        name = getattr(persona, "name", "") or ""
        company = getattr(persona, "company", "") or ""
        role = getattr(persona, "role", "") or ""
        if name or company:
            sub = f"{role}, {company}" if (role and company) else company
            sign_off_html = f"""
    <div style="margin-top: 24px; color: #3c4043; line-height: 1.5;">
      <div>Best,</div>
      {f'<div style="font-weight: 600; margin-top: 4px; color: #202124;">{html_escape(name)}</div>' if name else ''}
      {f'<div style="color: #5f6368; font-size: 13px;">{html_escape(sub)}</div>' if sub else ''}
    </div>"""

    footer_parts = [html_escape(x) for x in (addr, opt_out) if x]
    footer_html = ""
    if footer_parts:
        footer_html = f"""
    <div style="margin-top: 32px; padding-top: 12px; border-top: 1px solid #e8eaed; font-size: 11px; color: #80868b; line-height: 1.5;">
      {"<br>".join(footer_parts)}
    </div>"""

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #202124; background-color: #ffffff; margin: 0; padding: 0;">
  <div style="max-width: 600px; padding: 12px 0;">
    {body_html}{sign_off_html}{footer_html}
  </div>
</body>
</html>"""


def prepare_email_message(
    msg: EmailMessage,
    body: str,
    persona=None,
    opt_out_line: str = "",
    postal_address: str = "",
):
    """Attach clean plain-text and HTML alternatives to an EmailMessage."""
    plain = format_email_text(body, persona=persona, opt_out_line=opt_out_line, postal_address=postal_address)
    html = format_email_html(body, persona=persona, opt_out_line=opt_out_line, postal_address=postal_address)
    msg.set_content(plain)
    msg.add_alternative(html, subtype="html")
