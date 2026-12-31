# Reference: the `fleet` command

`fleet --help` and `fleet sweep --help` list all options. How to set it up: [build your own](build-your-own.md).

```sh
fleet status                  # load, memory, disk, problems; last night's jobs; sweeps
fleet run -- make test        # this repository's commit, on the least busy worker
fleet run --on lab-a -- 'cd host && ./test.sh'
fleet run --with ../other-repository -- make test    # also puts that one beside it
fleet tools                   # which programs work on which computer, and their versions
fleet run --needs octave -- ./x.sh                   # only where they work
fleet sweep first --vary n=10,100,1000 -- python3 examples/known_answer.py {n}
fleet setup lab-a             # prepare a computer; prints the sudo command for you
```

## One job: `fleet run`

It sends the commit over SSH, runs it in a fresh checkout, prints the output,
returns the exit status, keeps a log in `~/.local/state/fleet/` and removes the
checkout. Changes that are not committed are not part of it; it says so.

- **Limits:** 60 % of the memory without swap, 30 minutes, low priority. `--memory 8G`, `--minutes 90` change them.
- **One at a time:** a worker runs one `fleet run`; the next one waits, and goes before the next case of a sweep.
- **No windows:** a job has no display. Tests that open one use `xvfb-run` (`fleet setup lab-a --set windows` installs it).
- **Ctrl-C, `kill` or closing the terminal** ends the job on the worker too. **But not what the job put into a systemd unit of its own** (`systemd-run --scope`): tie that to the job with `-p BindsTo=<unit of the job>`. After `kill -9`, or if this computer goes off, it runs on there until its time limit. To go on without the terminal: `nohup`, or `fleet sweep ... --background`.
- **"DID NOT FINISH"** means stopped, out of time, out of memory or cut off. It is never a pass; run it again.

## Parameter sweeps

For work that splits into independent cases, such as a field simulation at each
of 200 geometries:

```sh
fleet sweep patch --needs octave --threads 4 --memory 8G --minutes 120 --background \
    --vary width=36:40:0.5 --vary height=0.8,1.6 -- octave-cli patch.m {width} {height}
fleet status                  # done, failed, running, minutes left
```

Commit first: the workers get the commit, not your working copy. `--jobs FILE`,
with one shell command on each line, replaces `--vary` for lists that are not a
grid. Each case:

- runs in the repository's folder, with its own `$FLEET_OUT` for results and
  `$FLEET_THREADS` for programs that have a thread option;
- must **end with an error when its result is doubtful** (not converged, no
  field, no peak). "ok" only means exit status 0;
- comes back to `~/.local/state/fleet/sweeps/<name>/<job>/`. `index.csv` there
  has one line for each case: status, computer, time, parameters;
- must **not name its own files `result.json` or `output.log`**: `fleet` writes
  the status and the output of the case there, over yours.

What manages itself:

| Event | What happens |
| --- | --- |
| A computer is slower or smaller | It gets fewer cases: places follow from threads and memory, and each free place takes the next case |
| A computer goes away | Its cases run elsewhere; it joins again when it is back |
| A case needs too much memory or time | It ends alone, as `memory` or `timeout`. The others go on |
| The first five cases all fail | The sweep stops: it is the script, not the cases |
| This computer restarts, or you stop the sweep | The same command again does only what is missing. `--again` repeats failed cases too |
| Another commit or another program version | Refused: one table must not mix them |
| `fleet run`, or the nightly tests, wants a worker | It goes next, then the sweep continues |

The computer that starts the sweep must stay on. It does almost no work, so an
idle worker can be that computer. Try three cases before 300, and look at one
result. [`known_answer.py`](../examples/known_answer.py) is a complete case: a
pattern to copy.

**Without `--needs` nothing checks the versions** of the programs on the workers.
Name the ones that make your results.

## Programs

`fleet tools` starts each program of [`tools.toml`](../tools.toml) and shows its
version; `-` is absent, `BROKEN` is there but does not start. Private or extra
ones go in `~/.config/fleet/tools.toml`, in the same form.

A program without a distribution package can go below the home folder of a worker,
without root: copy it with `rsync` to the same path, and put a link in
`~/.local/bin`, where jobs find it.

## Every night

`fleet nightly` runs the jobs of `~/.config/fleet/nightly.toml`
([example](../nightly.example.toml)) and keeps the last result of each. Choose one
computer to start it, normally the main one:

```sh
cp -n nightly.example.toml ~/.config/fleet/nightly.toml   # then fill it in
mkdir -p ~/.config/systemd/user
cp fleet-nightly.service fleet-nightly.timer ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now fleet-nightly.timer
```

`fleet status` then ends with one line for each job: passed or failed, when, which
commit, and since when it fails. **It also says when a job never ran or has not run
for 36 hours**, because silence looks like success. If the computer was off at that
hour, the timer runs the job at the next start. Nothing is sent anywhere: an agent
reads the result at the start of a session and reports it.

## Files

| Where | What |
| --- | --- |
| `~/.config/fleet/hosts.toml` | The computers: alias, real name, roles. Private; [example](../hosts.example.toml) |
| `~/.config/fleet/tools.toml`, `nightly.toml` | Your own programs, and the jobs of the night |
| `~/.local/state/fleet/` | On your computer: logs, results of the night, `sweeps/<name>/` |
| `~/fleet/` on a worker | `repos/` (commits that it got), `runs/` (checkouts, removed after each job), two lock files. May be deleted when nothing runs. **`repos/` is never cleaned up by itself:** it keeps one copy for each repository name, with every commit that was sent, so a script that makes repositories with new names fills it. Give them one fixed name |

## Decisions

- **SSH from one computer, not a CI service.** A runner in your network would run
  code from anyone who can push to the repository, and needs a login on each
  worker. Think again when others need to see results on their pull requests; then
  give it an account and a computer of its own.
- **The ordinary login account, without passwordless sudo.** Jobs are your own
  code. For code from others use a separate account, or better a virtual machine.
- **One file, only Python's standard library.** It can be read in one sitting.
