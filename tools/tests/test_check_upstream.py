# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/check_upstream.py on a fake GitHub, no network: shadPS4's pin, read from emulator.py (in step, a newer
release, a replaced zip); HelixSR against what acquire.py knows (a newer release, another fallback in the notes, a
fallback without its zip); the pins of PPSSPP, PCSX2, RPCS3 and DirectMesh against a newer release; the builds of
Vita3K and Xenia (a later build, a replaced or vanished AppImage); the USB Wi-Fi driver's pinned commits (branches past
them, the mirror); the exit codes and the report for the Upstream review issue."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_upstream  # noqa: E402

PIN = check_upstream.load_shadps4_pin()
SHAD_API = check_upstream.API.format(repo=PIN.REPO)
HELIX = check_upstream.load_helixsr_pin()
HELIX_API = check_upstream.API.format(repo=check_upstream.HELIXSR_REPO)


# --- shadPS4 ----------------------------------------------------------------------------------------------------

def shad_github(nightly: str | None = PIN.VERSION, published: str = PIN.PUBLISHED,
                digest: str | None = "sha256:" + "ab" * 32, asset: bool = True):
    """GitHub's release list: the nightly (a pre-release) before a stable release, as shadPS4 has them."""
    releases = [{"tag_name": "v.0.21.0", "prerelease": False, "published_at": "2026-10-30T13:38:45Z",
                 "assets": [{"name": "shadps4-linux-sdl-0.21.0.zip", "digest": "sha256:" + "cd" * 32}]}]
    if nightly is not None:
        assets = [{"name": f"shadps4-win64-sdl-{nightly}.zip", "digest": "sha256:" + "cd" * 32}]
        if asset:
            assets.append({"name": f"shadps4-linux-sdl-{nightly}.zip", "digest": digest})
        releases.insert(0, {"tag_name": f"Pre-release-shadPS4-{nightly}", "prerelease": True,
                            "published_at": f"{published}T15:39:01Z", "assets": assets,
                            "html_url": f"https://github.com/{PIN.REPO}/releases/tag/Pre-release-shadPS4-{nightly}"})
    answers = {f"{SHAD_API}/releases?per_page=30": releases}
    return lambda url: json.dumps(answers[url]).encode()


def test_the_shadps4_constants_are_read_from_emulator_py():
    assert PIN.REPO == "shadps4-emu/shadPS4" and PIN.VERSION.startswith(PIN.PUBLISHED)


def test_shadps4_in_step():
    """The newest nightly has its Linux zip with a SHA-256: Install can take it (owner, 28-11-2026: nightlies)."""
    report = check_upstream.check_shadps4(PIN, shad_github())
    assert report.drift == [] and len(report.fine) == 1 and "what Install takes" in report.fine[0]
    assert report.text().startswith(f"shadPS4: made with {PIN.VERSION}, newest nightly Pre-release-shadPS4-"
                                    f"{PIN.VERSION}. In step.")


def test_a_newer_nightly_is_no_drift():
    report = check_upstream.check_shadps4(PIN, shad_github("2099-01-02-abcdef0", "2099-01-02"))
    assert report.drift == [] and "look at what changed" in report.fine[1]


def test_a_nightly_install_cannot_take_is_drift():
    for answer, words in ((shad_github(None), "no shadPS4 nightly"), (shad_github(asset=False), "no Linux SDL zip"),
                          (shad_github(digest=None), "without a SHA-256")):
        report = check_upstream.check_shadps4(PIN, answer)
        assert len(report.drift) == 1 and words in report.drift[0] and "shadPS4 moved:" in report.text()


# --- KytyPS5-Native -----------------------------------------------------------------------------------------------

KYTY = check_upstream.load_kytyps5_pin()
KYTY_API = check_upstream.API.format(repo=KYTY.REPO)


def kyty_github(latest: str = KYTY.TAG, published: str = KYTY.PUBLISHED, digest: str = f"sha256:{KYTY.SHA256}",
                new_digest: str | None = "sha256:" + "ab" * 32):
    version = latest.removeprefix("KytyPS5-Native-")
    answers = {
        f"{KYTY_API}/releases/latest": {
            "tag_name": latest, "published_at": f"{published}T08:51:18Z",
            "html_url": f"https://github.com/{KYTY.REPO}/releases/tag/{latest}",
            "assets": [{"name": f"KytyPS5-Native-{version}-Linux-x86_64.tar.gz", "digest": new_digest},
                       {"name": f"KytyPS5-Native-{version}-Decky.zip", "digest": "sha256:" + "cd" * 32}]},
        f"{KYTY_API}/releases/tags/{KYTY.TAG}": {"assets": [{"name": KYTY.ASSET, "digest": digest}]},
    }
    return lambda url: json.dumps(answers[url]).encode()


def test_the_kytyps5_pin_is_read_from_emulator_py_and_matches_it():
    assert KYTY.REPO == "superkeka/KytyPS5-Native" and len(KYTY.SHA256) == 64
    source = check_upstream.KYTY_EMULATOR.read_text(encoding="utf-8")
    assert 'TAG = f"KytyPS5-Native-{VERSION}"' in source and 'ASSET = f"{TAG}-Linux-x86_64.tar.gz"' in source
    assert KYTY.TAG == f"KytyPS5-Native-{KYTY.VERSION}" and KYTY.ASSET == f"{KYTY.TAG}-Linux-x86_64.tar.gz"


def test_kytyps5_in_step():
    report = check_upstream.check_kytyps5(KYTY, kyty_github())
    assert report.drift == [] and len(report.fine) == 2
    assert report.text().startswith(f"KytyPS5-Native: pinned {KYTY.TAG}, latest release {KYTY.TAG}. In step.")
    older = check_upstream.check_kytyps5(KYTY, kyty_github("KytyPS5-Native-2026-11-18-a5e09ee", "2026-11-18"))
    assert older.drift == []                                    # another tag, published earlier: not newer


def test_a_newer_kytyps5_gives_what_the_pin_needs():
    latest = "KytyPS5-Native-2099-01-02-abcdef0"
    report = check_upstream.check_kytyps5(KYTY, kyty_github(latest, "2099-01-02"))
    assert len(report.drift) == 1 and report.drift[0].startswith(f"{latest} is out (2099-01-02)")
    assert f"for the pin: {latest}-Linux-x86_64.tar.gz, sha256:{'ab' * 32}" in report.drift[0]
    report = check_upstream.check_kytyps5(KYTY, kyty_github(latest, "2099-01-02", new_digest=None))
    assert "published without a SHA-256" in report.drift[0]


def test_the_pinned_kytyps5_archive_replaced():
    report = check_upstream.check_kytyps5(KYTY, kyty_github(digest="sha256:" + "ef" * 32))
    assert len(report.drift) == 1 and "the asset was replaced" in report.drift[0]


def test_exit_codes(monkeypatch, capsys, tmp_path):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    real = check_upstream.check_shadps4
    monkeypatch.setattr(check_upstream, "check_shadps4", lambda pin: real(pin, shad_github()))
    assert check_upstream.main(["shadps4"]) == 0 and "In step." in summary.read_text()
    monkeypatch.setattr(check_upstream, "check_shadps4", lambda pin: real(pin, shad_github(None)))
    assert check_upstream.main(["shadps4"]) == 1

    def offline(pin):
        raise check_upstream.CheckError("https://api.github.com/...: GitHub answered 403")
    monkeypatch.setattr(check_upstream, "check_shadps4", offline)
    assert check_upstream.main(["shadps4"]) == 2 and "could not be checked" in capsys.readouterr().err
    assert check_upstream.main(["nothing"]) == 2 and "Unknown: nothing" in capsys.readouterr().err


# --- HelixSR ----------------------------------------------------------------------------------------------------

def helix_github(latest: str = f"v{HELIX.KNOWN_VERSION}", body: str | None = None, fallback_zip: bool = True,
                 fallback_gone: bool = False):
    version = latest.lstrip("v")
    body = (f"If {version} does not work for you, use [HelixSR {HELIX.FALLBACK_VERSION}]"
            f"(https://github.com/lonewolf0622/HelixSR/releases/tag/v{HELIX.FALLBACK_VERSION})."
            if body is None else body)
    answers = {
        f"{HELIX_API}/releases/latest": {"tag_name": latest, "published_at": "2026-10-15T10:06:18Z", "body": body,
                                          "html_url": f"https://github.com/lonewolf0622/HelixSR/releases/tag/{latest}",
                                          "assets": [{"name": "HelixSR-Scaler-1.0.3.zip"},
                                                     {"name": f"HelixSR-{version}.zip"}]},
        f"{HELIX_API}/releases/tags/v{HELIX.FALLBACK_VERSION}": {
            "assets": [{"name": f"HelixSR-{HELIX.FALLBACK_VERSION}.zip"}] if fallback_zip else []},
    }

    def get(url: str) -> bytes:
        if fallback_gone and url.endswith(f"/v{HELIX.FALLBACK_VERSION}"):
            raise check_upstream.CheckError(f"{url}: GitHub answered 404")
        return json.dumps(answers[url]).encode()
    return get


def test_the_helixsr_constants_are_read_from_acquire_py():
    assert HELIX.KNOWN_VERSION.count(".") == 2 and HELIX.FALLBACK_VERSION.count(".") == 2
    assert HELIX.SUPPORTED_MAJOR == int(HELIX.KNOWN_VERSION.split(".")[0])
    assert f"repos/{check_upstream.HELIXSR_REPO}/" in check_upstream.ACQUIRE.read_text(encoding="utf-8")


def test_helixsr_in_step():
    report = check_upstream.check_helixsr(HELIX, helix_github())
    assert report.drift == [] and len(report.fine) == 3
    assert report.text().startswith(f"HelixSR: known v{HELIX.KNOWN_VERSION}, latest stable v{HELIX.KNOWN_VERSION}. "
                                     "In step.")


def test_a_newer_helixsr():
    newer = f"v{HELIX.SUPPORTED_MAJOR}.99.0"
    report = check_upstream.check_helixsr(HELIX, helix_github(newer))
    assert len(report.drift) == 1 and "HelixSR moved:" in report.text()
    assert report.drift[0].startswith(f"{newer} is out (2026-10-15)")
    assert f"HelixSR-{newer[1:]}.zip is there" in report.drift[0] and f"set KNOWN_VERSION to {newer[1:]}" in report.drift[0]
    assert check_upstream.check_helixsr(HELIX, helix_github("v1.0.0")).drift == []


def test_a_new_helixsr_major_is_not_offered():
    report = check_upstream.check_helixsr(HELIX, helix_github(f"v{HELIX.SUPPORTED_MAJOR + 1}.0.0"))
    assert len(report.drift) == 1 and "a new major version" in report.drift[0]
    assert f"stays on {HELIX.SUPPORTED_MAJOR}.x" in report.drift[0] and "KNOWN_VERSION" not in report.drift[0]


@pytest.mark.parametrize("body, moved", [("If it does not work for you, use HelixSR 1.4.3.", True),
                                         ("use [HelixSR v9.9.9](https://x)", True),
                                         ("No fallback this time.", False), ("", False)])
def test_the_fallback_the_notes_name(body, moved):
    report = check_upstream.check_helixsr(HELIX, helix_github(body=body))
    assert bool(report.drift) == moved
    if moved:
        assert "as the fallback, the app offers" in report.drift[0]


def test_a_fallback_without_its_zip():
    assert "has no zip anymore" in check_upstream.check_helixsr(HELIX, helix_github(fallback_zip=False)).drift[0]
    assert "is gone from GitHub" in check_upstream.check_helixsr(HELIX, helix_github(fallback_gone=True)).drift[0]


# --- PPSSPP, PCSX2, RPCS3 and DirectMesh: a pin a newer release moves -------------------------------------

@pytest.mark.parametrize("name, constant", [("ppsspp", "VERSION"), ("pcsx2", "VERSION"), ("rpcs3", "LANDMARK"),
                                            ("directmesh", "DIRECTMESH")])
def test_the_pins_are_read_from_the_apps(name, constant):
    pin = check_upstream.load_release(name)
    assert pin.pinned and pin.repo.count("/") == 1 and pin.where.startswith(constant)
    assert bool(pin.prefix) == (name == "directmesh")


def latest_github(pin, tag: str):
    answer = {"tag_name": tag, "published_at": "2026-11-20T10:00:00Z", "html_url": f"https://github.com/x/{tag}"}
    return {f"{check_upstream.API.format(repo=pin.repo)}/releases/latest": answer}


@pytest.mark.parametrize("name", ["ppsspp", "pcsx2", "rpcs3"])
def test_a_newer_release_moves_a_pin(name):
    pin = check_upstream.load_release(name)
    answers = latest_github(pin, f"v{pin.pinned}")
    report = check_upstream.check_release(pin, lambda url: json.dumps(answers[url]).encode())
    assert report.drift == [] and "In step." in report.text()
    newer = ".".join(pin.pinned.split(".")[:-1] + [str(int(pin.pinned.split(".")[-1]) + 1)])
    answers = latest_github(pin, f"v{newer}")
    report = check_upstream.check_release(pin, lambda url: json.dumps(answers[url]).encode())
    assert report.drift[0].startswith(f"v{newer} is out (2026-11-20): a new version of the")
    assert pin.where in report.drift[0]


def test_directmesh_takes_its_own_tags_only():
    pin = check_upstream.load_release("directmesh")
    url = f"{check_upstream.API.format(repo=pin.repo)}/releases?per_page=100"

    def get(releases):
        return lambda asked: json.dumps({url: releases}[asked]).encode()
    same = {"tag_name": f"directmesh-{pin.pinned}", "published_at": "2026-10-01T00:00:00Z"}
    other = [{"tag_name": "v99.0", "published_at": ""},                                   # not DirectMesh's tag
             {"tag_name": "directmesh-v9.0", "prerelease": True, "published_at": ""},
             {"tag_name": "directmesh-v131-auto-rdna1-975ec91", "published_at": ""}]     # a candidate, not v131
    assert check_upstream.check_release(pin, get([same, *other])).drift == []
    newer = {"tag_name": "directmesh-v9.1", "published_at": "2026-11-01T00:00:00Z", "html_url": "u"}
    report = check_upstream.check_release(pin, get([same, newer, *other]))
    assert report.latest == "v9.1" and report.drift[0].startswith("v9.1 is out (2026-11-01)")
    assert check_upstream.check_release(pin, get([])).latest == ""


def test_the_report_for_the_issue(monkeypatch, tmp_path):
    moved = check_upstream.Report("v1.0", name="PPSSPP", short="PPSSPP", latest="v1.1", drift=["v1.1 is out"])
    fine = check_upstream.Report("v2.0", name="RPCS3", short="RPCS3", latest="v2.0", fine=["in step"])
    calls = {"ppsspp": lambda: moved, "rpcs3": lambda: fine}

    def offline():
        raise check_upstream.CheckError("GitHub answered 403")
    calls["pcsx2"] = offline
    monkeypatch.setattr(check_upstream, "CHECKS", {k: (k.upper(), v) for k, v in calls.items()})
    report = tmp_path / "upstream.md"
    assert check_upstream.main(["--report", str(report), "ppsspp", "rpcs3"]) == 1
    text = report.read_text()
    assert "### PPSSPP\n\nPinned v1.0, latest stable v1.1.\n\n- v1.1 is out" in text and "RPCS3" not in text
    assert check_upstream.main(["--report", str(report), "rpcs3"]) == 0 and report.read_text() == ""
    assert check_upstream.main(["--report", str(report), "ppsspp", "pcsx2"]) == 2
    assert "Not checked this week: PCSX2 (GitHub answered 403)" in report.read_text()
    assert check_upstream.main(["--report"]) == 2


# --- Vita3K and Xenia: the build each manager brings --------------------------------------------------------------

def build_github(pin, latest: str, published: str, digest: str | None = "pinned", gone: bool = False):
    api = check_upstream.API.format(repo=pin.repo)
    asset = {"name": pin.asset, "digest": f"sha256:{pin.sha256}" if digest == "pinned" else digest}
    answers = {f"{api}/releases/latest": {"tag_name": latest, "published_at": published, "html_url": f"u/{latest}"},
               f"{api}/releases/tags/{pin.build}": {"assets": [] if digest == "no asset" else [asset]}}

    def get(url: str) -> bytes:
        if gone and url.endswith(f"/tags/{pin.build}"):
            raise check_upstream.CheckError(f"{url}: GitHub answered 404")
        return json.dumps(answers[url]).encode()
    return get


@pytest.mark.parametrize("name", ["vita3k", "xenia"])
def test_the_builds_are_read_from_the_apps(name):
    pin = check_upstream.load_build(name)
    assert pin.build and len(pin.sha256) == 64 and pin.asset.endswith(".AppImage") and pin.repo.count("/") == 1
    assert bool(pin.published) == (name == "xenia") and pin.where.startswith("BUILD, SHA256 in apps/")


def test_vita3k_a_higher_build_number_is_newer():
    pin = check_upstream.load_build("vita3k")
    report = check_upstream.check_build(pin, build_github(pin, pin.build, "2026-10-01T00:00:00Z"))
    assert report.drift == [] and "newest build" in report.text() and "In step." in report.text()
    later = str(int(pin.build) + 3)
    report = check_upstream.check_build(pin, build_github(pin, later, "2026-11-04T12:00:00Z"))
    assert report.drift[0].startswith(f"build {later} is out (2026-11-04, 3 builds later): a new version of the BC-250 Vita3K")
    assert check_upstream.check_build(pin, build_github(pin, "continuous", "2026-11-04T12:00:00Z")).drift == []


def test_xenia_a_build_published_later_is_newer():
    pin = check_upstream.load_build("xenia")
    assert check_upstream.check_build(pin, build_github(pin, pin.build, pin.published)).drift == []
    assert check_upstream.check_build(pin, build_github(pin, "0000001", "2020-01-01T00:00:00Z")).drift == []
    report = check_upstream.check_build(pin, build_github(pin, "abc1234", "2099-01-01T00:00:00Z"))
    assert report.drift[0].startswith("build abc1234 is out (2099-01-01): a new version of the BC-250 Xenia Manager")


@pytest.mark.parametrize("name", ["vita3k", "xenia"])
def test_the_pinned_appimage(name):
    pin = check_upstream.load_build(name)
    same = (pin.build, pin.published or "2026-10-01T00:00:00Z")
    assert "still the pinned file" in check_upstream.check_build(pin, build_github(pin, *same)).fine[-1]
    assert "without a SHA-256" in check_upstream.check_build(pin, build_github(pin, *same, digest=None)).fine[-1]
    replaced = check_upstream.check_build(pin, build_github(pin, *same, digest="sha256:" + "0" * 64))
    assert "the asset was replaced" in replaced.drift[0]
    assert "anymore" in check_upstream.check_build(pin, build_github(pin, *same, digest="no asset")).drift[0]
    assert "is gone from GitHub" in check_upstream.check_build(pin, build_github(pin, *same, gone=True)).drift[0]


# --- Mesa, FFmpeg and libva, BC-250 Webcam Manager's firmware, the speedtest CLI (Bazzite/Windows 2, 05-11-2026) ---------------

def test_the_new_pins_are_read_from_the_apps():
    assert check_upstream.shell_value(check_upstream.MESH, "MESA_VER").count(".") == 2
    assert check_upstream.shell_value(check_upstream.FFMPEG_BUILD, "FFMPEG_VERSION").startswith("7.1.")
    assert check_upstream.shell_value(check_upstream.FFMPEG_BUILD, "LIBVA_VERSION").count(".") == 2
    assert check_upstream.shell_value(check_upstream.SPEEDTEST_TOOL, "SPEEDTEST_VERSION") == "1.2.0"   # ${..:-1.2.0}
    firmware = check_upstream.load_firmware()
    assert {f.model for f in firmware} == {"cfi-zey1", "ps4-camera"}
    assert all(len(f.commit) == 40 and len(f.sha256) == 64 and f.path.endswith(".bin") for f in firmware)
    assert "+++ b/src/amd/common/ac_gpu_info.c" in check_upstream.ACE_PATCH.read_text(encoding="utf-8")


def mesa(tags: list[str]):
    def get(url: str) -> bytes:
        if url == check_upstream.MESA_TAGS:
            return json.dumps([{"name": t} for t in tags]).encode()
        if url.startswith("https://gitlab.freedesktop.org/mesa/mesa/-/raw/"):
            return b"the file\n"
        raise AssertionError(url)
    return get


def test_mesa_a_newer_release_and_the_ace_patch():
    """A release candidate is no release; the ACE patch is tried on the files it touches at the newest release."""
    tried = []
    patch = "--- a/src/x.c\n+++ b/src/x.c\n@@ -1 +1 @@\n-the file\n+a file\n"

    def applies(text: str, files: dict[str, bytes]) -> bool:
        tried.append(sorted(files))
        return True
    report = check_upstream.check_mesa("26.2.1", patch, mesa(["mesa-26.3.0-rc3", "mesa-26.2.6", "mesa-26.2.1"]), applies)
    [line] = report.drift
    assert line.startswith("Mesa 26.2.6 is out: a new version of BC-250 Mesh Shaders could build it")
    assert report.latest == "26.2.6" and tried == [["src/x.c"]]
    assert "BC-250 ACE Queues' patch applies to Mesa 26.2.6" in report.fine
    stale = check_upstream.check_mesa("26.2.6", patch, mesa(["mesa-26.2.6"]), lambda text, files: False)
    [line] = stale.drift
    assert "does not apply to Mesa 26.2.6: once Bazzite ships it, the app cannot build for it" in line


@pytest.mark.skipif(not __import__("shutil").which("patch"), reason="needs patch")
def test_patch_applies_tries_it_for_real():
    patch = "--- a/src/x.c\n+++ b/src/x.c\n@@ -1 +1 @@\n-the file\n+a file\n"
    assert check_upstream.patch_applies(patch, {"src/x.c": b"the file\n"})
    assert not check_upstream.patch_applies(patch, {"src/x.c": b"another file\n"})


def ffmpeg(tags: list[str], libva: str):
    def get(url: str) -> bytes:
        if url.endswith("FFmpeg/FFmpeg/git/matching-refs/tags/n"):
            return json.dumps([{"ref": f"refs/tags/{t}"} for t in tags]).encode()
        if url.endswith("intel/libva/releases/latest"):
            return json.dumps({"tag_name": libva}).encode()
        raise AssertionError(url)
    return get


def test_ffmpeg_and_libva():
    """A point release on the pinned branch, a newer branch and a newer libva are each a line; a development tag
    (n8.1-dev) is no release."""
    report = check_upstream.check_ffmpeg("7.1.2", "2.22.0", ffmpeg(["n7.1.2", "n7.1.5", "n8.1-dev", "n9.0.2"], "2.24.1"))
    assert report.latest == "FFmpeg 9.0.2 (7.1.x: 7.1.5), libva 2.24.1"
    assert [line.split(":")[0] for line in report.drift] == [
        "FFmpeg 7.1.5 is out, on the pinned 7.1 branch", "FFmpeg 9.0.2 is a newer branch than 7.1",
        "libva 2.24.1 is out"]
    still = check_upstream.check_ffmpeg("7.1.2", "2.22.0", ffmpeg(["n7.0.3", "n7.1.2"], "2.22.0"))
    assert still.drift == [] and still.fine == ["no FFmpeg release newer than 7.1.2", "no libva release newer than 2.22.0"]


def test_webcam_firmware():
    """The file at the pinned commit, and the same file on the default branch: changed or gone there is a line."""
    import hashlib
    firmware = [check_upstream.Firmware("cam", "someone/fw", "a" * 40, "fw/cam.bin", hashlib.sha256(b"fw").hexdigest())]

    def raw(head: bytes | None, pinned: bytes = b"fw"):
        def get(url: str) -> bytes:
            if url == f"https://raw.githubusercontent.com/someone/fw/{'a' * 40}/fw/cam.bin":
                return pinned
            if url == "https://raw.githubusercontent.com/someone/fw/HEAD/fw/cam.bin":
                if head is None:
                    raise check_upstream.CheckError(f"{url}: GitHub answered 404")
                return head
            raise AssertionError(url)
        return get
    same = check_upstream.check_webcam(firmware, raw(b"fw"))
    assert same.drift == [] and same.latest == "the same files"
    [line] = check_upstream.check_webcam(firmware, raw(b"new")).drift
    assert line.startswith("cam's fw/cam.bin changed on someone/fw's default branch: a new version of BC-250 Webcam Manager")
    [line] = check_upstream.check_webcam(firmware, raw(None)).drift
    assert "is gone from someone/fw's default branch" in line
    replaced = check_upstream.check_webcam(firmware, raw(b"fw", pinned=b"other")).drift
    assert "is not the pinned file" in replaced[0]


def test_speedtest():
    def formula(version: str):
        return lambda url: f'class Speedtest < Formula\n  version "{version}"\nend\n'.encode()
    assert check_upstream.check_speedtest("1.2.0", formula("1.2.0")).drift == []
    [line] = check_upstream.check_speedtest("1.2.0", formula("1.3.0")).drift
    assert line.startswith("speedtest 1.3.0 is out: the development tool could install it")


def test_vrm_module():
    values = check_upstream._string_constants(check_upstream.QUICKFIX_SYSTEM)
    assert values["VRM_REPO"] == "Hexxeh/bc250-vrm-dkms" and len(values["VRM_COMMIT"]) == 40

    def tags(*found):
        return lambda url: json.dumps([{"name": name, "commit": {"sha": sha}} for name, sha in found]).encode()
    pinned = (values["VRM_TAG"], values["VRM_COMMIT"])
    in_step = check_upstream.check_vrm(values, tags(pinned, ("v1.0.0", "ae" * 20), ("wip", "bc" * 20)))
    assert in_step.drift == [] and in_step.latest == values["VRM_TAG"]
    [line] = check_upstream.check_vrm(values, tags(("v9.0.0", "cd" * 20), pinned)).drift
    assert line.startswith("v9.0.0 is out: a new version of BC-250 Quickfix could bring it")
    [line] = check_upstream.check_vrm(values, tags((values["VRM_TAG"], "ef" * 20))).drift
    assert "is commit efefefefefef now" in line
    [line] = check_upstream.check_vrm(values, tags(("v1.0.0", "ae" * 20))).drift
    assert line == f"the tag {values['VRM_TAG']} is gone from Hexxeh/bc250-vrm-dkms"



# --- Python packages on PyPI --------------------------------------------------------------------------------------

def pypi(releases: dict[str, list[dict]]):
    """PyPI's JSON for every package: its releases and their files."""
    def get(url: str) -> bytes:
        assert url.startswith("https://pypi.org/pypi/") and url.endswith("/json")
        return json.dumps({"info": {}, "releases": releases}).encode()
    return get


FILE = [{"filename": "x.whl", "yanked": False}]


def test_the_requirements_are_read_from_the_portal_core_and_the_apps():
    found = check_upstream.requirements()
    owners = {(r.owner, r.name) for r in found}
    assert {("portal", "PyQt6"), ("core", "PyQt6"), ("consoles", "cryptography"), ("sftp", "paramiko")} <= owners
    consoles = next(r for r in found if r.owner == "consoles" and r.name == "cryptography")
    assert consoles.path == check_upstream.SUITE / "apps" / "consoles" / "requirements.txt"
    assert consoles.written == "cryptography" + consoles.specifier


@pytest.mark.parametrize("version, specifier, left_out", [
    ("51.0.1", ">=42,<51", True), ("50.0.2", ">=42,<51", False), ("51", ">=42,<51", True),
    ("6.12.1", ">=6.11,<6.12", True), ("6.12.0", "<=6.12", False), ("6.12.1", "<=6.12", True),
    ("99.0", ">=1.0", False)])
def test_a_cap_leaves_out_what_is_above_it(version, specifier, left_out):
    assert check_upstream.above_cap(version, specifier) is left_out


def test_pypi_latest_skips_pre_releases_and_yanked_files():
    get = pypi({"50.0.2": FILE, "51.0.1": FILE, "52.0.0rc1": FILE, "52.0.0": [{"yanked": True}], "49.0": []})
    assert check_upstream.pypi_latest("cryptography", get) == "51.0.1"
    with pytest.raises(check_upstream.CheckError, match="no release of cryptography"):
        check_upstream.pypi_latest("cryptography", pypi({"1.0b1": FILE}))


def test_a_release_above_a_cap_is_drift_with_the_apps_it_leaves_out():
    req = check_upstream.Requirement
    found = [req("clb", "cryptography", ">=44,<51", Path("a")), req("consoles", "cryptography", ">=42,<52", Path("b")),
             req("sftp", "paramiko", ">=5.0,<6", Path("c"))]
    names = {"clb": "BC-250 XB Remote Play", "consoles": "BC-250 PS Remote Play"}
    answers = {"cryptography": {"50.0.2": FILE, "51.0.1": FILE}, "paramiko": {"5.1.0": FILE}}

    def get(url: str) -> bytes:
        return pypi(answers[url.split("/")[-2]])(url)
    reports = check_upstream.check_pypi(found, names, get)
    crypto, paramiko = reports
    assert crypto.text().startswith("cryptography on PyPI: capped below 51, latest release 51.0.1. cryptography moved:")
    [line] = crypto.drift
    assert "above the cap of BC-250 XB Remote Play >=44,<51. A new version" in line
    assert "PS Remote Play" not in line and "tools/move_requirement.py cryptography" in line
    assert paramiko.drift == [] and paramiko.fine == ["every requirement of paramiko accepts 5.1.0"]


def test_a_check_with_a_report_per_package_counts_each(monkeypatch, capsys):
    moved = check_upstream.Report("51", name="cryptography on PyPI", short="cryptography", latest="51.0.1",
                                  drift=["51.0.1 is out"])
    fine = check_upstream.Report("6", name="paramiko on PyPI", short="paramiko", latest="5.1.0", fine=["in step"])
    monkeypatch.setattr(check_upstream, "CHECKS", {"pypi": ("PyPI", lambda: [fine, moved])})
    assert check_upstream.main(["pypi"]) == 1
    out = capsys.readouterr().out
    assert "paramiko on PyPI" in out and "cryptography moved:" in out
    monkeypatch.setattr(check_upstream, "CHECKS", {"pypi": ("PyPI", lambda: [fine])})
    assert check_upstream.main(["pypi"]) == 0
