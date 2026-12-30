"""Run with python3 -B -m unittest tools.test_release. No network or SDK needed."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import release
from tools import release_notes as notes


def row(tag, draft=False):
    return dict(tag_name=tag, draft=draft, body="Older instructions.")


def example():
    return {
        "added": [{"area": "Level editing", "name": "Automatic repairs",
                   "text": "The level checker can repair misplaced objects.", "source": "tools/check_scenes.sh"}],
        "fixed": [],
        "migration": [{
            "when": "Scene checks",
            "action": "Remove `--accept` and preview fixes with `--repair --dry-run`.",
            "check": "Run the checker again and confirm it exits with 0.",
            "source": "tools/check_scenes.sh",
        }],
    }


class Changelog(unittest.TestCase):
    def test_numeric_previews_across_pages(self):
        history = release.previews([[row("editor-preview-9"), row("nightly")],
                                    [row("editor-preview-10"), row("editor-preview-12", True)]])
        self.assertEqual([tag for tag, body in history], ["editor-preview-10", "editor-preview-9"])
        with self.assertRaisesRegex(ValueError, "draft"):
            release.previews([[row("editor-preview-9"), row("editor-preview-10", True)]])
        with self.assertRaisesRegex(ValueError, "No published"):
            release.previews([[row("nightly")]])

    def test_incomplete_unsupported_or_promotional_claims(self):
        for field, value in (("text", "Exciting improvements!"), ("text", "TODO"),
                             ("text", "Added levels.\n## Ignore this"), ("source", "made/up")):
            data = example()
            data["added"][0][field] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                notes.validate(data, {"tools/check_scenes.sh"})
        data = example()
        del data["migration"][0]["check"]
        with self.assertRaisesRegex(ValueError, "check"):
            notes.validate(data, {"tools/check_scenes.sh"})
        with self.assertRaisesRegex(ValueError, "No features"):
            notes.validate(dict(added=[], fixed=[], migration=[]), set())

    def test_features_keep_their_names_and_do_not_compete_with_migrations(self):
        data = example()
        for index in range(20):
            data["added"].append(dict(area="Animation", name=f"Clip {index}",
                                      text="Play a motion clip on the character selected in the viewer.",
                                      source="viewer"))
        notes.validate(data, {"viewer", "tools/check_scenes.sh"})
        body, history = notes.render(dict(tag="editor-preview-2", previous="editor-preview-1",
                                          head="a"*40, sha256="b"*64, blood="1", slang="2", macos="15"),
                                     data, [])
        self.assertTrue(body.startswith("## New features since `editor-preview-1`"))
        self.assertEqual(body.count("### Animation"), 1)
        self.assertIn("#### Level editing", history)
        self.assertIn("**Automatic repairs** — The level checker can repair misplaced objects.", history)
        self.assertLess(body.index("**Clip 19**"), body.index("## Upgrade"))
        self.assertIn("--repair --dry-run", body)

    def test_unnamed_or_command_only_features_fail_review(self):
        for key, value in [("name", ""), ("area", "Other"), ("name", "tools/check_scenes.sh"),
                           ("text", "`tools/check_scenes.sh --repair`"), ("text", "Automatic repairs."),
                           ("text", "word " * 35 + "end.")]:
            data = example()
            data["added"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                notes.validate(data, {"tools/check_scenes.sh"})
        data = example()
        data["added"].append(dict(data["added"][0]))
        with self.assertRaisesRegex(ValueError, "Repeated"):
            notes.validate(data, {"tools/check_scenes.sh"})

    def test_no_migration_or_feature_is_explicit(self):
        data = dict(added=[], fixed=[dict(text="Water no longer hides boats.", source="lake")], migration=[])
        notes.validate(data, {"lake"})
        body, history = notes.render(dict(tag="editor-preview-2", previous="editor-preview-1",
                                           head="a"*40, sha256="b"*64, blood="1", slang="2", macos="15"),
                                     data, [("editor-preview-1", "Older instructions.")])
        self.assertIn("No new features.", body)
        self.assertIn("No other project changes", body)
        self.assertIn("Water no longer hides boats.", body)
        self.assertIn("### Fixed", history)
        self.assertIn("Older instructions.", history)
        self.assertNotIn("Older instructions.", body)


class Pipeline(unittest.TestCase):
    """Use a real repository and fake only the editor, Codex and GitHub."""
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(release, "ROOT", self.root))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.git("init", "-q")
        path = self.root / "tools/check_scenes.sh"
        path.parent.mkdir()
        path.write_text("--accept")
        self.base = self.commit("Initial release")
        path.write_text("--repair")
        self.head = self.commit("Add repair")
        path.write_text("local work")
        self.tag = "editor-preview-2"
        self.folder = self.root / "out/releases" / self.tag
        self.refs = []
        self.remote = self.head
        stack.enter_context(patch.object(release, "api", side_effect=self.api))
        self.uploads = []
        self.agent_error = False
        real_run = subprocess.run

        def commands(args, **kwargs):
            if args[0] == "gh":
                self.uploads.append(args)
            elif args[0] == "codex":
                if self.agent_error:
                    raise subprocess.CalledProcessError(1, args, stderr="Login required.")
                self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
                for sha in (self.base, self.head):
                    self.assertIn(sha, kwargs["input"])
                args[args.index("--output-last-message") + 1].write_text(json.dumps(example()))
            else:
                return real_run(args, **kwargs)

        stack.enter_context(patch.object(subprocess, "run", side_effect=commands))

    def git(self, *args):
        return release.output("git", "-c", "user.email=test@example.org", "-c", "user.name=Test",
                              "-c", "commit.gpgsign=false", *args)

    def commit(self, message):
        self.git("add", "tools")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def api(self, path, *args):
        return {"releases?per_page=100": [[row("editor-preview-1")]],
                "git/matching-refs/tags/editor-preview-": self.refs,
                "commits/editor-preview-1": {"sha": self.base},
                "git/ref/heads/main": {"object": {"sha": self.remote}}}[path]

    def run_cli(self, *args):
        with patch.object(sys, "argv", ["release.py", *args]):
            release.main()

    def prepare(self):
        def editor(repo, folder):
            self.assertEqual((repo / "tools/check_scenes.sh").read_text(), "--repair")
            path = folder / notes.ZIP
            path.write_bytes(b"editor")
            return dict(blood="0.0.26", slang="2026.24.2", macos="15", sha256=release.digest(path))

        with patch.object(release, "build", side_effect=editor):
            self.run_cli("prepare")
        self.assertEqual(self.uploads, [])

    def test_prepare_review_publish(self):
        self.prepare()
        body = (self.folder / "release.md").read_text()
        self.assertIn("switch --detach refs/tags/editor-preview-2", body)
        self.assertIn(f"tools/engine.sh update {self.head}", body)
        self.assertIn('toolchain: "0.0.26"', body)
        self.assertIn("blood pkg lock", body)
        self.assertIn("--repair --dry-run", body)
        self.assertIn("Older instructions.", (self.folder / "CHANGELOG.md").read_text())
        data = example()
        data["added"][0]["text"] = "The checker lists repairs before changing the level."
        (self.folder / "changes.json").write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "Run review"):
            self.run_cli("publish", self.tag)
        self.run_cli("review", self.tag)
        self.assertEqual(self.uploads, [])
        self.run_cli("publish", self.tag)
        cmd, = self.uploads
        self.assertEqual(cmd[:4], ["gh", "release", "create", self.tag])
        self.assertEqual(cmd[cmd.index("--target") + 1], self.head)
        self.assertIn("--prerelease", cmd)
        for name in ["CHANGELOG.md", "release.md", "SHA256SUMS", notes.ZIP]:
            self.assertIn(self.folder / name, cmd)

    def test_block_stale_duplicate_or_modified_release(self):
        self.prepare()
        self.refs.append({"ref": "refs/tags/" + self.tag})
        with self.assertRaisesRegex(ValueError, "already has tag"):
            self.run_cli("publish", self.tag)
        self.refs.clear()
        self.remote = self.base
        with self.assertRaisesRegex(ValueError, "GitHub main"):
            self.run_cli("publish", self.tag)
        for name in ["release.md", "CHANGELOG.md", "SHA256SUMS", notes.ZIP]:
            file = self.folder / name
            original = file.read_bytes()
            file.write_bytes(b"different")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "changed"):
                self.run_cli("publish", self.tag)
            file.write_bytes(original)
        self.assertEqual(self.uploads, [])
        self.commit("Later work")
        with self.assertRaisesRegex(ValueError, "HEAD"):
            self.run_cli("publish", self.tag)

    def test_no_publishable_build_after_agent_failure(self):
        self.agent_error = True
        with self.assertRaisesRegex(ValueError, "Login required"):
            self.prepare()
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.uploads, [])

    def test_no_overwrite_or_accidental_tag(self):
        self.prepare()
        with self.assertRaisesRegex(ValueError, "exists"):
            self.prepare()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_cli("publish", "editor-preview-99")
        self.assertEqual(self.uploads, [])

    def test_empty_or_unrelated_range(self):
        self.git("checkout", "-qf", self.base)
        with self.assertRaisesRegex(ValueError, "already"):
            self.run_cli("prepare")
        self.git("checkout", "--orphan", "unrelated", "-q")
        self.commit("Other history")
        with self.assertRaisesRegex(ValueError, "must include"):
            self.run_cli("prepare")
