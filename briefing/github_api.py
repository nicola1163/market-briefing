"""Minimal GitHub REST helpers (releases = episode storage, tags = 'already sent' markers)."""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from .config import env, log

API = "https://api.github.com"


def repo() -> str:
    r = env("GITHUB_REPOSITORY")
    if not r:
        raise RuntimeError("GITHUB_REPOSITORY is not set (only available in GitHub Actions)")
    return r


def available() -> bool:
    return bool(env("GITHUB_REPOSITORY") and env("GITHUB_TOKEN"))


def _h(extra: dict | None = None) -> dict:
    h = {"Authorization": f"Bearer {env('GITHUB_TOKEN')}", "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28"}
    h.update(extra or {})
    return h


def _req(method: str, url: str, ok=(200, 201, 204), **kw) -> requests.Response:
    if not url.startswith("http"):
        url = f"{API}{url}"
    r = requests.request(method, url, headers=_h(kw.pop("headers", None)), timeout=120, **kw)
    if r.status_code not in ok:
        raise RuntimeError(f"GitHub API {method} {url} -> {r.status_code}: {r.text[:300]}")
    return r


def pages_url() -> str:
    custom = env("PAGES_URL")
    if custom:
        return custom.rstrip("/") + "/"
    owner, name = repo().split("/")
    if name.lower() == f"{owner.lower()}.github.io":
        return f"https://{owner.lower()}.github.io/"
    return f"https://{owner.lower()}.github.io/{name}/"


# ---------------------------------------------------------------- releases
def list_releases() -> list[dict]:
    out, page = [], 1
    while True:
        r = _req("GET", f"/repos/{repo()}/releases", params={"per_page": 100, "page": page}).json()
        out += r
        if len(r) < 100:
            return out
        page += 1


def get_release(tag: str) -> dict | None:
    r = _req("GET", f"/repos/{repo()}/releases/tags/{tag}", ok=(200, 404))
    return r.json() if r.status_code == 200 else None


def delete_release(rel: dict) -> None:
    _req("DELETE", f"/repos/{repo()}/releases/{rel['id']}", ok=(204, 404))
    _req("DELETE", f"/repos/{repo()}/git/refs/tags/{rel['tag_name']}", ok=(204, 404, 422))
    log(f"deleted release {rel['tag_name']}")


def create_release(tag: str, name: str, body: str, mp3: Path) -> dict:
    old = get_release(tag)
    if old:
        delete_release(old)
    rel = _req("POST", f"/repos/{repo()}/releases",
               json={"tag_name": tag, "name": name, "body": body,
                     "target_commitish": env("GITHUB_SHA") or "main"}).json()
    upload = rel["upload_url"].split("{")[0]
    with open(mp3, "rb") as fh:
        asset = _req("POST", upload, params={"name": mp3.name}, data=fh,
                     headers={"Content-Type": "audio/mpeg"}).json()
    rel["assets"] = [asset]
    log(f"created release {tag} with {mp3.name} ({asset['size']} bytes)")
    return rel


# ---------------------------------------------------------------- markers
def _marker_ref(name: str) -> str:
    return f"tags/marker/{name}"


def marker_exists(name: str) -> bool:
    r = _req("GET", f"/repos/{repo()}/git/ref/{_marker_ref(name)}", ok=(200, 404))
    return r.status_code == 200


def create_marker(name: str) -> None:
    sha = env("GITHUB_SHA")
    if not sha:
        sha = _req("GET", f"/repos/{repo()}/commits/HEAD").json()["sha"]
    _req("POST", f"/repos/{repo()}/git/refs", ok=(201, 422),
         json={"ref": f"refs/{_marker_ref(name)}", "sha": sha})


def prune_markers(keep_days: int = 21) -> None:
    refs = _req("GET", f"/repos/{repo()}/git/matching-refs/tags/marker/").json()
    cutoff = (datetime.now(timezone.utc) - timedelta(days=keep_days)).date().isoformat()
    for ref in refs:
        # ref like refs/tags/marker/<job>/<YYYY-MM-DD>
        day = ref["ref"].rsplit("/", 1)[-1]
        if len(day) == 10 and day < cutoff:
            _req("DELETE", f"/repos/{repo()}/git/{ref['ref']}", ok=(204, 404, 422))


# ---------------------------------------------------------------- keepalive
def keepalive(max_age_days: int = 40) -> None:
    """GitHub pauses scheduled workflows in public repos after 60 days without activity.
    If the last commit is older than max_age_days, write a tiny commit to keep schedules alive."""
    commit = _req("GET", f"/repos/{repo()}/commits", params={"per_page": 1}).json()[0]
    last = datetime.fromisoformat(commit["commit"]["committer"]["date"].replace("Z", "+00:00"))
    if datetime.now(timezone.utc) - last < timedelta(days=max_age_days):
        return
    path = ".github/keepalive.txt"
    r = _req("GET", f"/repos/{repo()}/contents/{path}", ok=(200, 404))
    payload = {"message": "chore: keep scheduled workflows active",
               "content": base64.b64encode(datetime.now(timezone.utc).isoformat().encode()).decode()}
    if r.status_code == 200:
        payload["sha"] = r.json()["sha"]
    _req("PUT", f"/repos/{repo()}/contents/{path}", json=payload)
    log("keepalive commit written")
