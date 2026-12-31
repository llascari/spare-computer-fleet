---
name: compute-fleet
description: "Run a project's tests, or many independent calculations, on spare Linux computers over SSH with the `fleet` command. Use before a test run of minutes, a parameter sweep or a simulation with many cases, and when collecting results or looking at last night's jobs."
---

# Compute fleet

`fleet status` shows the computers. If the command is missing, say so and run the work here, or offer to set a fleet up.

1. **Is it worth it?** Seconds: run it here. Before a run of hours, look for a faster method, and time three cases, among them the slowest kind.
2. **Commit first.** Workers get a commit, not the working folder. Do not commit only for this without the owner's agreement.
3. **Which command?**
   - Tests: `fleet run -- <command>`
   - Many independent cases: `fleet sweep <name> --needs <programs> --vary a=1:5:1 -- <command> {a}`. The same command again resumes. With `--background`, tell the owner that `fleet status` shows the progress.
4. **Write cases that can fail.** Each one writes into `$FLEET_OUT` (not as `result.json` or `output.log`, which `fleet` uses), uses `$FLEET_THREADS` threads, and ends with an error when its result is doubtful.
5. **Compare one case with a known answer** before you start them all.
6. **Read the whole result:** failed, timeout, memory and skipped, not only the good ones. "Did not finish" is not a pass.

Never: run `sudo` or ask for a password; accept a new or changed SSH key; use a computer with the role `main` or `bench` without asking; stop jobs of others; write real computer names into anything that is shared.
