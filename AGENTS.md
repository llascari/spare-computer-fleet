# For coding agents

**Setting up a fleet for somebody:** follow [docs/build-your-own.md](docs/build-your-own.md) in its order, with its check after each step. Read [docs/lessons.md](docs/lessons.md) before you write a tool of your own.

## What you may do alone

- Ask which computers there are, and which of them nobody uses. Write `~/.config/fleet/hosts.toml` from the answer.
- Run `fleet status`, `fleet tools`, and `fleet setup <alias>`, which only shows what would change.
- Send tests and sweeps to computers with the role `worker`.
- Stop jobs that you started yourself, by name.

## What a person does

- Compare SSH fingerprints. Never accept a new or changed key, and never turn that check off.
- Run anything with `sudo`. Give the one command and what it changes; never ask for the password, and never suggest `sudo` without one.
- Decide that a computer becomes a worker. Never send jobs to `main` or `bench` without asking.
- Decide to open anything to the internet.
- Agree before you stop a job or delete a file that you did not make.

## How to report

- Alias, commit, what ran, the result, and the number of skipped tests. Use aliases only: no real computer names, addresses or home folders in anything that is shared.
- "Did not finish", `timeout`, `memory` and `lost` are not results. Say how many there were, before the good ones.
- "3 of 3 ok" says that the programs ended well. Say what you compared the numbers with.

## Changing this repository

- `python3 -m unittest discover -s tests` must pass; it needs no second computer. Try a change to jobs on a real worker too, and make a job fail on purpose.
- Only Python's standard library. Keep the tool in one file.
