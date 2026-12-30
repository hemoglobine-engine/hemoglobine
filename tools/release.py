#!/usr/bin/env python3
"""Prepare a Mac editor preview locally. Only 'publish TAG' writes to GitHub."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import subprocess
import sys
import tempfile

if __package__:
    from . import release_notes as notes
else:
    sys.dont_write_bytecode = True
    import release_notes as notes

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = re.compile(r"editor-preview-([1-9][0-9]*)")


def output(*args, **kwargs):
    return subprocess.check_output(args, text=True, **kwargs).strip()


def api(path, *args):
    return json.loads(output("gh", "api", "--hostname", "github.com",
                             f"repos/{notes.REPO}/{path}", *args))


def previews(pages):
    published = {}
    drafts = set()
    for page in pages:
        for row in page:
            match = PREVIEW.fullmatch(row["tag_name"])
            if match:
                number = int(match[1])
                if row["draft"]:
                    drafts.add(number)
                else:
                    published[number] = row["body"] or ""
    if not published:
        raise ValueError("No published editor preview to compare against.")
    latest = max(published)
    if latest + 1 in drafts:
        raise ValueError(f"Preview {latest + 1} already has a draft. Check GitHub Releases.")
    return [(f"editor-preview-{n}", published[n]) for n in sorted(published, reverse=True)]


def candidate():
    history = previews(api("releases?per_page=100", "--paginate", "--slurp"))
    previous = history[0][0]
    tag = f"editor-preview-{int(PREVIEW.fullmatch(previous)[1]) + 1}"
    refs = api("git/matching-refs/tags/editor-preview-")
    if any(row["ref"] == f"refs/tags/{tag}" for row in refs):
        raise ValueError(f"GitHub already has tag {tag}. Check it before releasing.")
    base = api(f"commits/{previous}")["sha"]
    head = output("git", "rev-parse", "HEAD")
    if head == base:
        raise ValueError(f"HEAD is already {previous}.")
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, head]).returncode:
        raise ValueError(f"HEAD must include {previous}. Fetch the full history and check the branch.")
    return dict(tag=tag, previous=previous, base=base, head=head), history


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def build(repo, folder):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("The editor build needs an Apple silicon Mac.")
    version = re.search(r'toolchain:\s*"([\d.]+)"', (repo / "workspace.blood").read_text())[1]
    blood = Path(os.getenv("BLOOD_SDK", Path.home() / ".blood/toolchains" / f"v{version}")).resolve()
    slang = Path(os.getenv("SLANG_SDK", Path.home() / ".local/slang")).resolve()
    env = dict(os.environ, BLOOD=str(blood / "blood"), BLOOD_TOOLCHAIN="local",
               BLOOD_SDK=str(blood), SLANG_SDK=str(slang), SLANGC=str(slang / "bin/slangc"))
    if not output(env["BLOOD"], "--version", env=env).startswith(f"blood {version} "):
        raise ValueError(f"Set BLOOD_SDK to the Blood {version} distribution.")
    slang_version = output(env["SLANGC"], "-version", stderr=subprocess.STDOUT)
    subprocess.run([env["BLOOD"], "check", ".", "game_editor.main", "hello.main", "--frozen"],
                   cwd=repo, env=env, check=True)
    subprocess.run(["tools/editor.sh", "--app"], cwd=repo, env=env, check=True)
    if output("git", "status", "--porcelain", "--untracked-files=no", cwd=repo):
        raise ValueError("The build changed tracked files.")
    app = repo / "out/Hemoglobine Editor.app"
    resources = app / "Contents/Resources"
    sdk = resources / "sdk.tar.gz"
    if (resources / "sdk.id").read_text().strip() != digest(sdk)[:20]:
        raise ValueError("SDK archive does not match sdk.id.")
    required = {"engine/workspace.blood", "engine/tools/editor.sh", "blood/blood", "slang/bin/slangc"}
    missing = required - set(output("tar", "-tzf", sdk).splitlines())
    if missing:
        raise ValueError(f"SDK is missing {sorted(missing)}")
    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    archive = folder / notes.ZIP
    subprocess.run(["ditto", "-c", "-k", "--keepParent", app, archive], check=True)
    subprocess.run([sys.executable, "-I", "tools/mac_delivery.py", "archive", archive, "--expect", app],
                   cwd=repo, check=True)
    return dict(blood=version, slang=slang_version, macos=info["LSMinimumSystemVersion"],
                sha256=digest(archive))


def prepare(folder, release):
    if folder.exists():
        raise ValueError(f"{folder} exists. Move it aside to prepare a fresh build.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    print(f"Preparing {release['tag']} from committed HEAD {release['head']}. Local edits are excluded.", flush=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as scratch:
        repo = Path(scratch) / "engine"
        stage = Path(scratch) / "release"
        stage.mkdir()
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--local", ROOT, repo], check=True)
        subprocess.run(["git", "checkout", "-q", "--detach", release["head"]], cwd=repo, check=True)
        metadata = build(repo, stage)
        changes = notes.ask_agent(repo, stage, release)
        (stage / "changes.json").write_text(json.dumps(changes, indent=2, ensure_ascii=False) + "\n")
        (stage / "release.json").write_text(json.dumps({**release, **metadata}, indent=2) + "\n")
        stage.rename(folder)


def review(folder, release, history, publish=False):
    saved = json.loads((folder / "release.json").read_text())
    if any(saved[k] != v for k, v in release.items()):
        raise ValueError("HEAD or the previous release changed. Prepare a new preview.")
    if digest(folder / notes.ZIP) != saved["sha256"]:
        raise ValueError("The editor ZIP changed. Prepare a new preview.")
    changes = json.loads((folder / "changes.json").read_text())
    paths = output("git", "diff", "--no-renames", "--name-only", "-z",
                   release["base"], release["head"], "--").split("\0")
    try:
        notes.validate(changes, set(paths))
    except ValueError as error:
        raise ValueError(f"{error} Edit {folder}/changes.json and run tools/release.py review {release['tag']}.") from error
    body, history_text = notes.render(saved, changes, history)
    files = {"release.md": body, "CHANGELOG.md": history_text,
             "SHA256SUMS": f"{saved['sha256']}  {notes.ZIP}\n"}
    if publish:
        for name, text in files.items():
            if (folder / name).read_bytes() != text.encode():
                raise ValueError(f"{name} changed. Run review and check the release again.")
        return
    for name, text in files.items():
        (folder / name).write_text(text)
    print(body)
    print(f"Review {folder}/release.md and the sources in changes.json.")
    print(f"To publish this exact build run tools/release.py publish {release['tag']}")


def publish(folder, release):
    if api("git/ref/heads/main")["object"]["sha"] != release["head"]:
        raise ValueError("GitHub main must point to the reviewed commit.")
    tag = release["tag"]
    title = f"Hemoglobine Editor for Mac · Preview {PREVIEW.fullmatch(tag)[1]}"
    # gh stages assets on a draft before publishing. Never move or reuse an existing tag.
    subprocess.run(["gh", "release", "create", tag, "--repo", f"github.com/{notes.REPO}",
                    "--prerelease", "--target", release["head"], "--title", title,
                    "--notes-file", folder / "release.md", folder / notes.ZIP,
                    folder / "SHA256SUMS", folder / "CHANGELOG.md"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare", help="check and package HEAD, then ask Codex to write the changelog")
    commands.add_parser("review", help="check and render edited changes.json").add_argument("tag")
    commands.add_parser("publish", help="publish the reviewed preview on GitHub").add_argument("tag")
    args = parser.parse_args()
    os.chdir(ROOT)
    release, history = candidate()
    folder = ROOT / "out/releases" / release["tag"]
    if args.action == "prepare":
        prepare(folder, release)
    elif args.tag != release["tag"]:
        parser.error(f"Expected the next preview, {release['tag']}.")
    review(folder, release, history, publish=args.action == "publish")
    if args.action == "publish":
        publish(folder, release)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"release: {error}")
