"""Send transactional emails with the embedded Videoflix logo."""

from pathlib import Path

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

LOGO_PATH = Path(__file__).with_name("email_assets") / "videoflix-logo.png"
LOGO_CID = "videoflix-logo@videoflix"


class VideoflixEmail(EmailMultiAlternatives):
    """Attach the logo to the HTML part of a multipart email."""

    def message(self, *args, **kwargs):
        """Build the message and add the inline PNG to its HTML part."""
        message = super().message(*args, **kwargs)
        html_part = message.get_body(preferencelist=("html",))
        if html_part is not None:
            html_part.add_related(
                LOGO_PATH.read_bytes(),
                maintype="image",
                subtype="png",
                cid=f"<{LOGO_CID}>",
                disposition="inline",
            )
        return message


def send_videoflix_email(*, subject, message, from_email, recipient_list, template_name, context):
    """Send a plain-text email with a branded HTML alternative."""
    email = VideoflixEmail(
        subject=subject,
        body=message,
        from_email=from_email,
        to=recipient_list,
    )
    html = render_to_string(template_name, {**context, "logo_cid": LOGO_CID})
    email.attach_alternative(html, "text/html")
    return email.send()
