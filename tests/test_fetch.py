import pytest

from policybench.fetch import BlockedError, Fetcher, USER_AGENT, parse_robots
from conftest import FAKE_HOST, FakeWeb

ALLOW = frozenset({FAKE_HOST, "static.cigna.com"})


def test_bare_disallow_without_user_agent_blocks_everyone():
    # The stdlib parser ignores this; our parser must not.
    rp = parse_robots(200, "# no crawling\nDisallow: /\n", "ftp.example")
    assert not rp.can_fetch(USER_AGENT, "https://ftp.example/anything")


def test_403_on_robots_means_disallow_all():
    rp = parse_robots(403, "Access Denied", "www.example")
    assert not rp.can_fetch(USER_AGENT, "https://www.example/page")


def test_404_on_robots_means_allow():
    rp = parse_robots(404, "", "www.example")
    assert rp.can_fetch(USER_AGENT, "https://www.example/page")


def test_api_host_without_robots_is_allowed():
    rp = parse_robots(403, '{"message":"Forbidden"}', "api.coverage.cms.gov")
    assert rp.can_fetch(USER_AGENT, "https://api.coverage.cms.gov/v1/data/ncd/")


def test_host_not_on_allow_list_is_refused(tmp_path):
    f = Fetcher(tmp_path, delay=0, client=FakeWeb({}).client(), allowed_hosts=ALLOW)
    with pytest.raises(BlockedError):
        f.get("https://not-allowed.example/x.pdf")


@pytest.mark.parametrize("path", ["/assets/chcp/secure/x.pdf", "/assets/chcp/medical/x.html"])
def test_cigna_disallowed_paths_are_hard_blocked(tmp_path, path):
    web = FakeWeb({})
    f = Fetcher(tmp_path, delay=0, client=web.client(), allowed_hosts=ALLOW)
    with pytest.raises(BlockedError):
        f.get("https://static.cigna.com" + path)
    assert web.hits == []  # refused before any request, even robots.txt


def test_robots_disallow_is_obeyed(tmp_path):
    web = FakeWeb({f"https://{FAKE_HOST}/robots.txt": (200, b"User-agent: *\nDisallow: /private/\n", {})})
    f = Fetcher(tmp_path, delay=0, client=web.client(), allowed_hosts=ALLOW)
    with pytest.raises(BlockedError):
        f.get(f"https://{FAKE_HOST}/private/doc.pdf")
    assert f"https://{FAKE_HOST}/private/doc.pdf" not in web.hits


def test_cache_avoids_second_download(tmp_path):
    url = f"https://{FAKE_HOST}/doc.pdf"
    web = FakeWeb({f"https://{FAKE_HOST}/robots.txt": (404, b"", {}), url: (200, b"%PDF-fake", {})})
    f = Fetcher(tmp_path, delay=0, client=web.client(), allowed_hosts=ALLOW)
    a = f.get(url)
    b = f.get(url)
    assert a.sha256 == b.sha256 and b.from_cache
    assert web.hits.count(url) == 1


def test_refresh_uses_conditional_request_and_304(tmp_path):
    url = f"https://{FAKE_HOST}/doc.pdf"
    web = FakeWeb({f"https://{FAKE_HOST}/robots.txt": (404, b"", {}),
                   url: (200, b"%PDF-fake", {"etag": '"v1"'})})
    f = Fetcher(tmp_path, delay=0, client=web.client(), allowed_hosts=ALLOW)
    f.get(url)
    again = f.get(url, refresh=True)
    assert again.from_cache and again.body == b"%PDF-fake"
    assert web.hits.count(url) == 2  # second was a conditional request answered 304
