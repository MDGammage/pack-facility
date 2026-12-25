#!/usr/bin/env python3
"""Report the nightly run (.github/workflows/nightly.yml) as a GitHub issue: `nightly_report.py`.

The environment gives NEEDS (the workflow's `toJSON(needs)`: each job's result), RUN_URL, GITHUB_REPOSITORY,
GITHUB_API_URL and GH_TOKEN. When a job's result is neither `success` nor `skipped`, it opens an issue titled TITLE,
or comments on the open one, naming those jobs and the run's link. When every job passed it closes the open one with a
comment. It reads and writes nothing else.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

LABEL = "nightly"
TITLE = "Nightly checks failed on gandalf"


def failed(needs):
    """The jobs whose result is not success or skipped, as {job: result}."""
    return {job: info.get("result", "unknown") for job, info in sorted(needs.items())
            if info.get("result") not in ("success", "skipped")}


def body(bad, url):
    jobs = "\n".join("- `%s`: %s" % (job, result) for job, result in bad.items())
    return "The nightly run on `main` had failing jobs: %s\n\n%s" % (url, jobs)


_DEFAULT_PORTS = {"http": 80, "https": 443}


def api_base():
    return (os.environ.get("GITHUB_API_URL") or "https://api.github.com").rstrip("/")


def _origin(url):
    u = urllib.parse.urlsplit(url)
    scheme = u.scheme.lower()
    if (scheme not in _DEFAULT_PORTS or not u.hostname or "\\" in u.netloc
            or u.username is not None or u.password is not None):
        return None
    try:
        port = u.port
    except ValueError:
        return None
    return (scheme, u.hostname, _DEFAULT_PORTS[scheme] if port is None else port)


def _require_same_origin(url, base_url, kind):
    base_orig = _origin(base_url)
    if base_orig is None:
        raise ValueError("invalid GITHUB_API_URL origin: %s" % base_url)
    if _origin(url) != base_orig:
        raise ValueError("refusing cross-origin %s URL: %s" % (kind, url))


class _SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, base_url):
        self.base_url = base_url

    def http_error_302(self, req, fp, code, msg, headers):
        vals = []
        for k in ("location", "uri"):
            vals.extend((headers.get_all(k) or []) if hasattr(headers, "get_all")
                        else ([headers[k]] if k in headers else []))
        for target in vals:
            try:
                _require_same_origin(urllib.parse.urljoin(req.full_url, target), self.base_url, "redirect")
            except ValueError:
                fp.close()
                raise
        return super().http_error_302(req, fp, code, msg, headers)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            try:
                _require_same_origin(new.full_url, self.base_url, "redirect")
            except ValueError:
                fp.close()
                raise
        return new


def request(method, url, data=None):
    base = api_base()
    _require_same_origin(url, base, "API")
    req = urllib.request.Request(
        url, method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
    opener = urllib.request.build_opener(_SameOriginRedirect(base))
    with opener.open(req, timeout=30) as r:
        links = (r.headers.get_all("Link") or [] if hasattr(r.headers, "get_all")
                 else ([r.headers["Link"]] if "Link" in r.headers else []))
        return json.loads(r.read() or b"null"), links, r.geturl()


def api(method, path, data=None):
    return request(method, api_base() + path, data)[0]


def _parse_links(headers):
    for header in headers:
        i, n = 0, len(header)
        while i < n:
            while i < n and header[i] in " \t,":
                i += 1
            if i >= n:
                break
            if header[i] != "<":
                raise ValueError("malformed Link header: %r" % (header,))
            end = header.find(">", i + 1)
            if end < 0:
                raise ValueError("unterminated URI in Link header: %r" % (header,))
            target = header[i + 1:end].strip()
            if not target:
                raise ValueError("empty URI in Link header: %r" % (header,))
            i = end + 1
            params = {}
            while i < n:
                while i < n and header[i] in " \t":
                    i += 1
                if i >= n or header[i] == ",":
                    i += 1
                    break
                if header[i] != ";":
                    raise ValueError("malformed Link parameter in %r" % (header,))
                i += 1
                while i < n and header[i] in " \t":
                    i += 1
                eq = i
                while eq < n and header[eq] not in "=;, \t":
                    eq += 1
                key = header[i:eq].lower()
                i = eq
                while i < n and header[i] in " \t":
                    i += 1
                val = ""
                if i < n and header[i] == "=":
                    i += 1
                    while i < n and header[i] in " \t":
                        i += 1
                    if i < n and header[i] == '"':
                        i += 1
                        buf = []
                        while i < n and header[i] != '"':
                            if header[i] == "\\" and i + 1 < n:
                                i += 1
                            buf.append(header[i])
                            i += 1
                        if i >= n:
                            raise ValueError("unterminated quote in Link header: %r" % (header,))
                        i += 1
                        val = "".join(buf)
                    else:
                        ve = i
                        while ve < n and header[ve] not in ";, \t":
                            ve += 1
                        val = header[i:ve]
                        i = ve
                if key and key not in params:
                    params[key] = val
            yield target, params


def next_link(headers, current_url, base_url):
    for target, params in _parse_links(headers):
        if "next" in params.get("rel", "").lower().split():
            url = urllib.parse.urljoin(current_url, target)
            _require_same_origin(url, base_url, "Link next")
            return url
    return None


def open_issues(repo):
    base = api_base()
    url = "%s/repos/%s/issues?state=open&per_page=100" % (base, repo)
    seen, issues = set(), []
    while url is not None:
        if url in seen:
            raise RuntimeError("Link pagination cycle at %s" % url)
        seen.add(url)
        res = request("GET", url)
        batch, links, final_url = (*res, url) if len(res) == 2 else res
        if final_url != url:
            if final_url in seen:
                raise RuntimeError("Link pagination cycle at %s" % final_url)
            seen.add(final_url)
        if not isinstance(batch, list) or not all(isinstance(i, dict) for i in batch):
            raise ValueError("expected a JSON list of issue objects from %s" % final_url)
        issues.extend(i for i in batch if i.get("pull_request") is None)
        url = next_link(links, final_url, base)
    return issues


def main(argv):
    bad = failed(json.loads(os.environ["NEEDS"]))
    url, repo = os.environ["RUN_URL"], os.environ["GITHUB_REPOSITORY"]
    # Found by its title, not its label: a label the token cannot create would be dropped without a word.
    open_ = [i for i in open_issues(repo) if i.get("title") == TITLE]
    issue = open_[0]["number"] if open_ else None
    if not bad:
        if issue:
            api("POST", "/repos/%s/issues/%d/comments" % (repo, issue), {"body": "Passed again: %s" % url})
            api("PATCH", "/repos/%s/issues/%d" % (repo, issue), {"state": "closed"})
        return 0
    text = body(bad, url)
    if issue:
        api("POST", "/repos/%s/issues/%d/comments" % (repo, issue), {"body": text})
    else:
        api("POST", "/repos/%s/issues" % repo, {"title": TITLE, "body": text, "labels": [LABEL]})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
