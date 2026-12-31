# Build your own

From a spare computer to a first job with a known answer. Each step ends with a check; do not go on before it is right. About an hour for the first worker, most of it waiting for updates.

**With an agent:** give it this page and [AGENTS.md](../AGENTS.md). Steps marked **you** are for a person: they need a password, or eyes on another screen.

## 1. Choose the computers

An old one does not need to be fast, only free and on. Memory matters more than speed: 16 GB runs most things. A laptop is a good worker: it is quiet and rides out a short power cut. It will always be plugged in, so set a charge limit in its firmware if it has one, and give it air.

Give each an **alias**: `lab-a`, `lab-b`. Use only the alias in documents, commits and chats; the real name stays in one private file.

**Check:** nobody will miss this computer when it is busy all night. If somebody will, it is a `main`, not a worker.

## 2. Reach it over SSH (**you**)

On the worker, install the SSH server (`openssh-server` on Debian and Ubuntu), and create the same user name as on your own computer if you can. Then, from your computer:

```sh
ssh <host>            # the first time it shows a fingerprint
ssh-copy-id <host>    # from now on with a key
```

Compare the fingerprint with the one on the **worker's own screen**: `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. This is the only moment at which you can know that it is the right computer.

If your key has a passphrase, load it into your SSH agent. The tool cannot type it.

**Check:** `ssh -o BatchMode=yes <host> true` says nothing and asks nothing.

## 3. Prepare the worker

Install the tool on your computer, from the root of this repository:

```sh
mkdir -p ~/.local/bin ~/.config/fleet
ln -s "$PWD/fleet" ~/.local/bin/
cp -n hosts.example.toml ~/.config/fleet/hosts.toml      # then fill it in
fleet setup lab-a
```

`setup` copies [`worker-setup.sh`](../worker-setup.sh) there, shows what it would change, changes nothing, and prints a command with `sudo`. **You** read the script and run that command. It does four things:

1. installs git, rsync, compilers and Python's venv, and the packages that you ask for (below);
2. lets your services run when you are not logged in (`loginctl enable-linger`);
3. stops the computer from sleeping, also with the lid closed;
4. with `--bench` only, for a computer with something connected: gives you access to serial ports and USB.

Programs that only some jobs need come in sets: `fleet setup lab-a --set windows`. The script has two, as examples from our lab. Change them at its top, or name single packages: `fleet setup lab-a ngspice octave`.

| For | Packages (Debian, Ubuntu) | |
|---|---|---|
| Tests that open windows, on a display that nobody sees | `python3-tk xvfb` | `--set windows` |
| Programming and debugging microcontroller boards, such as STM32, over USB | `openocd stlink-tools` | `--set boards` |
| Circuit simulation and calculations | `ngspice octave` | by name |
| Simulating digital logic | `iverilog verilator` | by name |
| Software-defined radio | `gnuradio` | by name |

Programs that need another source or a licence are not for this script: let the project that uses them install them.

`sudo bash worker-setup.sh --undo` takes back the settings of steps 2 and 3. Installed packages and group memberships stay.

**Check:** `fleet setup lab-a` again says "Nothing to change", and `fleet status` shows the worker without a warning.

## 4. A first job with a known answer

```sh
fleet sweep first --vary n=10,100,1000 -- python3 examples/known_answer.py {n}
```

It calculates an area that is exactly 2, in three cases, each on a free place of any worker.

**Check:** it says "3 of 3 ok". Open `~/.local/state/fleet/sweeps/first/index.csv`, and the `area.json` of the case `n=1000`: the area is 2.0000008.

## 5. See it fail

A tool that reports success is only worth something if it also reports failure. Try all three, in this repository:

```sh
fleet run -- false                                    # FAILED
fleet run --minutes 1 -- sleep 300                    # DID NOT FINISH, after a minute
fleet sweep big --memory 200M --vary n=1 -- "python3 -c 'x = bytearray({n} * 10**9)'"     # memory
```

**Check:** none of them says "passed" or "ok", and `fleet status` shows the worker unharmed.

## 6. Your own work

- **Tests:** `fleet run -- <your test command>` in your repository. The first run on a clean computer often fails, because something was installed on yours and never written down. That is a real finding: write it down.
- **A sweep:** make your program take its case from the command line, write into `$FLEET_OUT`, and **end with an error when its result is doubtful**. Run three cases before three hundred, and look at one result yourself.
- **More programs:** describe them in `~/.config/fleet/tools.toml` ([the form](../tools.toml)), and see with `fleet tools` where they really start.
- **Every night:** [a timer](reference.md#every-night), so that you find a broken test in the morning and not in a month.

## 7. Tell your agent

Copy [the skill](../skill/compute-fleet/SKILL.md) to where your agent looks for them, for example `.claude/skills/compute-fleet/` in a project. Or put these lines in your `AGENTS.md`:

> Tests of minutes and calculations with many cases do not run on this computer. Use `fleet`: `fleet status`, `fleet run -- <command>`, `fleet sweep`. Commit first. A job that did not finish is not a pass. Never run `sudo` and never use a computer with the role `main` or `bench` without asking.

## If you build the tool yourself

You may want another language, another queue, or ten lines of shell. Whatever it is, keep these:

| It must | Because |
| --- | --- |
| Run a named commit in a fresh checkout | Otherwise nobody knows what was tested |
| Take success only from a line that the job itself printed at its end | Services, pipes and SSH report "0" for jobs that were stopped |
| Limit memory, swap off, and time, for each job | One job must not take the computer and all others with it |
| Let jobs wait for each other on a worker | Two test runs at once disturb each other's timing |
| Copy a result beside its place, then rename it | Half a file must never look like a result |
| Continue where it stopped, and refuse to mix versions in one table | Long work gets interrupted, and programs get updated |
| Refuse unknown SSH keys, passwords and `sudo` | It runs without anybody watching |

The [tool](../fleet) does all of these in under 800 lines, and [its tests](../tests/test_fleet.py) run a whole sweep without a second computer.
