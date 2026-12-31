# What we learned

Each rule here comes from something that went wrong. They hold for any tool.

## Results that looked right and were not

- **"Stopped" was reported as success.** systemd calls a unit that somebody stopped a success, and it expands `${...}` in a command before the shell sees it. Both gave a false "passed". *Rule: count only an exit status that the job itself printed. No line, no pass.*
- **"Installed" is not "works".** After a system upgrade one program was there on three computers and started on none: its libraries had new versions. *Rule: start each program to see its version; do not look for the file.*
- **"Works" is not "calculates correctly".** A simulation whose source missed the mesh by a rounding error gave an empty field and only a warning. *Rule: test each installation, and each new script, on a case with a known answer.*
- **"ok" only means that the program ended without an error.** *Rule: a job checks its own result and ends with an error when it is doubtful. Then compare a few good ones with another method.*
- **A skipped test looks like a passed one** in the last line of the output. *Rule: read the number of skipped tests; send tests to a computer that has what they need.*
- **Two versions of a program in one table** hide the difference you are looking for, or make one. *Rule: write the versions down with the results, and refuse to mix.*
- **Silence looks like success.** A nightly job that has not run for a week reports nothing. *Rule: say loudly when something did not run.*

## Computers that went down

- **One job took all memory**, and the system killed other programs to save itself, for example an editor with everything that ran in it. *Rule: a memory limit for each job, without swap; and all limits together stay below the memory of the computer.*
- **Libraries start a thread for each core, and each thread takes memory.** Ten jobs with twenty threads each are slower than ten with one, and may fail in ways that a program swallows. *Rule: say how many threads a job may use (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`).*
- **Temporary folders can be in memory.** Then results fill it up, and a restart deletes them. *Rule: results go to a disk, and then to the computer that asked.*
- **Load disturbs measurements.** Samples that were lost because of a busy processor or USB port looked like a fault of the board. *Rule: nothing else runs on a bench while it measures.*

## Before you start a large run

- **First look for a faster method.** A day-long run was once replaced by a direct substitution that took minutes, after somebody else had reviewed the method. More computers multiply the cost of a wrong idea.
- **Repeated failures are often one bug**, not many hard cases. If the first five cases fail, stop.
- **Try three cases**, among them the slowest kind, and estimate the whole from them.
- **A clean computer finds what your own hides.** The first full test run on a worker failed 91 tests: a library was installed on every workstation, and missing in the setup script.

## Keeping it safe

- **Workers get work, and should have nothing else.** They need no GitHub login and no keys to other computers. Look what is on an old computer before it becomes a worker.
- **Never accept a changed SSH key to make an error go away.** It is a reinstalled computer or somebody else's. Only its own screen can tell.
- **An agent never gets the password.** It writes a script that shows its changes first; a person runs it.
- **Real names stay out of shared text.** Host names and addresses describe your network. Use aliases everywhere; keep the real ones in one file outside Git.
- **To start work from outside, open no port.** Use something that connects outwards, and treat that login like a key to the whole lab.
