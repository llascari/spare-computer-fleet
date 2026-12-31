"""Tests of the fleet command. They use stand-ins for ssh and systemd, so they need no second computer.

    python3 -m unittest discover -s tests
"""
import csv
from importlib.machinery import SourceFileLoader
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Fleet(unittest.TestCase):
    def test_setup_script_without_root_only_reports(self) -> None:
        script = ROOT / "worker-setup.sh"
        done = subprocess.run(["bash", script, "no-such-package-x"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("no-such-package-x", done.stdout)
        self.assertIn("Nothing was changed", done.stdout)
        self.assertEqual(subprocess.run(["bash", script, "--oops"], capture_output=True).returncode, 2)

    def test_setup_script_knows_its_sets(self) -> None:
        with tempfile.TemporaryDirectory() as folder:  # A dpkg-query that finds nothing: every package is missing.
            (Path(folder) / "dpkg-query").write_text("#!/bin/sh\nexit 1\n")
            (Path(folder) / "dpkg-query").chmod(0o755)
            environment = {**os.environ, "PATH": folder + ":" + os.environ["PATH"]}

            def show(*words: str) -> subprocess.CompletedProcess:
                return subprocess.run(["bash", ROOT / "worker-setup.sh", *words], env=environment, capture_output=True, text=True)

            self.assertNotIn("openocd", show().stdout + show("--bench").stdout)
            both = show("--set", "boards", "--set", "windows", "extra-x").stdout
            for package in ("git", "openocd", "xvfb", "extra-x"):
                self.assertIn(package, both)
            for wrong in (["--set"], ["--set", "nonsense"]):
                self.assertEqual(show(*wrong).returncode, 2)
                self.assertIn("boards", show(*wrong).stderr)

    def test_unknown_or_missing_computers(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            hosts = Path(folder) / "hosts.toml"
            environment = os.environ | {"FLEET_HOSTS": str(hosts)}
            command = [ROOT / "fleet", "setup", "lab-z"]
            self.assertIn("hosts.example.toml", subprocess.run(command, env=environment, capture_output=True, text=True).stderr)
            hosts.write_text((ROOT / "hosts.example.toml").read_text())
            self.assertIn("lab-z is not in", subprocess.run(command, env=environment, capture_output=True, text=True).stderr)

    def test_nightly_is_loud_when_nothing_ran(self) -> None:
        with tempfile.TemporaryDirectory() as home:
            settings = Path(home, ".config/fleet")
            settings.mkdir(parents=True)
            (settings / "hosts.toml").write_text("[hosts]\n")
            work = Path(home, "work")
            subprocess.run(["git", "init", "-q", work], check=True)
            (settings / "nightly.toml").write_text(f'[jobs.demo]\nfolder = "{work}"\non = "lab-a"\ncommand = "true"\n')
            environment = {key: value for key, value in os.environ.items() if key != "FLEET_HOSTS"} | {"HOME": home}

            def fleet(action):
                return subprocess.run([ROOT / "fleet", action], env=environment, capture_output=True, text=True)

            self.assertIn("nightly demo: NEVER RAN", fleet("status").stdout)
            self.assertEqual(fleet("nightly").returncode, 1)  # There is no origin to fetch from.
            shown = fleet("status").stdout
            self.assertIn("nightly demo: DID NOT RUN", shown)
            self.assertIn("last passed never", shown)
            results = Path(home, ".local/state/fleet/nightly.json")
            old = json.loads(results.read_text())
            old["demo"] |= {"outcome": "passed", "finished": "2026-01-01T02:30:00"}
            results.write_text(json.dumps(old))
            self.assertRegex(fleet("status").stdout, r"nightly demo: NO RUN for \d+")

    def test_values_are_exact_and_include_the_end(self) -> None:
        fleet = SourceFileLoader("fleet", str(ROOT / "fleet")).load_module()
        self.assertEqual(fleet.values("0.1:0.4:0.1"), ["0.1", "0.2", "0.3", "0.4"])
        self.assertEqual(fleet.values("30:20:-5"), ["30", "25", "20"])
        self.assertEqual(fleet.values("a,b"), ["a", "b"])
        with self.assertRaises(SystemExit):
            fleet.values("1:5:-1")

    def test_sweep(self) -> None:
        """A whole sweep, with stand-ins for ssh and systemd-run that run everything here."""
        with tempfile.TemporaryDirectory() as home:
            programs, project = Path(home, "bin"), Path(home, "project")
            (programs).mkdir()
            Path(programs, "ssh").write_text(
                '#!/bin/sh\nwhile :; do case $1 in -o) shift 2;; -*) shift;; *) break;; esac; done\nshift; cd; exec sh -c "$*"\n')
            Path(programs, "systemd-run").write_text('#!/bin/sh\nwhile [ "$1" != env ]; do shift; done\nexec "$@"\n')
            Path(programs, "systemctl").write_text("#!/bin/sh\n")
            for file in programs.iterdir():
                file.chmod(0o755)
            settings = Path(home, ".config/fleet")
            settings.mkdir(parents=True)
            (settings / "hosts.toml").write_text('[hosts.lab-a]\nssh = "a"\nroles = ["worker"]\n[hosts.lab-b]\nssh = "b"\n')
            (settings / "tools.toml").write_text(
                '[tools.good]\nprogram = "sh"\nversion = "echo 1.2"\n[tools.bad]\nprogram = "sh"\nversion = "false"\n'
                '[tools.absent]\nprogram = "no-such-program"\nversion = "echo 1"\n')
            environment = {key: value for key, value in os.environ.items() if not key.startswith(("FLEET_", "GIT_"))}
            environment |= {"HOME": home, "PATH": f"{programs}:{os.environ['PATH']}"}

            def call(*command, code=0) -> str:
                done = subprocess.run(command, cwd=project, env=environment, capture_output=True, text=True, timeout=120)
                self.assertEqual(done.returncode, code, done.stdout + done.stderr)
                return done.stdout + done.stderr

            def commit(text: str) -> None:
                (project / "case.sh").write_text(text)
                call("git", "add", "-A")
                call("git", "-c", "user.name=x", "-c", "user.email=me@example.com", "commit", "-qm", "x")

            fleet = str(ROOT / "fleet")
            project.mkdir()
            call("git", "init", "-q")
            commit('echo "$1" > "$FLEET_OUT/value"; [ "$1" != 2 ] || [ -e ~/repaired ]\n')

            shown = call(fleet, "tools", "good", "bad", "absent")
            self.assertRegex(shown, r"good +1\.2")
            self.assertRegex(shown, r"bad +BROKEN")
            self.assertRegex(shown, r"absent +-")
            self.assertIn("left out", call(fleet, "sweep", "s", "--needs", "bad", "--vary", "n=1,2", "--", "true {n}", code=1))

            sweep = (fleet, "sweep", "s", "--needs", "good", "--memory", "100M", "--vary", "n=1:3:1", "--vary", "w=a b,c",
                     "--", "sh", "case.sh", "{n}", "{w}")
            self.assertIn("4 of 6 ok, NOT COMPLETE: 2 failed, 0 not run", call(*sweep, code=1))
            out = Path(home, ".local/state/fleet/sweeps/s")
            rows = list(csv.DictReader((out / "index.csv").open()))
            self.assertEqual([(row["n"], row["w"], row["status"]) for row in rows],
                             [("1", "a b", "ok"), ("1", "c", "ok"), ("2", "a b", "failed"), ("2", "c", "failed"), ("3", "a b", "ok"), ("3", "c", "ok")])
            self.assertEqual({(out / row["job"] / "value").read_text().strip() for row in rows}, {"1", "2", "3"})
            self.assertIn("0 of 6 jobs to do", call(*sweep, code=1))
            Path(home, "repaired").touch()
            self.assertIn("2 of 6 jobs to do", call(*sweep[:3], "--again", *sweep[3:]))
            self.assertIn("sweep s: 6 of 6 ok", call(fleet, "status"))
            self.assertEqual(list(Path(home, "fleet/runs").iterdir()), [])
            commit("true\n")
            self.assertIn("other commits", call(*sweep, code=1))
            quoted = call(fleet, "sweep", "q", "--memory", "100M", "--vary", "n=5", "--", "echo '{n}' \"it's $FLEET_THREADS\"")
            self.assertIn("1 of 1 ok", quoted)
            self.assertEqual(next(Path(home, ".local/state/fleet/sweeps/q").glob("*/output.log")).read_text(), "5 it's 1\n")

    def test_a_closed_terminal_stops_the_job_and_nohup_does_not(self) -> None:
        for ignored in (False, True):
            with self.subTest(nohup=ignored), tempfile.TemporaryDirectory() as home:
                programs, project = Path(home, "bin"), Path(home, "project")
                programs.mkdir()
                project.mkdir()
                Path(programs, "ssh").write_text(
                    '#!/bin/sh\nwhile :; do case $1 in -o) shift 2;; -*) shift;; *) break;; esac; done\nshift; cd; exec sh -c "$*"\n')
                Path(programs, "systemd-run").write_text('#!/bin/sh\nwhile [ "$1" != env ]; do shift; done\nexec "$@"\n')
                Path(programs, "systemctl").write_text('#!/bin/sh\necho "$@" >> ~/systemctl.log\n')
                for file in programs.iterdir():
                    file.chmod(0o755)
                Path(home, ".config/fleet").mkdir(parents=True)
                Path(home, ".config/fleet/hosts.toml").write_text('[hosts.lab-a]\nssh = "a"\nroles = ["worker"]\n')
                environment = {key: value for key, value in os.environ.items() if not key.startswith(("FLEET_", "GIT_"))}
                environment |= {"HOME": home, "PATH": f"{programs}:{os.environ['PATH']}"}
                for command in (["init", "-q"], ["-c", "user.name=x", "-c", "user.email=me@example.com", "commit", "-q", "--allow-empty", "-m", "x"]):
                    subprocess.run(["git", *command], cwd=project, env=environment, check=True)
                job = subprocess.Popen([ROOT / "fleet", "run", "--on", "lab-a", "--", "touch ~/started; sleep 4; echo end"], cwd=project, env=environment,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN if ignored else signal.SIG_DFL))
                until = time.monotonic() + 30
                while not Path(home, "started").exists() and time.monotonic() < until:
                    time.sleep(0.05)
                job.send_signal(signal.SIGHUP)
                shown = job.communicate(timeout=60)[0]
                self.assertEqual(job.returncode, 0 if ignored else 128 + signal.SIGHUP, shown)
                self.assertEqual("passed" in shown, ignored, shown)
                self.assertIn("stop fleet-project-", Path(home, "systemctl.log").read_text())
                self.assertEqual(list(Path(home, "fleet/runs").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
