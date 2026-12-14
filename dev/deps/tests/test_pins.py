# SPDX-License-Identifier: GPL-3.0-or-later
"""pins.py on fake answers, no network: the pins read from the apps' files, each check's rows for what moved, and
the cards they give."""

from __future__ import annotations

import hashlib
import shutil
import urllib.error

import pytest

from nexus_deps import CHECKOUT, pins, upstreams
from nexus_deps.system import Update

ACQUIRE = CHECKOUT / "apps" / "upscaler" / "upscaler" / "acquire.py"
HELIX = pins.load_helixsr_pin(ACQUIRE)
HELIX_API = pins.API.format(repo=pins.HELIXSR_REPO)


def gone(url: str) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def rows(report: pins.Report) -> list[tuple[str, str, str]]:
    return [(row.name, row.current, row.latest) for row in report.rows]


# --- HelixSR ------------------------------------------------------------------------------------------------------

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

    def fetch(url: str) -> object:
        if fallback_gone and url.endswith(f"/v{HELIX.FALLBACK_VERSION}"):
            raise gone(url)
        return answers[url]
    return fetch


def test_the_helixsr_constants_are_read_from_acquire_py():
    assert HELIX.KNOWN_VERSION.count(".") == 2 and HELIX.FALLBACK_VERSION.count(".") == 2
    assert HELIX.SUPPORTED_MAJOR == int(HELIX.KNOWN_VERSION.split(".")[0])
    assert f"repos/{pins.HELIXSR_REPO}/" in ACQUIRE.read_text(encoding="utf-8")


def test_helixsr_in_step():
    report = pins.check_helixsr(HELIX, helix_github())
    assert report.drift == [] and report.rows == [] and len(report.fine) == 3
    assert (report.held, report.pinned, report.latest) == ("Known", f"v{HELIX.KNOWN_VERSION}", f"v{HELIX.KNOWN_VERSION}")


def test_a_newer_helixsr():
    newer = f"v{HELIX.SUPPORTED_MAJOR}.99.0"
    report = pins.check_helixsr(HELIX, helix_github(newer))
    assert rows(report) == [("HelixSR", f"v{HELIX.KNOWN_VERSION}", newer)]
    assert report.drift[0].startswith(f"{newer} is out (2026-10-15)")
    assert f"HelixSR-{newer[1:]}.zip is there" in report.drift[0] and f"set KNOWN_VERSION to {newer[1:]}" in report.drift[0]
    assert report.links == [("The latest release", f"https://github.com/lonewolf0622/HelixSR/releases/tag/{newer}")]
    assert pins.check_helixsr(HELIX, helix_github("v1.0.0")).drift == []


def test_a_new_helixsr_major_is_not_offered():
    report = pins.check_helixsr(HELIX, helix_github(f"v{HELIX.SUPPORTED_MAJOR + 1}.0.0"))
    assert len(report.drift) == 1 and "a new major version" in report.drift[0]
    assert f"stays on {HELIX.SUPPORTED_MAJOR}.x" in report.drift[0] and "KNOWN_VERSION" not in report.drift[0]


@pytest.mark.parametrize("body, moved", [("If it does not work for you, use HelixSR 1.4.3.", True),
                                         ("use [HelixSR v9.9.9](https://x)", True),
                                         ("No fallback this time.", False), ("", False)])
def test_the_fallback_the_notes_name(body, moved):
    report = pins.check_helixsr(HELIX, helix_github(body=body))
    assert bool(report.drift) == moved
    if moved:
        assert "as the fallback, the app offers" in report.drift[0]
        assert report.rows[0].name == "The fallback the notes name" and report.rows[0].current == HELIX.FALLBACK_VERSION


def test_a_fallback_without_its_zip():
    assert "has no zip anymore" in pins.check_helixsr(HELIX, helix_github(fallback_zip=False)).drift[0]
    lost = pins.check_helixsr(HELIX, helix_github(fallback_gone=True))
    assert "is gone from GitHub" in lost.drift[0] and lost.rows[0].latest == "gone"


# --- DirectMesh ---------------------------------------------------------------------------------------------------

def test_directmesh_takes_its_own_tags_only():
    pinned = pins.shell_value(pins.mesh_script(), "DIRECTMESH")
    url = f"{pins.API.format(repo=pins.DIRECTMESH_REPO)}/releases?per_page=100"

    def fetch(releases):
        return lambda asked: {url: releases}[asked]
    same = {"tag_name": f"directmesh-{pinned}", "published_at": "2026-10-01T00:00:00Z"}
    other = [{"tag_name": "v99.0", "published_at": ""},                                   # not DirectMesh's tag
             {"tag_name": "directmesh-v9.0", "prerelease": True, "published_at": ""},
             {"tag_name": "directmesh-v131-auto-rdna1-975ec91", "published_at": ""}]     # a candidate, not v131
    assert pins.check_directmesh(pinned, fetch([same, *other])).drift == []
    newer = {"tag_name": "directmesh-v9.1", "published_at": "2026-11-01T00:00:00Z", "html_url": "u"}
    report = pins.check_directmesh(pinned, fetch([same, newer, *other]))
    assert report.latest == "v9.1" and report.drift[0].startswith("v9.1 is out (2026-11-01)")
    assert rows(report) == [("DirectMesh", pinned, "v9.1")]
    assert pins.check_directmesh(pinned, fetch([])).latest == ""


# --- Mesa, FFmpeg and libva, the webcam's firmware, the speedtest CLI, the bc250_vrm module -----------------------

def test_the_pins_are_read_from_the_apps():
    assert pins.shell_value(pins.mesh_script(), "MESA_VER").count(".") == 2
    build = CHECKOUT / "apps" / "consoles" / "native" / "ffmpeg" / "build.sh"
    assert pins.shell_value(build, "FFMPEG_VERSION").startswith("7.1.")
    assert pins.shell_value(build, "LIBVA_VERSION").count(".") == 2
    tool = CHECKOUT / "apps" / "check" / "development" / "tools" / "install-requirements.sh"
    assert pins.shell_value(tool, "SPEEDTEST_VERSION") == "1.2.0"                         # ${..:-1.2.0}
    firmware = pins.load_firmware(CHECKOUT / "apps" / "webcam" / "webcam" / "firmware.py")
    assert {f.model for f in firmware} == {"cfi-zey1", "ps4-camera"}
    assert all(len(f.commit) == 40 and len(f.sha256) == 64 and f.path.endswith(".bin") for f in firmware)
    patch = CHECKOUT / "apps" / "ace" / "mesa" / "gfx1013-ace-queue.patch"
    assert "+++ b/src/amd/common/ac_gpu_info.c" in patch.read_text(encoding="utf-8")


def mesa(tags: list[str]):
    import json

    def get(url: str) -> bytes:
        if url == pins.MESA_TAGS:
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
    report = pins.check_mesa("26.2.1", patch, mesa(["mesa-26.3.0-rc3", "mesa-26.2.6", "mesa-26.2.1"]), applies)
    [line] = report.drift
    assert line.startswith("Mesa 26.2.6 is out: a new version of Mesh Shaders could build it")
    assert report.latest == "26.2.6" and tried == [["src/x.c"]] and rows(report) == [("Mesa", "26.2.1", "26.2.6")]
    assert "ACE Queues' patch applies to Mesa 26.2.6" in report.fine
    stale = pins.check_mesa("26.2.6", patch, mesa(["mesa-26.2.6"]), lambda text, files: False)
    [line] = stale.drift
    assert "does not apply to Mesa 26.2.6: once Bazzite ships it, the app cannot build for it" in line
    assert rows(stale) == [("ACE Queues' patch", "applies", "does not apply to Mesa 26.2.6")]
    alone = pins.check_mesa("26.2.6", None, mesa(["mesa-26.2.6"]), lambda text, files: False)     # no ACE Queues
    assert alone.drift == [] and alone.fine == ["no Mesa release newer than 26.2.6"]


@pytest.mark.skipif(not shutil.which("patch"), reason="needs patch")
def test_patch_applies_tries_it_for_real():
    patch = "--- a/src/x.c\n+++ b/src/x.c\n@@ -1 +1 @@\n-the file\n+a file\n"
    assert pins.patch_applies(patch, {"src/x.c": b"the file\n"})
    assert not pins.patch_applies(patch, {"src/x.c": b"another file\n"})


def ffmpeg(tags: list[str], libva: str):
    def fetch(url: str) -> object:
        if url.endswith("FFmpeg/FFmpeg/git/matching-refs/tags/n"):
            return [{"ref": f"refs/tags/{t}"} for t in tags]
        if url.endswith("intel/libva/releases/latest"):
            return {"tag_name": libva}
        raise AssertionError(url)
    return fetch


def test_ffmpeg_and_libva():
    """A point release on the pinned branch and a newer libva are each a row; a newer branch is in the "i" alone. A
    development tag (n8.1-dev) is no release."""
    report = pins.check_ffmpeg("7.1.2", "2.22.0", ffmpeg(["n7.1.2", "n7.1.5", "n8.1-dev", "n9.0.2"], "2.24.1"))
    assert report.latest == "FFmpeg 9.0.2 (7.1.x: 7.1.5), libva 2.24.1"
    assert [line.split(":")[0] for line in report.drift] == [
        "FFmpeg 7.1.5 is out, on the pinned 7.1 branch", "FFmpeg 9.0.2 is a newer branch than 7.1",
        "libva 2.24.1 is out"]
    assert rows(report) == [("FFmpeg", "7.1.2", "7.1.5"), ("libva", "2.22.0", "2.24.1")]
    still = pins.check_ffmpeg("7.1.2", "2.22.0", ffmpeg(["n7.0.3", "n7.1.2"], "2.22.0"))
    assert still.drift == [] and still.fine == ["no FFmpeg release newer than 7.1.2", "no libva release newer than 2.22.0"]
    assert report.move == "FFmpeg 7.1.5" and still.move == ""                  # Move pin: on the branch alone
    branch = pins.check_ffmpeg("7.1.5", "2.24.1", ffmpeg(["n7.1.5", "n9.0.2"], "2.24.1"))
    assert branch.rows == [] and branch.move == "" and branch.drift[0].startswith("FFmpeg 9.0.2 is a newer branch")


def test_the_ffmpeg_card_has_move_pin_for_a_release_on_its_branch():
    """Move pin runs tools/move_pin.py ffmpeg; Fix never does, and a newer branch alone has no Move pin."""
    report = pins.check_ffmpeg("7.1.5", "2.24.1", ffmpeg(["n7.1.5", "n7.1.6", "n9.1"], "2.24.1"))
    source = pins.card(pin("ffmpeg"), check=lambda path, checkout: report)
    assert source.step is None and source.move is not None
    assert source.move.command == ("python3", str(CHECKOUT / "tools" / "move_pin.py"), "ffmpeg")
    assert source.move.title == "BC-250 PS Remote Play's pin to FFmpeg 7.1.6, in this checkout"
    assert "<b>Move pin</b> writes FFmpeg 7.1.6 into this checkout" in source.about
    assert "<code>python3 tools/move_pin.py ffmpeg</code>" in source.about
    assert "Nothing is installed from here." in source.about
    branch = pins.check_ffmpeg("7.1.6", "2.24.1", ffmpeg(["n7.1.6", "n9.1"], "2.24.1"))
    source = pins.card(pin("ffmpeg"), check=lambda path, checkout: branch)
    assert source.move is None and "Nothing is installed or changed from here." in source.about
    assert not source.outdated and source.note == ""                       # not orange: nothing to move
    assert "FFmpeg 9.1 is a newer branch than 7.1" in source.about


def test_webcam_firmware():
    """The file at the pinned commit, and the same file on the default branch: changed or gone there is a row."""
    firmware = [pins.Firmware("cam", "someone/fw", "a" * 40, "fw/cam.bin", hashlib.sha256(b"fw").hexdigest())]

    def raw(head: bytes | None, pinned: bytes = b"fw"):
        def get(url: str) -> bytes:
            if url == f"https://raw.githubusercontent.com/someone/fw/{'a' * 40}/fw/cam.bin":
                return pinned
            if url == "https://raw.githubusercontent.com/someone/fw/HEAD/fw/cam.bin":
                if head is None:
                    raise gone(url)
                return head
            raise AssertionError(url)
        return get
    same = pins.check_webcam(firmware, raw(b"fw"))
    assert same.drift == [] and same.latest == "the same files"
    changed = pins.check_webcam(firmware, raw(b"new"))
    assert changed.drift[0].startswith("cam's fw/cam.bin changed on someone/fw's default branch: a new version of")
    assert changed.latest == "changed for cam" and changed.rows[0].latest == "changed"
    [line] = pins.check_webcam(firmware, raw(None)).drift
    assert "is gone from someone/fw's default branch" in line
    replaced = pins.check_webcam(firmware, raw(b"fw", pinned=b"other")).drift
    assert "is not the pinned file" in replaced[0]


def test_speedtest():
    def formula(version: str):
        return lambda url: f'class Speedtest < Formula\n  version "{version}"\nend\n'.encode()
    assert pins.check_speedtest("1.2.0", formula("1.2.0")).drift == []
    moved = pins.check_speedtest("1.2.0", formula("1.3.0"))
    assert moved.drift[0].startswith("speedtest 1.3.0 is out: the development tool could install it")
    assert rows(moved) == [("speedtest", "1.2.0", "1.3.0")]


def test_vrm_module():
    values = pins._string_constants(CHECKOUT / "apps" / "quickfix" / "quickfix" / "system.py")
    assert values["VRM_REPO"] == "Hexxeh/bc250-vrm-dkms" and len(values["VRM_COMMIT"]) == 40

    def tags(*found):
        return lambda url: [{"name": name, "commit": {"sha": sha}} for name, sha in found]
    pinned = (values["VRM_TAG"], values["VRM_COMMIT"])
    in_step = pins.check_vrm(values, tags(pinned, ("v1.0.0", "ae" * 20), ("wip", "bc" * 20)))
    assert in_step.drift == [] and in_step.latest == values["VRM_TAG"]
    [line] = pins.check_vrm(values, tags(("v9.0.0", "cd" * 20), pinned)).drift
    assert line.startswith("v9.0.0 is out: a new version of the app could bring it")
    [line] = pins.check_vrm(values, tags((values["VRM_TAG"], "ef" * 20))).drift
    assert "is commit efefefefefef now" in line
    [line] = pins.check_vrm(values, tags(("v1.0.0", "ae" * 20))).drift
    assert line == f"the tag {values['VRM_TAG']} is gone from Hexxeh/bc250-vrm-dkms"


# --- The files the emulator managers download ---------------------------------------------------------------------

def files_github(replaced: str = "", lost: str = "", no_asset: str = "", no_digest: str = "", nightly: str = "ok"):
    """GitHub for check_files: each pinned release with its file, and shadPS4's releases."""
    answers = {}
    for app, (repo_name, tag_name) in pins.FILES.items():
        values = upstreams.constants(pins.emulator_module(CHECKOUT, app))
        digest = None if app == no_digest else "sha256:" + ("0" * 64 if app == replaced else values["SHA256"])
        assets = [] if app == no_asset else [{"name": values["ASSET"], "digest": digest}]
        url = f"{pins.API.format(repo=values[repo_name])}/releases/tags/{values[tag_name]}"
        answers[url] = None if app == lost else {"assets": assets}
    shad = {"tag_name": "Pre-release-shadPS4-2026-12-05-abc", "prerelease": True,
            "assets": {"ok": [{"name": "shadps4-linux-sdl-2026-12-05-abc.zip", "digest": "sha256:" + "1" * 64}],
                       "no digest": [{"name": "shadps4-linux-sdl-2026-12-05-abc.zip"}], "no zip": []}.get(nightly, [])}
    releases = [{"tag_name": "v.0.15.0"}] + ([] if nightly == "none" else [shad])

    def fetch(url: str) -> object:
        if url.endswith("shadPS4/releases?per_page=30"):
            return releases
        if answers[url] is None:
            raise gone(url)
        return answers[url]
    return fetch


def test_the_pinned_files_of_the_emulator_managers():
    same = pins.check_files(CHECKOUT, files_github())
    assert same.drift == [] and same.latest == "the same files" and len(same.fine) == 4
    assert same.fine[-1].endswith("what Install takes") and "kytyps5 KytyPS5-Native-" in same.pinned
    replaced = pins.check_files(CHECKOUT, files_github(replaced="xenia"))
    assert "the asset was replaced" in replaced.drift[0] and replaced.latest == "changed for xenia"
    assert replaced.rows[0].latest == "replaced"
    assert "anymore" in pins.check_files(CHECKOUT, files_github(no_asset="vita3k")).drift[0]
    assert "is gone from" in pins.check_files(CHECKOUT, files_github(lost="kytyps5")).drift[0]
    plain = pins.check_files(CHECKOUT, files_github(no_digest="vita3k"))
    assert plain.drift == [] and any("without a SHA-256 (the app checks its own)" in line for line in plain.fine)


@pytest.mark.parametrize("nightly, said", [("none", "GitHub has no shadPS4 nightly"), ("no zip", "has no Linux SDL zip"),
                                           ("no digest", "is published without a SHA-256")])
def test_a_nightly_install_cannot_take(nightly, said):
    report = pins.check_files(CHECKOUT, files_github(nightly=nightly))
    assert len(report.drift) == 1 and said in report.drift[0] and report.latest == "changed for shadps4"


# --- The cards ----------------------------------------------------------------------------------------------------

def pin(key: str) -> pins.Pin:
    return next(item for item in pins.PINS if item.id == key)


def test_a_card_for_a_pin_in_step_and_for_one_that_moved():
    fine = pins.Report("v1.1.0", newest="Newest tag", latest="v1.1.0", fine=["no tag newer than v1.1.0"])
    source = pins.card(pin("vrm"), check=lambda path, checkout: fine)
    assert (source.key, source.name, source.group) == ("pin-vrm", "bc250_vrm module", "pins")
    assert source.updates == () and source.note == "" and not source.outdated
    assert source.detail == "Pinned in BC-250 Quickfix: v1.1.0. Newest tag: v1.1.0."
    assert "The pin is in apps/quickfix/quickfix/system.py." in source.about
    assert "<b>In step</b>" in source.about and "No tag newer than v1.1.0." in source.about
    assert source.links == (("bc250-vrm-dkms on GitHub", "https://github.com/Hexxeh/bc250-vrm-dkms"),)

    moved = pins.Report("v1.1.0", newest="Newest tag", latest="v9.0.0")
    moved.moved("bc250_vrm", "v1.1.0", "v9.0.0", "v9.0.0 is out: a new version of the app could bring it",
                ("v1.1.0 to v9.0.0", "https://github.com/x/compare"))
    source = pins.card(pin("vrm"), check=lambda path, checkout: moved)
    assert source.updates == (Update("bc250_vrm", "v1.1.0", "v9.0.0"),) and source.manual     # by hand: no step
    assert source.step is None and source.move is None
    assert source.note == "bc250_vrm module moved. The i beside the name says what to do."
    assert "<b>What moved</b>" in source.about and "V9.0.0 is out: a new version of the app could bring it." in source.about
    assert source.links[-1] == ("v1.1.0 to v9.0.0", "https://github.com/x/compare")


def test_a_card_that_could_not_be_asked_and_an_app_the_checkout_lacks(tmp_path):
    def offline(path, checkout):
        raise OSError("offline")
    failed = pins.card(pin("helixsr"), check=offline)
    assert failed.error == "It could not be asked: offline" and failed.group == "pins" and failed.updates == ()
    assert pins.card(pin("helixsr"), checkout=tmp_path) is None
    assert pins.read(checkout=tmp_path) == ()


def test_the_cards_groups_and_the_apps_they_name():
    groups = {item.id: item.group for item in pins.PINS}
    assert groups["webcam"] == "apps" and groups["files"] == "emulators"
    assert {key for key, group in groups.items() if group == "pins"} == {"helixsr", "directmesh", "mesa", "ffmpeg",
                                                                         "speedtest", "vrm"}
    assert all(item.path(CHECKOUT) is not None for item in pins.PINS)
    assert pins.app_names(pin("mesa")) == "BC-250 Mesh Shaders and BC-250 ACE Queues"
    for item in pins.PINS:                      # every app a card names is in the portal's apps.toml
        for app in item.apps:
            assert upstreams._portal_app(CHECKOUT, app)["name"]


def test_the_reminder_names_what_moved_once(tmp_path):
    moved = pins.Report("1.2.0", latest="1.3.0")
    moved.moved("speedtest", "1.2.0", "1.3.0", "speedtest 1.3.0 is out")
    one = (pins.Pin("speedtest", "speedtest CLI", "a tool", ("check",), lambda checkout: CHECKOUT / "README.md",
                    lambda path, checkout: moved, ("", "")),)
    state = tmp_path / "state.json"
    [first] = pins.read("notified", state=state, pins=one)
    [again] = pins.read("notified", state=state, pins=one)
    [window] = pins.read("seen", state=state, pins=one)
    assert first.updates and not again.updates and again.note == "" and window.updates
