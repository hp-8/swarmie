"""Turn a founder's website link into text the panel can review.

The URL comes from strangers, so the fetch is locked down: public IPv4 only,
ports 80/443, the connection pinned to the address we checked (no DNS
rebinding), every redirect re-checked, and hard caps on size and time.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

MAX_BYTES = 2_000_000
MAX_TEXT = 20_000
MAX_REDIRECTS = 4
DEADLINE_SECONDS = 12
MIN_WORDS = 25  # fewer than this and the panel would be reviewing a page title

_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_BARE_DOMAIN = re.compile(r"(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?", re.I)
_WORD = re.compile(r"[A-Za-z]{2,}")
# Chat share pages are drawn in the browser and block servers, so we never get the text.
_CHAT_HOSTS = ("chatgpt.com", "chat.openai.com", "claude.ai", "gemini.google.com", "g.co",
               "perplexity.ai", "grok.com")

CHAT_LINK = (
    "We can't open chat links: ChatGPT, Claude and similar apps block other sites from reading them. "
    "Open the chat, copy the messages about your idea and paste them here instead."
)


class LinkError(ValueError):
    """The message is written for the user."""


def find_link(text: str, min_words: int) -> tuple[str, str] | None:
    """(url, surrounding note) when the input is basically a link, else None.

    A pitch that merely mentions a URL is reviewed as written.
    """
    text = text.strip()
    if _BARE_DOMAIN.fullmatch(text):
        return f"https://{text}", ""
    urls = _URL.findall(text)
    if len(urls) != 1:
        return None
    note = text.replace(urls[0], " ").strip()
    if len(_WORD.findall(note)) >= min_words:
        return None
    url = urls[0].rstrip(".,;:!?)>\"'")
    return (url if url.lower().startswith("http") else f"https://{url}"), note


def _public_ip(host: str, port: int) -> str:
    try:
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    except (OSError, UnicodeError) as exc:
        raise LinkError("We couldn't find that website. Check the link and try again.") from exc
    ips = [info[4][0] for info in infos]
    if not ips or not all(ipaddress.ip_address(ip).is_global for ip in ips):
        raise LinkError("That link doesn't point to a public website.")
    return ips[0]


def _get(client: httpx.Client, url: str, deadline: float) -> tuple[httpx.Response, bytes]:
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as exc:
        raise LinkError("That link doesn't look right. Check it and try again.") from exc
    if parts.scheme not in ("http", "https") or not host or parts.username or port not in (None, 80, 443):
        raise LinkError("Use a normal website link, like https://yourproduct.com.")
    if any(host == h or host.endswith(f".{h}") for h in _CHAT_HOSTS):
        raise LinkError(CHAT_LINK)
    ip = _public_ip(host, port or (443 if parts.scheme == "https" else 80))
    request = client.build_request(
        "GET", httpx.URL(url).copy_with(host=ip),
        headers={"Host": parts.netloc},
        extensions={"sni_hostname": host},  # certificate is still verified against the real host
    )
    response = client.send(request, stream=True)
    try:
        body = bytearray()
        if not response.is_redirect:
            for chunk in response.iter_bytes(16_384):
                body += chunk
                if len(body) >= MAX_BYTES:
                    break
                if time.monotonic() > deadline:
                    raise LinkError("That website took too long to answer. Paste the text from it instead.")
        return response, bytes(body[:MAX_BYTES])
    finally:
        response.close()


def fetch(url: str) -> str:
    """HTML of a public page, following redirects safely."""
    deadline = time.monotonic() + DEADLINE_SECONDS
    headers = {"User-Agent": "SwarmieBot/1.0 (+https://swarmie.harshpatadia.com)",
               "Accept": "text/html,application/xhtml+xml,text/plain"}
    try:
        # trust_env off: a proxy would resolve the host itself and skip the IP check.
        with httpx.Client(timeout=6, trust_env=False, headers=headers) as client:
            for _ in range(MAX_REDIRECTS + 1):
                if time.monotonic() > deadline:
                    break
                response, body = _get(client, url, deadline)
                if response.is_redirect:
                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                if response.status_code >= 400:
                    raise LinkError(
                        f"That website wouldn't let us read it (error {response.status_code}). "
                        "Paste the text from it instead.")
                kind = response.headers.get("content-type", "text/html").lower()
                if "html" not in kind and "text/plain" not in kind:
                    raise LinkError("That link isn't a web page. Paste the text from it instead.")
                try:
                    return body.decode(response.encoding or "utf-8", errors="replace")
                except LookupError:
                    return body.decode("utf-8", errors="replace")
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise LinkError("We couldn't open that website. Check the link, or paste the text instead.") from exc
    raise LinkError("That website redirected too many times. Paste the text from it instead.")


class _PageText(HTMLParser):
    _SKIP = {"script", "style", "noscript", "svg", "template", "nav", "iframe", "select"}
    _BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "section", "tr", "article", "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip: list[str] = []
        self.in_title = False
        self.title = ""
        self.meta: list[str] = []
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title" and not self.skip:
            self.in_title = True
        elif tag == "meta":
            a = dict(attrs)
            if (a.get("name") or a.get("property") or "").lower() in ("description", "og:description"):
                content = (a.get("content") or "").strip()
                if content and content not in self.meta:
                    self.meta.append(content)
        elif tag in self._SKIP:
            self.skip.append(tag)
        elif tag in self._BLOCK:
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag in self.skip:
            # Unclosed inner tags must not swallow the rest of the page.
            while self.skip.pop() != tag:
                pass

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.text.append(data)


def page_text(html: str) -> str:
    parser = _PageText()
    parser.feed(html)
    parser.close()
    lines, seen = [], set()
    for line in "".join(parser.text).split("\n"):
        line = " ".join(line.split())
        if line and line not in seen:  # carousels and responsive menus repeat themselves
            seen.add(line)
            lines.append(line)
    return "\n".join([" ".join(parser.title.split()), *parser.meta, *lines]).strip()


def read_link(url: str, note: str = "") -> str:
    text = page_text(fetch(url))
    if len(_WORD.findall(text)) < MIN_WORDS:
        raise LinkError(
            "We opened that site but found almost no text on it (some sites only load in a browser). "
            "Paste the text from your homepage instead.")
    head = f"WEBSITE: {url}\n" + (f"FOUNDER'S NOTE: {note}\n" if note else "")
    return (head + "\n" + text)[:MAX_TEXT]
