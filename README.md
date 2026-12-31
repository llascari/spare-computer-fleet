# Put your spare computers to work

Two old laptops in a cupboard can run your tests and your long calculations while you, or your coding agent, go on working. Here is how: what went wrong for us and the rules that came out of it, a step-by-step setup with a check after each step, and rules for coding agents. A small tool comes along as a working example: one Python file, no server, no cloud, no account.

**This is shared as it is.** I use it in my own lab and change it when I need to. I don't take feature requests, and I may not answer. Copy it, change it, or give it to your agent and have it build your own. If you make something better, you don't need my permission, and you don't need to send it back. Last used by me on Ubuntu, December 2026.

| Read this | For |
| --- | --- |
| [What we learned](docs/lessons.md) | The mistakes that gave false results or took computers down, and the rule that came out of each. Useful with any tool |
| [Build your own](docs/build-your-own.md) | From a spare computer to a first job with a known answer, step by step, with a check after each step |
| [AGENTS.md](AGENTS.md) | For coding agents: what to do alone, and what only a person may do |
| [The skill](skill/compute-fleet/SKILL.md) | To copy into your own projects, so that an agent uses the fleet correctly |
| [Reference](docs/reference.md) | The tool, `fleet`: one job, sweeps, nightly jobs, files |

## The idea

One computer, the one you work at, sends jobs to the others over SSH. Nothing else has to run on them.

```
 your computer                          lab-a   (old laptop)
 ┌───────────────────────────┐   ssh    ┌───────────────────────────────┐
 │ your repository, a commit ├─────────►│ clean checkout of that commit │
 │                           │          │ one job: memory cap, time     │
 │ log, exit status, results │◄─────────┤ limit, low priority           │
 └─────────────┬─────────────┘          └───────────────────────────────┘
               └──────────────────────► lab-b, lab-c ...
```

1. **Jobs run a commit, not your working folder.** The worker gets a clean checkout, so you know what was tested.
2. **Every job has limits:** memory, time, priority. It cannot take the computer down.
3. **A job passes only when it says so itself.** Stopped, out of time or cut off is "did not finish", never "passed".
4. **Each computer has a role.** This is what keeps the peace:

| Role | What it is | Rule |
| --- | --- | --- |
| `worker` | Nobody sits at it | Jobs run whenever they like |
| `bench` | Has instruments or boards attached | No other load while it measures |
| `main` | Somebody works at it | No jobs without asking |

## Doesn't this exist already?

Yes, most of it. If one of these fits you, use it:

- **You want results on pull requests, for a team:** GitHub Actions or GitLab with runners of your own. Know that such a runner executes what others push, inside your network.
- **You have a real cluster or many users:** [Slurm](https://slurm.schedmd.com/).
- **You only want one command on many computers:** [GNU parallel](https://www.gnu.org/software/parallel/) with `--sshlogin`, or [Ansible](https://docs.ansible.com/).
- **Python functions rather than programs:** [Dask](https://docs.dask.org/) or [Ray](https://docs.ray.io/).

What is meant to be useful here is the rest: the lessons, the setup with its checks, and the rules for agents. They hold with any of these tools too.

## What is worth sending away

| Work | Send it? |
| --- | --- |
| Tests that take minutes and need no hardware | Yes |
| Many independent cases: a parameter sweep, simulations, Monte Carlo | Yes, this is where it helps most |
| A few seconds of work | No, sending takes as long |
| One long calculation that cannot be split | Only to free your own computer. It does not get faster |
| Needs a licence, a graphics card or a board that is elsewhere | No |

Before you spread a slow calculation over ten computers, look for a faster way to do it on one. We once replaced a day on four computers with minutes on one.

## What it looks like

```sh
fleet status                                   # who is there, how busy, what is wrong
fleet run -- make test                         # this commit, on the least busy worker
fleet sweep first --vary n=10,100,1000 -- python3 examples/known_answer.py {n}
```

## What you need

- **Your computer and the workers:** Linux with systemd 254 or newer (Ubuntu 24.04, Debian 13, Fedora 39 or newer), git, rsync, SSH. Python 3.11 or newer on yours.
- **The setup script** for a worker knows Debian and Ubuntu. On others, do its [four steps](docs/build-your-own.md#3-prepare-the-worker) by hand.
- Not tried: macOS, Windows, ARM computers such as a Raspberry Pi.

## Is it safe?

**Only for your own code, on your own network, on computers that are yours.** A job runs as your user on the worker and can read and delete what that user can. The limits protect the computer from accidents, not from hostile code. In return:

- workers need no keys and no logins to anything. Keep it that way, and a lost one costs little;
- the tool never uses `sudo` and never asks for a password: it prints the command, and you run it;
- it never accepts an unknown SSH key by itself;
- it opens no port, and nothing on the workers waits for the internet.

## Who made this

Lance Lascari, [RFdude.com LLC](https://www.rfdude.com), with coding agents.

## Licence

[MIT](LICENSE): use it, change it, copy parts into anything.
