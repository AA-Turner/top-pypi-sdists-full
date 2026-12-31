"""The mark on a link in our emails to the dashboard. The server writes it; the dashboard takes it off the address and says so."""

#: After `#`, the last part: `#from_email=<the email's open_id>`.
FROM_EMAIL = "from_email"
#: `POST <this>/<open_id>`, with the reader's session: they followed one of that email's links.
EMAIL_LINKS_PATH = "/emails/links"
