#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Upstream check: are the apps that pin an upstream release still in step with it?

    python3 tools/check_upstream.py [--report FILE] [shadps4] [kytyps5] [helixsr] [ppsspp] [pcsx2] [rpcs3]
                                    [directmesh] [vita3k] [xenia] [mesa] [ffmpeg] [webcam] [speedtest] [vrm] [pypi]
                                    # all when none is named

The BC-250 shadPS4 Manager installs shadPS4's newest nightly (owner, 28-11-2026). shadPS4 keeps only one nightly on
GitHub and deletes it when the next one comes, so nothing is pinned (apps/shadps4/shadps4_manager/emulator.py: REPO,
and PUBLISHED, the day of the nightly that version of the app was made with), read here without importing the app:
 * the newest nightly: it must have the Linux SDL zip with a SHA-256 GitHub publishes, or Install fails. A nightly
   newer than PUBLISHED is no drift: Install takes it. The report names it, as a reminder to look at what changed.

BC-250 KytyPS5 Manager pins one KytyPS5-Native release the same way (apps/kytyps5/kytyps5_manager/emulator.py: VERSION,
PUBLISHED, SHA256; TAG and ASSET follow from VERSION). Its releases are named after their date and commit, so a
release is newer when it has another tag and was published on a later day:
 * the latest release: newer than the pin means a new version of the app; the report gives its Linux archive and
   the SHA-256 GitHub publishes for it, for the pin;
 * the pinned release's archive: the SHA-256 GitHub publishes for it must still be the pinned one.

The BC-250 Upscaler Manager gets the latest HelixSR release of one major version, or the fallback its developer names
(apps/upscaler/upscaler/acquire.py: SUPPORTED_MAJOR, KNOWN_VERSION, FALLBACK_VERSION), read here without
importing the app:
 * the latest stable release: newer than KNOWN_VERSION means the app gets it without having been checked against it;
   what changed (setup options, the files in the zip, helixsr.ini) needs a look, and a try on the board. A later major
   than SUPPORTED_MAJOR the app does not offer: moving the app to it is the work to do;
 * the fallback the latest release's notes name ("If 1.9.0 does not work for you, use HelixSR 1.8.1") must be
   FALLBACK_VERSION, and that release must still have its zip.

The PPSSPP, PCSX2 and RPCS3 Managers and Mesh Shaders pin one release each (VERSION in the emulator.py of
PPSSPP and PCSX2's stable channel, RPCS3's LANDMARK, DIRECTMESH in bc250-mesh-shaders.sh), read here without
importing the app:
 * the latest stable release (DirectMesh: the newest directmesh-v<version> tag; a tag with more after the version is a
   development candidate and skipped): newer than the pin means a new version of the app, tried on the board first. Their checksums are checked by the apps themselves when they download.
The governor's version is whatever COPR built, nothing in the repository pins it: the GPU Manager says when
filippor's release is newer than the installed package.

The Vita3K and Xenia Managers bring one build each (BUILD, SHA256 in their emulator.py; Xenia's PUBLISHED), read here
without importing the app (owner, 04-11-2026: they come in, though both publish a build almost daily):
 * the newest build: a later one (Vita3K: a higher build number; Xenia: published later) means a new version of the
   app could bring it, after it is tried on the board; the app itself already tells its users that a newer one is out;
 * the pinned build: its AppImage must still be on GitHub, published with the pinned SHA-256 (or without one, which
   older uploads lack: the app checks the download itself).

Mesa (Bazzite/Windows 2, 05-11-2026): BC-250 Mesh Shaders builds RADV from one Mesa release (MESA_VER in
apps/mesh/bc250-mesh-shaders.sh, with DirectMesh's patch and the suite's for it), BC-250 ACE Queues from the system's
Mesa with one patch (apps/ace/mesa/gfx1013-ace-queue.patch). Against Mesa's newest release (its tags on GitLab; a
release candidate is none):
 * newer than MESA_VER means a new version of Mesh Shaders, with the patches moved to it, tried on the board;
 * the ACE patch must apply to it (patch -p1 --dry-run on the files it touches, fetched at that release), as Bazzite
   moves to it and the app then builds for it.

BC-250 PS Remote Play builds FFmpeg from one release and takes libva's headers from one (FFMPEG_VERSION,
LIBVA_VERSION in apps/consoles/native/ffmpeg/build.sh). Against FFmpeg's release tags (n<version> on its GitHub
mirror) and libva's latest release: a newer FFmpeg on the pinned branch (its fixes), a newer branch (a bigger move),
a newer libva.

BC-250 Webcam Manager downloads each camera's firmware from one commit of a GitHub repository (PINNED in
apps/webcam/webcam/firmware.py): the file there must still be the pinned one (SHA-256), and the file on the
repository's default branch the same; changed or gone there means a new version of the app could follow it.

BC-250 Board Test's development tool installs one release of Ookla's speedtest CLI (SPEEDTEST_VERSION in
apps/check/development/tools/install-requirements.sh); Ookla's Homebrew formula names the current one.

BC-250 Quickfix's VRM Sensors brings the source of the bc250_vrm kernel module, unchanged files of one tag of its
repository (VRM_REPO, VRM_TAG, VRM_COMMIT in apps/quickfix/quickfix/system.py). The repository has tags, no releases:
a tag with a higher version means a new version of the app could bring it, and the pinned tag must still be the
pinned commit.

The Python packages the portal, core and the apps require (portal/requirements.txt, core/pyproject.toml,
apps/<key>/requirements.txt) each cap a package below a version, as "cryptography>=42,<51". Against PyPI's latest
release of each package: a release above an app's cap means a new version of that app could take it, after the app is
tried with it on the board. tools/move_requirement.py raises the caps.

Exit code 0: all in step; 1: an upstream moved (the report says what); 2: one could not be checked (network, GitHub's
rate limit).
--report FILE writes what moved as Markdown, for the "Upstream review" issue (empty when all are in step).
The weekly workflow .github/workflows/upstream.yml runs it; with GITHUB_TOKEN set it asks GitHub's API as that token.
Nothing is changed or published."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
EMULATOR = SUITE / "apps" / "shadps4" / "shadps4_manager" / "emulator.py"
ACQUIRE = SUITE / "apps" / "upscaler" / "upscaler" / "acquire.py"
PPSSPP = SUITE / "apps" / "ppsspp" / "ppsspp_manager" / "emulator.py"
PCSX2 = SUITE / "apps" / "pcsx2" / "pcsx2_manager" / "emulator.py"
RPCS3 = SUITE / "apps" / "rpcs3" / "rpcs3_manager" / "emulator.py"
MESH = SUITE / "apps" / "mesh" / "bc250-mesh-shaders.sh"
VITA3K = SUITE / "apps" / "vita3k" / "vita3k_manager" / "emulator.py"
XENIA = SUITE / "apps" / "xenia" / "xenia_manager" / "emulator.py"
ACE_PATCH = SUITE / "apps" / "ace" / "mesa" / "gfx1013-ace-queue.patch"
FFMPEG_BUILD = SUITE / "apps" / "consoles" / "native" / "ffmpeg" / "build.sh"
WEBCAM_FIRMWARE = SUITE / "apps" / "webcam" / "webcam" / "firmware.py"
QUICKFIX_SYSTEM = SUITE / "apps" / "quickfix" / "quickfix" / "system.py"
SPEEDTEST_TOOL = SUITE / "apps" / "check" / "development" / "tools" / "install-requirements.sh"
MESA_TAGS = ("https://gitlab.freedesktop.org/api/v4/projects/mesa%2Fmesa/repository/tags"
             "?search=%5Emesa-&order_by=version&per_page=100")
MESA_RAW = "https://gitlab.freedesktop.org/mesa/mesa/-/raw/{tag}/{path}"
MESA_RELEASE = re.compile(r"mesa-(\d+\.\d+\.\d+)")         # a release; "mesa-26.3.0-rc3" is a candidate
FFMPEG_REPO = "FFmpeg/FFmpeg"                 # its GitHub mirror: a release is tagged n<version> there too
FFMPEG_TAG = re.compile(r"refs/tags/n(\d+(?:\.\d+)+)")
LIBVA_REPO = "intel/libva"
FIRMWARE_RAW = re.compile(r"https://raw\.githubusercontent\.com/([^/]+/[^/]+)/([0-9a-f]{40})/(.+)")
SPEEDTEST_FORMULA = "https://raw.githubusercontent.com/teamookla/homebrew-speedtest/master/speedtest.rb"
DIRECTMESH_REPO = "lonewolf0622/bc250meshtaskwork"
DIRECTMESH_PREFIX = "directmesh-"
RELEASE_TAG = re.compile(r"v?\d+(\.\d+)+")      # after the prefix: a release's version, nothing more
HELIXSR_REPO = "lonewolf0622/HelixSR"
# How the release notes name the fallback: "use [HelixSR 1.8.1](...)", earlier "use HelixSR 1.4.3".
FALLBACK_RE = re.compile(r"use \[?HelixSR v?(\d+\.\d+\.\d+)")
API = "https://api.github.com/repos/{repo}"
PYPI = "https://pypi.org/pypi/{name}/json"
PORTAL_REQUIREMENTS = SUITE / "portal" / "requirements.txt"
CORE_PROJECT = SUITE / "core" / "pyproject.toml"
REQUIREMENT = re.compile(r"([A-Za-z0-9_.-]+)(.*)")          # as Nexus Dependencies' catalog test reads them
CAP = re.compile(r"\s*(<=?)\s*(\d+(?:\.\d+)*)\s*")          # the upper bound: "<51", "<=6.12"
PLAIN_RELEASE = re.compile(r"\d+(?:\.\d+)*")                 # no pre-release, no post or dev release
TIMEOUT = 30

Fetch = Callable[[str], bytes]


class CheckError(Exception):
    pass


def fetch(url: str) -> bytes:
    headers = {"User-Agent": "bc250-check-upstream"}
    github = "github" in url.split("/")[2]      # GitHub's API and raw files; Mesa's GitLab and FFmpeg's site as they are
    if github:
        headers["Accept"] = "application/vnd.github+json"
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise CheckError(f"{url}: {'GitHub' if github else 'the server'} answered {error.code}") from error
    except (urllib.error.URLError, OSError) as error:
        raise CheckError(f"{url}: {getattr(error, 'reason', error)}") from error


@dataclass
class Pin:
    """shadPS4: the constants of emulator.py, as plain strings. No pin: what Install takes, the newest nightly."""
    REPO: str
    VERSION: str                        # the nightly that version of the app was made with
    PUBLISHED: str


def _string_constants(path: Path, kinds: type | tuple[type, ...] = str) -> dict[str, str]:
    """A module's top-level string constants (or of *kinds*), without importing it (the apps import PyQt6 and core)."""
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, kinds)):
            values[node.targets[0].id] = node.value.value
    return values


def load_shadps4_pin(path: Path = EMULATOR) -> Pin:
    """emulator.py's constants for the check."""
    values = _string_constants(path)
    return Pin(**{name: values[name] for name in ("REPO", "VERSION", "PUBLISHED")})


SHAD_ASSET = re.compile(r"shadps4-linux-sdl-(.+)\.zip")


KYTY_EMULATOR = SUITE / "apps" / "kytyps5" / "kytyps5_manager" / "emulator.py"
KYTY_TAG = "KytyPS5-Native-{version}"                       # as emulator.py's TAG and ASSET, which follow VERSION
KYTY_ASSET = "KytyPS5-Native-{version}-Linux-x86_64.tar.gz"


@dataclass
class KytyPin:
    """KytyPS5-Native's pin: the constants of BC-250 KytyPS5 Manager's emulator.py."""
    REPO: str
    VERSION: str
    PUBLISHED: str
    SHA256: str

    @property
    def TAG(self) -> str:  # noqa: N802 (as the constant it stands for)
        return KYTY_TAG.format(version=self.VERSION)

    @property
    def ASSET(self) -> str:  # noqa: N802
        return KYTY_ASSET.format(version=self.VERSION)


def load_kytyps5_pin(path: Path = KYTY_EMULATOR) -> KytyPin:
    values = _string_constants(path)
    return KytyPin(**{name: values[name] for name in ("REPO", "VERSION", "PUBLISHED", "SHA256")})


@dataclass
class HelixPin:
    """What the BC-250 Upscaler Manager knows of HelixSR: the constants of acquire.py."""
    KNOWN_VERSION: str
    FALLBACK_VERSION: str
    SUPPORTED_MAJOR: int


def load_helixsr_pin(path: Path = ACQUIRE) -> HelixPin:
    values = _string_constants(path, (str, int))
    return HelixPin(values["KNOWN_VERSION"], values["FALLBACK_VERSION"], values["SUPPORTED_MAJOR"])


def _version(tag: str) -> tuple[int, ...]:
    parts = tag.lstrip("v.").split("-")[0].split(".")
    return tuple(int(p) for p in parts if p.isdigit())


def check_kytyps5(pin: KytyPin, get: Fetch = fetch) -> Report:
    report = Report(pin.TAG, name="KytyPS5-Native", short="KytyPS5-Native", newest="latest release")
    api = API.format(repo=pin.REPO)

    latest = json.loads(get(f"{api}/releases/latest"))
    report.latest = str(latest.get("tag_name", ""))
    published = str(latest.get("published_at", ""))[:10]
    if report.latest != pin.TAG and published > pin.PUBLISHED:
        asset = KYTY_ASSET.format(version=report.latest.removeprefix(KYTY_TAG.format(version="")))
        found = {a.get("name"): a for a in latest.get("assets", [])}.get(asset)
        if found is None:
            line = f"it has no {asset}: look at its assets before pinning it."
        else:
            digest = str(found.get("digest") or "")
            line = (f"for the pin: {asset}, {digest}" if digest.startswith("sha256:")
                    else f"{asset} is published without a SHA-256: check it before pinning it.")
        report.drift.append(f"{report.latest} is out ({published}): a new version of BC-250 KytyPS5 Manager pins it, "
                            f"after it is tried on the board; {line} {latest.get('html_url', '')}")
    else:
        report.fine.append(f"no release newer than {pin.TAG}")

    pinned = json.loads(get(f"{api}/releases/tags/{pin.TAG}"))
    assets = {a.get("name"): a for a in pinned.get("assets", [])}
    digest = str(assets.get(pin.ASSET, {}).get("digest") or "")
    if pin.ASSET not in assets:
        report.drift.append(f"{pin.TAG} has no {pin.ASSET} anymore.")
    elif digest != f"sha256:{pin.SHA256}":
        report.drift.append(f"{pin.TAG}'s {pin.ASSET} is published with {digest or 'no SHA-256'}, not the pinned "
                            f"sha256:{pin.SHA256}: the asset was replaced.")
    else:
        report.fine.append(f"{pin.TAG}'s {pin.ASSET} is still the pinned file")
    return report


@dataclass
class Report:
    pinned: str
    name: str
    short: str
    held: str = "pinned"                        # HelixSR: "known", the newest release the app was checked against
    newest: str = "latest stable"               # what *latest* is: the daily builds' "newest build", the branch heads
    latest: str = ""
    drift: list[str] = field(default_factory=list)
    fine: list[str] = field(default_factory=list)

    def text(self) -> str:
        head = (f"{self.name}: {self.held} {self.pinned}, {self.newest} {self.latest or 'unknown'}. "
                + ("In step." if not self.drift else f"{self.short} moved:"))
        return "\n".join([head] + [f"  - {line}" for line in self.drift] + [f"  ok {line}" for line in self.fine])


def check_shadps4(pin: Pin, get: Fetch = fetch) -> Report:
    report = Report(pin.VERSION, name="shadPS4", short="shadPS4", held="made with", newest="newest nightly")
    releases = json.loads(get(f"{API.format(repo=pin.REPO)}/releases?per_page=30"))
    nightly = next((r for r in releases if isinstance(r, dict) and r.get("prerelease")), None)
    if nightly is None:
        report.drift.append("GitHub has no shadPS4 nightly: Install in the BC-250 shadPS4 Manager fails.")
        return report
    report.latest = str(nightly.get("tag_name", ""))
    found = next((a for a in nightly.get("assets", []) if SHAD_ASSET.fullmatch(str(a.get("name", "")))), None)
    digest = str((found or {}).get("digest") or "")
    if found is None:
        report.drift.append(f"{report.latest} has no Linux SDL zip: Install in the BC-250 shadPS4 Manager fails.")
    elif not digest.startswith("sha256:"):
        report.drift.append(f"{report.latest}'s {found.get('name')} is published without a SHA-256: Install in the "
                            f"BC-250 shadPS4 Manager refuses it.")
    else:
        report.fine.append(f"{found.get('name')}, {digest}: what Install takes")
    published = str(nightly.get("published_at", ""))[:10]
    if published > pin.PUBLISHED:
        report.fine.append(f"newer than the nightly the app was made with ({pin.VERSION}, {pin.PUBLISHED}): "
                           f"look at what changed, {nightly.get('html_url', '')}")
    return report


def check_helixsr(pin: HelixPin, get: Fetch = fetch) -> Report:
    report = Report(f"v{pin.KNOWN_VERSION}", name="HelixSR", short="HelixSR", held="known")
    api = API.format(repo=HELIXSR_REPO)

    latest = json.loads(get(f"{api}/releases/latest"))
    report.latest = str(latest.get("tag_name", ""))
    version = report.latest.lstrip("v")
    if _version(report.latest)[:1] > (pin.SUPPORTED_MAJOR,):
        report.drift.append(f"{report.latest} is out ({str(latest.get('published_at', ''))[:10]}), a new major "
                            f"version: the BC-250 Upscaler Manager stays on {pin.SUPPORTED_MAJOR}.x (SUPPORTED_MAJOR) and does "
                            f"not offer it. Look at what changed (setup options, the files in the zip, helixsr.ini), "
                            f"move the app to it and try it on the board. {latest.get('html_url', '')}")
    elif _version(report.latest) > _version(pin.KNOWN_VERSION):
        zips = [str(a.get("name")) for a in latest.get("assets", []) if str(a.get("name", "")).endswith(".zip")]
        zip_line = (f"its HelixSR-{version}.zip is there" if f"HelixSR-{version}.zip" in zips
                    else f"it has no HelixSR-{version}.zip (zips: {', '.join(zips) or 'none'}): the app needs one")
        report.drift.append(f"{report.latest} is out ({str(latest.get('published_at', ''))[:10]}): the HelixSR "
                            f"Manager already offers it; {zip_line}. Look at what changed (setup options, the files "
                            f"in the zip, helixsr.ini), try it on the board, then set KNOWN_VERSION to {version}. "
                            f"{latest.get('html_url', '')}")
    else:
        report.fine.append(f"no stable release newer than {pin.KNOWN_VERSION}")

    named = FALLBACK_RE.search(str(latest.get("body") or ""))
    if named is None:
        report.fine.append(f"{report.latest}'s notes name no fallback")
    elif named.group(1) != pin.FALLBACK_VERSION:
        report.drift.append(f"{report.latest}'s notes name HelixSR {named.group(1)} as the fallback, the app offers "
                            f"{pin.FALLBACK_VERSION} (FALLBACK_VERSION).")
    else:
        report.fine.append(f"{report.latest}'s notes name the app's fallback, {pin.FALLBACK_VERSION}")

    try:
        fallback = json.loads(get(f"{api}/releases/tags/v{pin.FALLBACK_VERSION}"))
    except CheckError as error:
        if ": GitHub answered 404" not in str(error):
            raise
        report.drift.append(f"the fallback v{pin.FALLBACK_VERSION} is gone from GitHub.")
    else:
        if not any(str(a.get("name", "")).endswith(".zip") for a in fallback.get("assets", [])):
            report.drift.append(f"the fallback v{pin.FALLBACK_VERSION} has no zip anymore.")
        else:
            report.fine.append(f"the fallback v{pin.FALLBACK_VERSION} still has its zip")
    return report


@dataclass
class Release:
    """A pinned release that only a newer one can move: what an app brings, read from its files."""
    name: str                                   # "PPSSPP"
    app: str                                    # "the BC-250 PPSSPP Manager"
    repo: str                                   # where its releases are
    pinned: str                                 # "1.20.4", "v1.3.1"
    where: str                                  # the constant to move: "VERSION in apps/ppsspp/.../emulator.py"
    prefix: str = ""                            # DirectMesh: only the tags that start with it, newest by number


def load_release(name: str) -> Release:
    if name == "directmesh":
        found = re.search(r"^DIRECTMESH=(\S+)$", MESH.read_text(encoding="utf-8"), re.MULTILINE)
        if found is None:
            raise ValueError(f"no DIRECTMESH= line in {MESH.relative_to(SUITE)}")
        return Release("DirectMesh", "Mesh Shaders", DIRECTMESH_REPO, found.group(1),
                       f"DIRECTMESH in {MESH.relative_to(SUITE)}", DIRECTMESH_PREFIX)
    path, constant, app = {"ppsspp": (PPSSPP, "VERSION", "the BC-250 PPSSPP Manager"),
                           "pcsx2": (PCSX2, "VERSION", "the BC-250 PCSX2 Manager (its stable channel)"),
                           "rpcs3": (RPCS3, "LANDMARK", "the BC-250 RPCS3 Manager")}[name]
    values = _string_constants(path)
    title = {"ppsspp": "PPSSPP", "pcsx2": "PCSX2", "rpcs3": "RPCS3"}[name]
    return Release(title, app, values["REPO"], values[constant], f"{constant} in {path.relative_to(SUITE)}")


def check_release(pin: Release, get: Fetch = fetch) -> Report:
    report = Report(pin.pinned, name=pin.name, short=pin.name)
    api = API.format(repo=pin.repo)
    if pin.prefix:
        releases = json.loads(get(f"{api}/releases?per_page=100"))
        # Only a version after the prefix ("directmesh-v1.3.1"), as the app's updates.py reads it: a tag with more
        # after it is a development candidate ("directmesh-v131-auto-rdna1-975ec91", DirectMesh v1.3.1 plus work in
        # progress, 24-10-2026; owner, 05-11-2026: the app stays on the release), never a newer release.
        candidates = [r for r in releases if not r.get("draft") and not r.get("prerelease")
                      and str(r.get("tag_name", "")).startswith(pin.prefix)
                      and RELEASE_TAG.fullmatch(str(r["tag_name"])[len(pin.prefix):])]
        latest = max(candidates, key=lambda r: _version(str(r["tag_name"])[len(pin.prefix):]), default={})
        tag = str(latest.get("tag_name", ""))[len(pin.prefix):]
    else:
        latest = json.loads(get(f"{api}/releases/latest"))
        tag = str(latest.get("tag_name", ""))
    report.latest = tag
    if tag and _version(tag) > _version(pin.pinned):
        report.drift.append(f"{tag} is out ({str(latest.get('published_at', ''))[:10]}): a new version of {pin.app} "
                            f"brings it, after it is tried on the board ({pin.where}). {latest.get('html_url', '')}")
    else:
        report.fine.append(f"no stable release newer than {pin.pinned}")
    return report


@dataclass
class Build:
    """The build a daily-built emulator's manager brings (Vita3K, Xenia), read from its emulator.py."""
    name: str                                   # "Vita3K"
    app: str                                    # "the BC-250 Vita3K Manager"
    repo: str                                   # where its builds are released
    build: str                                  # the tag: "4186", "e6cd2e4"
    asset: str
    sha256: str
    published: str = ""                         # Xenia: tags are commits, so a later build is one published later
    where: str = ""


def load_build(name: str) -> Build:
    path = {"vita3k": VITA3K, "xenia": XENIA}[name]
    values = _string_constants(path, (str, int))
    where = f"BUILD, SHA256 in {path.relative_to(SUITE)}"
    if name == "vita3k":
        return Build("Vita3K", "the BC-250 Vita3K Manager", values["BUILDS"], str(values["BUILD"]), values["ASSET"],
                     values["SHA256"], where=where)
    return Build("Xenia", "the BC-250 Xenia Manager", values["REPO"], values["BUILD"], values["ASSET"], values["SHA256"],
                 values["PUBLISHED"], where + " (and PUBLISHED)")


def _newer_build(pin: Build, tag: str, published: str) -> bool:
    if pin.published:
        return bool(tag) and tag != pin.build and published > pin.published     # ISO 8601 in UTC: compared as text
    return tag.isdigit() and int(tag) > int(pin.build)


def check_build(pin: Build, get: Fetch = fetch) -> Report:
    report = Report(pin.build, name=pin.name, short=pin.name, held="brings build", newest="newest build")
    api = API.format(repo=pin.repo)

    latest = json.loads(get(f"{api}/releases/latest"))
    tag, published = str(latest.get("tag_name", "")), str(latest.get("published_at", ""))
    report.latest = tag
    if _newer_build(pin, tag, published):
        behind = f", {int(tag) - int(pin.build)} builds later" if not pin.published else ""
        report.drift.append(f"build {tag} is out ({published[:10]}{behind}): a new version of {pin.app} could bring "
                            f"it, after it is tried on the board ({pin.where}); the app already tells its users. "
                            f"{latest.get('html_url', '')}")
    else:
        report.fine.append(f"no build newer than {pin.build}")

    try:
        pinned = json.loads(get(f"{api}/releases/tags/{pin.build}"))
    except CheckError as error:
        if ": GitHub answered 404" not in str(error):
            raise
        report.drift.append(f"build {pin.build} is gone from GitHub: {pin.app} cannot download it anymore.")
        return report
    assets = {a.get("name"): a for a in pinned.get("assets", [])}
    digest = str(assets.get(pin.asset, {}).get("digest") or "")
    if pin.asset not in assets:
        report.drift.append(f"build {pin.build} has no {pin.asset} anymore: {pin.app} cannot download it.")
    elif not digest:
        report.fine.append(f"build {pin.build}'s {pin.asset} is there, published without a SHA-256 (the app checks "
                           f"its own)")
    elif digest != f"sha256:{pin.sha256}":
        report.drift.append(f"build {pin.build}'s {pin.asset} is published with {digest}, not the pinned "
                            f"sha256:{pin.sha256}: the asset was replaced.")
    else:
        report.fine.append(f"build {pin.build}'s {pin.asset} is still the pinned file")
    return report


def shell_value(path: Path, name: str) -> str:
    """A shell script's NAME=value, or the default of NAME="${NAME:-value}"."""
    text = path.read_text(encoding="utf-8")
    found = re.search(rf'^{name}="?(?:\$\{{{name}:-)?([^"\s}}]+)', text, re.MULTILINE)
    if not found:
        raise ValueError(f"{path.relative_to(SUITE)} sets no {name}")
    return found.group(1)


Applies = Callable[[str, dict[str, bytes]], bool]


def patch_applies(patch: str, files: dict[str, bytes]) -> bool:
    """Whether *patch* applies with patch -p1 to *files* (path in the tree: its content), as the app's build checks it
    first; only the files the patch touches are needed."""
    with tempfile.TemporaryDirectory(prefix="bc250-check-upstream-") as tree:
        for path, content in files.items():
            target = Path(tree, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        try:
            result = subprocess.run(["patch", "-p1", "--dry-run", "--batch"], input=patch, text=True, cwd=tree,
                                    capture_output=True)
        except OSError as error:
            raise CheckError(f"patch could not run: {error}") from error
    return result.returncode == 0


def check_mesa(mesh: str, ace_patch: str, get: Fetch = fetch, applies: Applies = patch_applies) -> Report:
    """BC-250 Mesh Shaders builds RADV from one Mesa release (MESA_VER), with DirectMesh's patch and the suite's for
    it; BC-250 ACE Queues builds it from the system's Mesa with one patch. The newest Mesa release: newer than
    Mesh Shaders' means a new version of it; ACE Queues' patch must apply to it, as the system moves to it."""
    report = Report(mesh, name="Mesa (BC-250 Mesh Shaders, BC-250 ACE Queues)", short="Mesa",
                    held="Mesh Shaders builds", newest="newest release")
    tags = json.loads(get(MESA_TAGS))
    releases = [m.group(1) for m in (MESA_RELEASE.fullmatch(str(t.get("name", ""))) for t in tags) if m]
    latest = max(releases, key=_version, default="")
    report.latest = latest
    if not latest:
        raise CheckError("Mesa's tags name no release")
    if _version(latest) > _version(mesh):
        report.drift.append(f"Mesa {latest} is out: a new version of BC-250 Mesh Shaders could build it, with "
                            f"DirectMesh's patch for {latest} and the suite's patch moved to it (MESA_VER in "
                            f"apps/mesh/bc250-mesh-shaders.sh, the patches in apps/mesh/mesa/), after it is tried on "
                            f"the board. https://docs.mesa3d.org/relnotes/{latest}.html")
    else:
        report.fine.append(f"no Mesa release newer than {mesh}")
    paths = re.findall(r"^\+\+\+ b/(\S+)", ace_patch, re.MULTILINE)
    files = {path: get(MESA_RAW.format(tag=f"mesa-{latest}", path=path)) for path in paths}
    if applies(ace_patch, files):
        report.fine.append(f"BC-250 ACE Queues' patch applies to Mesa {latest}")
    else:
        report.drift.append(f"BC-250 ACE Queues' patch (apps/ace/mesa/gfx1013-ace-queue.patch) does not apply to Mesa "
                            f"{latest}: once Bazzite ships it, the app cannot build for it. A new version of the app "
                            f"moves the patch to it.")
    return report


def check_ffmpeg(ffmpeg: str, libva: str, get: Fetch = fetch) -> Report:
    """BC-250 PS Remote Play builds FFmpeg from one release (FFMPEG_VERSION, its tarball's SHA-256 and signature
    checked) and takes libva's headers from one release where the system has none (LIBVA_VERSION). A newer FFmpeg on
    the pinned branch (7.1.x) is its fixes, a newer branch a bigger move; a newer libva only its headers."""
    report = Report(f"FFmpeg {ffmpeg}, libva {libva}", name="FFmpeg and libva (PS Remote Play)",
                    short="FFmpeg or libva", held="builds", newest="newest")
    refs = json.loads(get(f"{API.format(repo=FFMPEG_REPO)}/git/matching-refs/tags/n"))
    versions = {m.group(1) for m in (FFMPEG_TAG.fullmatch(str(r.get("ref", ""))) for r in refs) if m}
    if not versions:
        raise CheckError(f"{FFMPEG_REPO} has no release tag")
    branch = ffmpeg.split(".")[:2]
    newest = max(versions, key=_version)
    on_branch = max((v for v in versions if v.split(".")[:2] == branch), key=_version, default=ffmpeg)
    latest_libva = str(json.loads(get(f"{API.format(repo=LIBVA_REPO)}/releases/latest")).get("tag_name", ""))
    report.latest = f"FFmpeg {newest} ({'.'.join(branch)}.x: {on_branch}), libva {latest_libva or 'unknown'}"
    where = "apps/consoles/native/ffmpeg/build.sh"
    if _version(on_branch) > _version(ffmpeg):
        report.drift.append(f"FFmpeg {on_branch} is out, on the pinned {'.'.join(branch)} branch: a new version of "
                            f"PS Remote Play could build it (FFMPEG_VERSION, FFMPEG_SHA256 in {where}), after the "
                            f"stream is tried on the board. https://ffmpeg.org/download.html")
    if _version(newest)[:2] > _version(ffmpeg)[:2]:
        report.drift.append(f"FFmpeg {newest} is a newer branch than {'.'.join(branch)}: moving PS Remote Play to it "
                            f"needs a look at the decoder calls its native core makes, and a try on the board.")
    if not report.drift:
        report.fine.append(f"no FFmpeg release newer than {ffmpeg}")
    if latest_libva and _version(latest_libva) > _version(libva):
        report.drift.append(f"libva {latest_libva} is out: PS Remote Play takes its headers from libva's sources "
                            f"where the system has none (LIBVA_VERSION, LIBVA_SHA256 in {where}); the libraries stay "
                            f"the system's. https://github.com/{LIBVA_REPO}/releases/tag/{latest_libva}")
    else:
        report.fine.append(f"no libva release newer than {libva}")
    return report


@dataclass
class Firmware:
    """One firmware file BC-250 Webcam Manager downloads, pinned at a commit of a GitHub repository (firmware.PINNED)."""
    model: str
    repo: str
    commit: str
    path: str
    sha256: str


def load_firmware(path: Path = WEBCAM_FIRMWARE) -> list[Firmware]:
    """firmware.py's PINNED, read without importing the app: each Pinned(url=..., sha256=...)."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Dict) and all(isinstance(v, ast.Call) for v in node.values)):
            continue
        for key, call in zip(node.keys, node.values):
            values = {k.arg: k.value.value for k in call.keywords if isinstance(k.value, ast.Constant)}
            where = FIRMWARE_RAW.fullmatch(str(values.get("url", "")))
            if isinstance(key, ast.Constant) and where and "sha256" in values:
                found.append(Firmware(str(key.value), where.group(1), where.group(2), where.group(3),
                                      str(values["sha256"])))
    if not found:
        raise ValueError(f"{path.relative_to(SUITE)} pins no firmware")
    return found


def check_webcam(pins: list[Firmware], get: Fetch = fetch) -> Report:
    """Each pinned firmware file: still there at the pinned commit with its SHA-256, and the same on the repository's
    default branch (a changed or removed file there means a new version of the app could follow it)."""
    report = Report(", ".join(f"{p.model} {p.commit[:7]}" for p in pins), name="BC-250 Webcam Manager's firmware",
                    short="The firmware", newest="default branch")
    moved = []
    for pin in pins:
        raw = f"https://raw.githubusercontent.com/{pin.repo}/{{ref}}/{pin.path}"
        try:
            pinned = hashlib.sha256(get(raw.format(ref=pin.commit))).hexdigest()
        except CheckError as error:
            if ": GitHub answered 404" not in str(error):
                raise
            report.drift.append(f"{pin.model}'s {pin.path} is gone from {pin.repo} at {pin.commit[:7]}: BC-250 Webcam Manager "
                                f"cannot download it anymore.")
            continue
        if pinned != pin.sha256:
            report.drift.append(f"{pin.model}'s {pin.path} at {pin.commit[:7]} is not the pinned file (SHA-256 "
                                f"{pinned[:12]}…): every download of it fails the check.")
        else:
            report.fine.append(f"{pin.model}'s file at {pin.commit[:7]} is the pinned one")
        try:
            head = hashlib.sha256(get(raw.format(ref="HEAD"))).hexdigest()
        except CheckError as error:
            if ": GitHub answered 404" not in str(error):
                raise
            moved.append(pin.model)
            report.drift.append(f"{pin.model}'s {pin.path} is gone from {pin.repo}'s default branch (the app still "
                                f"downloads it at {pin.commit[:7]}): see what replaced it. https://github.com/{pin.repo}")
            continue
        if head != pin.sha256:
            moved.append(pin.model)
            report.drift.append(f"{pin.model}'s {pin.path} changed on {pin.repo}'s default branch: a new version of "
                                f"BC-250 Webcam Manager could pin it (PINNED in apps/webcam/webcam/firmware.py), after it is tried "
                                f"with the camera. https://github.com/{pin.repo}/commits/HEAD/{pin.path}")
        else:
            report.fine.append(f"{pin.model}'s file is the same on the default branch")
    report.latest = f"changed for {', '.join(moved)}" if moved else "the same files"
    return report


def check_speedtest(version: str, get: Fetch = fetch) -> Report:
    """BC-250 Board Test's development tool installs one release of Ookla's speedtest CLI (SPEEDTEST_VERSION); the
    test itself runs whichever is installed. Ookla publishes no API: its Homebrew formula names the current one."""
    report = Report(version, name="Ookla's speedtest CLI (BC-250 Board Test)", short="speedtest", held="installs",
                    newest="current")
    formula = get(SPEEDTEST_FORMULA).decode("utf-8", "replace")
    found = re.search(r'^\s*version "([^"]+)"', formula, re.MULTILINE)
    if not found:
        raise CheckError(f"{SPEEDTEST_FORMULA} names no version")
    report.latest = found.group(1)
    if _version(report.latest) > _version(version):
        report.drift.append(f"speedtest {report.latest} is out: the development tool could install it "
                            f"(SPEEDTEST_VERSION in apps/check/development/tools/install-requirements.sh), after test "
                            f"44 is run with it on the board. https://www.speedtest.net/apps/cli")
    else:
        report.fine.append(f"no release newer than {version}")
    return report


def check_vrm(values: dict[str, str], get: Fetch = fetch) -> Report:
    repo, pinned, commit = values["VRM_REPO"], values["VRM_TAG"], values["VRM_COMMIT"]
    report = Report(pinned, name="bc250_vrm module", short="bc250-vrm-dkms", newest="newest tag")
    tags = {str(t.get("name", "")): str(t.get("commit", {}).get("sha", ""))
            for t in json.loads(get(f"{API.format(repo=repo)}/tags?per_page=100"))}
    versions = [name for name in tags if RELEASE_TAG.fullmatch(name)]
    report.latest = max(versions, key=_version, default="")
    if report.latest and _version(report.latest) > _version(pinned):
        report.drift.append(f"{report.latest} is out: a new version of BC-250 Quickfix could bring it, after its "
                            f"changes are read and it is tried on the board (VRM_TAG, VRM_COMMIT and VRM_SHA256 in "
                            f"{QUICKFIX_SYSTEM.relative_to(SUITE)}, the files in quickfix/vrm). "
                            f"https://github.com/{repo}/compare/{pinned}...{report.latest}")
    else:
        report.fine.append(f"no tag newer than {pinned}")
    if pinned not in tags:
        report.drift.append(f"the tag {pinned} is gone from {repo}")
    elif tags[pinned] != commit:
        report.drift.append(f"the tag {pinned} is commit {tags[pinned][:12]} now, not the pinned {commit[:12]}")
    else:
        report.fine.append(f"{pinned} is still commit {commit[:12]}")
    return report


@dataclass
class Requirement:
    """One requirement line: who has it, the package, its specifier as written and the file it is in."""
    owner: str                                  # the app's key, "portal" or "core"
    name: str
    specifier: str
    path: Path

    @property
    def written(self) -> str:
        return self.name + self.specifier


def normalized(name: str) -> str:
    """A package's name as PyPI compares them: PyQt6-Charts is pyqt6_charts."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _requirement_lines(path: Path, owner: str) -> list[Requirement]:
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        match = REQUIREMENT.fullmatch(text)
        if not match:
            raise CheckError(f"{path}: cannot read the requirement {text}")
        found.append(Requirement(owner, match[1], match[2], path))
    return found


def requirements(suite: Path = SUITE) -> list[Requirement]:
    """What the portal, core and every app require of PyPI, read from their files."""
    found = _requirement_lines(suite / PORTAL_REQUIREMENTS.relative_to(SUITE), "portal")
    core = suite / CORE_PROJECT.relative_to(SUITE)
    for text in tomllib.loads(core.read_text(encoding="utf-8"))["project"].get("dependencies", []):
        match = REQUIREMENT.fullmatch(text)
        if not match:
            raise CheckError(f"{core}: cannot read the requirement {text}")
        found.append(Requirement("core", match[1], match[2], core))
    for app in sorted((suite / "apps").iterdir()):
        if (app / "requirements.txt").is_file():
            found += _requirement_lines(app / "requirements.txt", app.name)
    return found


def cap(specifier: str) -> tuple[str, str] | None:
    """A specifier's upper bound, as ("<", "51"); None when it has none."""
    for part in specifier.split(","):
        match = CAP.fullmatch(part)
        if match:
            return match[1], match[2]
    return None


def _padded(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)), b + (0,) * (width - len(b))


def above_cap(version: str, specifier: str) -> bool:
    """Whether *version* is left out by the specifier's upper bound: 51.0.1 by "<51", 6.12.1 by "<=6.12"."""
    bound = cap(specifier)
    if bound is None:
        return False
    have, limit = _padded(_version(version), _version(bound[1]))
    return have >= limit if bound[0] == "<" else have > limit


def pypi_latest(name: str, get: Fetch = fetch) -> str:
    """PyPI's latest release of a package: the highest plain version with a file that is not yanked."""
    data = json.loads(get(PYPI.format(name=name)))
    releases = [version for version, files in (data.get("releases") or {}).items()
                if PLAIN_RELEASE.fullmatch(version) and any(not f.get("yanked") for f in files)]
    if not releases:
        raise CheckError(f"PyPI has no release of {name}")
    return max(releases, key=_version)


def app_names(suite: Path = SUITE) -> dict[str, str]:
    """An owner's name as the portal shows it."""
    manifest = tomllib.loads((suite / "portal" / "apps.toml").read_text(encoding="utf-8"))["apps"]
    return {"portal": "the portal", "core": "core"} | {key: entry["name"] for key, entry in manifest.items()}


def check_pypi(found: list[Requirement], names: dict[str, str], get: Fetch = fetch) -> list[Report]:
    """Each package the suite requires against PyPI's latest release: one report per package."""
    packages: dict[str, list[Requirement]] = {}
    for requirement in found:
        packages.setdefault(normalized(requirement.name), []).append(requirement)
    reports = []
    for group in packages.values():
        name = group[0].name
        caps = sorted({bound[1] for r in group if (bound := cap(r.specifier))}, key=_version)
        report = Report(caps[0] if caps else "nothing", name=f"{name} on PyPI", short=name, held="capped below",
                        newest="latest release")
        report.latest = pypi_latest(name, get)
        left_out = [r for r in group if above_cap(report.latest, r.specifier)]
        if left_out:
            apps = ", ".join(f"{names.get(r.owner, r.owner)} {r.specifier}" for r in left_out)
            report.drift.append(f"{name} {report.latest} is out, above the cap of {apps}. A new version of those apps "
                                f"could take it, after they are tried with it on the board: "
                                f"python3 tools/move_requirement.py {name} raises the caps. "
                                f"https://pypi.org/project/{name}/{report.latest}/")
        else:
            report.fine.append(f"every requirement of {name} accepts {report.latest}")
        reports.append(report)
    return reports


CHECKS = {"shadps4": ("shadPS4", lambda: check_shadps4(load_shadps4_pin())),
          "kytyps5": ("KytyPS5-Native", lambda: check_kytyps5(load_kytyps5_pin())),
          "helixsr": ("HelixSR", lambda: check_helixsr(load_helixsr_pin())),
          "ppsspp": ("PPSSPP", lambda: check_release(load_release("ppsspp"))),
          "pcsx2": ("PCSX2", lambda: check_release(load_release("pcsx2"))),
          "rpcs3": ("RPCS3", lambda: check_release(load_release("rpcs3"))),
          "directmesh": ("DirectMesh", lambda: check_release(load_release("directmesh"))),
          "vita3k": ("Vita3K", lambda: check_build(load_build("vita3k"))),
          "xenia": ("Xenia", lambda: check_build(load_build("xenia"))),
          "mesa": ("Mesa", lambda: check_mesa(shell_value(MESH, "MESA_VER"),
                                              ACE_PATCH.read_text(encoding="utf-8"))),
          "ffmpeg": ("FFmpeg and libva", lambda: check_ffmpeg(shell_value(FFMPEG_BUILD, "FFMPEG_VERSION"),
                                                             shell_value(FFMPEG_BUILD, "LIBVA_VERSION"))),
          "webcam": ("BC-250 Webcam Manager's firmware", lambda: check_webcam(load_firmware())),
          "speedtest": ("speedtest CLI", lambda: check_speedtest(shell_value(SPEEDTEST_TOOL, "SPEEDTEST_VERSION"))),
          "vrm": ("bc250_vrm module", lambda: check_vrm(_string_constants(QUICKFIX_SYSTEM))),
          "pypi": ("Python packages on PyPI", lambda: check_pypi(requirements(), app_names()))}


def markdown(reports: list[Report], failed: list[str]) -> str:
    """The issue's body: each upstream that moved with what to do, and those that could not be checked."""
    parts = [f"### {report.name}\n\n{report.held.capitalize()} {report.pinned}, {report.newest} "
             f"{report.latest or 'unknown'}.\n\n" + "\n".join(f"- {line}" for line in report.drift)
             for report in reports if report.drift]
    if parts and failed:
        parts.append("Not checked this week: " + "; ".join(failed))
    if parts:
        parts.insert(0, "The weekly upstream check (tools/check_upstream.py) found upstreams that moved since the "
                        "repository last followed them. Close this issue once they are handled; next week opens a "
                        "new one when something moved again.")
    return "\n\n".join(parts) + ("\n" if parts else "")


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or [])
    report_file = None
    if "--report" in argv:
        at = argv.index("--report")
        if at + 1 >= len(argv):
            print("--report needs a file", file=sys.stderr)
            return 2
        report_file = Path(argv[at + 1])
        del argv[at:at + 2]
    names = argv or list(CHECKS)
    unknown = [n for n in names if n not in CHECKS]
    if unknown:
        print(f"Unknown: {', '.join(unknown)}; known: {', '.join(CHECKS)}", file=sys.stderr)
        return 2
    code = 0
    reports, failed = [], []
    for name in names:
        title, run = CHECKS[name]
        try:
            result = run()
        except (CheckError, ValueError) as error:
            print(f"{title} could not be checked: {error}", file=sys.stderr)
            failed.append(f"{title} ({error})")
            code = 2
            continue
        for report in result if isinstance(result, list) else [result]:     # PyPI: one report per package
            reports.append(report)
            text = report.text()
            print(text)
            summary = os.environ.get("GITHUB_STEP_SUMMARY")
            if summary:
                with open(summary, "a", encoding="utf-8") as out:
                    out.write("```\n" + text + "\n```\n")
            if report.drift and code == 0:
                code = 1
    if report_file is not None:
        report_file.write_text(markdown(reports, failed), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
