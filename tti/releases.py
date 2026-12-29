"""Only full releases from the configurator repository are update candidates."""
from dataclasses import dataclass
import hashlib
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from tti.compatibility import VERSION, version_key

REPO = 'deadlyfishes/tti-sp-configurator-app'
LATEST = f'https://api.github.com/repos/{REPO}/releases/latest'
RELEASES = f'https://github.com/{REPO}/releases'
MAX_ZIP = 512 * 1024**2
MAX_INFO = 1024**2


@dataclass(frozen=True)
class Release:
    tag: str
    notes: str
    url: str = ''
    size: int = 0
    digest: str = ''


def published(data):
    return (isinstance(data, dict) and data.get('draft') is False and
            data.get('prerelease') is False and bool(data.get('published_at')))


def candidate(data, current=VERSION):
    if not published(data):
        return None
    tag = data.get('tag_name')
    if version_key(tag) <= version_key(current):
        return None
    notes = str(data.get('body') or 'No release notes provided.')[:16000]
    names = {'TTI-Mission-Configurator-Windows.zip',
             f'TTI-Mission-Configurator-v{tag.lstrip("vV")}-Windows.zip'}
    portable = f'TTI-Mission-Configurator-v{tag.lstrip("vV")}-Portable.zip'
    if any(a.get('name') == portable for a in data.get('assets', [])):
        names = {portable}
    assets = [a for a in data.get('assets', []) if a.get('name') in names
              and a.get('state') == 'uploaded']
    if len(assets) == 1:
        asset = assets[0]
        url = f"{RELEASES}/download/{tag}/{asset['name']}"
        size, digest = asset.get('size'), asset.get('digest') or ''
        if (asset.get('browser_download_url') == url and type(size) is int and
                0 < size <= MAX_ZIP and re.fullmatch('sha256:[a-f0-9]{64}', digest)):
            return Release(tag, notes, url, size, digest[7:])
    # Never offer unverified code, even if a release page exists.
    return Release(tag, notes)


class GitHubRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if (req.full_url == LATEST or url.scheme != 'https' or url.netloc not in
                ('github.com', 'release-assets.githubusercontent.com',
                 'objects.githubusercontent.com', 'github-releases.githubusercontent.com')):
            raise ValueError('Unexpected redirect from GitHub.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    request = Request(url, headers={'User-Agent': 'TTI-Mission-Configurator/' + VERSION,
                                    'Accept': 'application/vnd.github+json' if url == LATEST else 'application/octet-stream'})
    return build_opener(GitHubRedirects()).open(request, timeout=15)


def check(*, require_published=False):
    try:
        with fetch(LATEST) as response:
            raw = response.read(MAX_INFO + 1)
    except HTTPError as e:
        if e.code == 404 and not require_published:
            return None
        raise
    if len(raw) > MAX_INFO:
        raise ValueError('Release information exceeds the size limit.')
    data = json.loads(raw)
    if require_published and not published(data):
        raise ValueError('Could not verify the latest published Configurator release.')
    return candidate(data)


def download(release, path, progress):
    # Resolve again in case a release has been withdrawn or its asset replaced.
    if not release.url or check() != release:
        raise ValueError('Release information changed. Check for Updates again.')
    digest = hashlib.sha256()
    received = 0
    with fetch(release.url) as stream, path.open('xb') as out:
        while chunk := stream.read(256 * 1024):
            received += len(chunk)
            if received > release.size:
                raise ValueError('Unexpected update size.')
            digest.update(chunk)
            out.write(chunk)
            progress(received, release.size)
    if received != release.size or digest.hexdigest() != release.digest:
        raise ValueError('The download did not match the GitHub release. Please retry.')
