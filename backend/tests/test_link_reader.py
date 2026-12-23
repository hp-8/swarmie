"""Website links as pitches: what counts as a link, SSRF guards, text extraction."""

from __future__ import annotations

import socket

import httpx
import pytest

from app.services import link_reader as lr

PAGE = """<html><head><title>GradeLoop</title><meta name="description" content="Grade worksheets by photo.">
<style>.x{}</style><script>var secret = 1</script></head><body><nav>Home Login</nav>
<h1>Mark thirty worksheets in two minutes</h1><p>Teachers photograph handwritten work and get marks,
comments and a class summary without spending Sunday evening grading.</p><p>$9 a month per teacher.</p></body></html>"""


@pytest.fixture
def web(monkeypatch):
    """Route the reader's client to a handler; every host resolves to `ips[host]`."""
    ips: dict[str, str] = {}
    monkeypatch.setattr(lr.socket, "getaddrinfo", lambda host, port, *a: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", (ips.get(host, "93.184.216.34"), port))])
    real = httpx.Client

    def install(handler):
        monkeypatch.setattr(lr.httpx, "Client",
                            lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
        return ips
    return install


@pytest.mark.parametrize("text,url", [
    ("https://acme.com", "https://acme.com"),
    ("acme.com/pricing", "https://acme.com/pricing"),
    ("www.acme.com", "https://www.acme.com"),
    ("Review my site: https://acme.com.", "https://acme.com"),
])
def test_link_only_input_is_a_link(text, url):
    assert lr.find_link(text, 8)[0] == url


@pytest.mark.parametrize("text", [
    "An invoicing tool for freelance designers that chases late payments, see https://acme.com",
    "https://a.com https://b.com", "just words",
])
def test_pitch_mentioning_a_link_is_not_a_link(text):
    assert lr.find_link(text, 8) is None


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.4", "169.254.169.254", "192.168.1.1", "100.64.0.1", "0.0.0.0"])
def test_private_addresses_are_refused(web, ip):
    def never(_request):
        raise AssertionError("must not connect")
    web(never)["evil.test"] = ip
    with pytest.raises(lr.LinkError, match="public website"):
        lr.fetch("https://evil.test/")


def test_redirect_to_private_address_is_refused(web):
    ips = web(lambda r: httpx.Response(302, headers={"location": "http://inside.test/"}))
    ips["inside.test"] = "169.254.169.254"
    with pytest.raises(lr.LinkError, match="public website"):
        lr.fetch("https://ok.test/")


@pytest.mark.parametrize("url", ["ftp://a.com", "https://a.com:8080", "https://u:p@a.com", "https://a.com:x"])
def test_odd_urls_are_refused(web, url):
    web(lambda r: httpx.Response(200))
    with pytest.raises(lr.LinkError):
        lr.fetch(url)


def test_connection_is_pinned_to_the_checked_ip(web):
    seen = []

    def handler(request):
        seen.append((request.url.host, request.headers["host"], request.extensions["sni_hostname"]))
        return httpx.Response(200, html=PAGE)
    web(handler)
    lr.fetch("https://acme.com/")
    assert seen == [("93.184.216.34", "acme.com", "acme.com")]


@pytest.mark.parametrize("url", ["https://chatgpt.com/share/abc", "https://claude.ai/share/abc", "https://www.perplexity.ai/x"])
def test_chat_links_explain_what_to_do(web, url):
    web(lambda r: httpx.Response(200, html=PAGE))
    with pytest.raises(lr.LinkError, match="paste"):
        lr.read_link(url)


def test_reads_copy_and_drops_code_and_menus(web):
    web(lambda r: httpx.Response(200, html=PAGE))
    text = lr.read_link("https://acme.com", "be harsh")
    assert "Mark thirty worksheets" in text and "Grade worksheets by photo." in text and "be harsh" in text
    assert "secret" not in text and "Login" not in text


def test_empty_app_shell_asks_for_text(web):
    web(lambda r: httpx.Response(200, html="<title>App</title><div id=app></div>"))
    with pytest.raises(lr.LinkError, match="almost no text"):
        lr.read_link("https://acme.com")


def test_oversized_page_is_truncated(web):
    web(lambda r: httpx.Response(200, html="<p>" + "word " * 1_000_000))
    assert len(lr.fetch("https://acme.com")) <= lr.MAX_BYTES
    assert len(lr.read_link("https://acme.com")) <= lr.MAX_TEXT
