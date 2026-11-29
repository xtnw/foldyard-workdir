# ADR-0039 — Concealed VM paths (opt-in)

- **Status:** Accepted (2026-11-29) — experimental (`[machine].concealed`); opt-in, the default is
  unchanged
- **Sources:** [ADR-0001](./0001-rootless-podman-vm-isolation-boundary.md) (the VM boundary),
  [ADR-0004](./0004-one-machine-worktrees-as-compose-projects.md) and
  [ADR-0033](./0033-a-to-box-and-a-from-box-beside-the-checkout.md) (same host/guest path),
  [ADR-0022](./0022-host-runs-the-adopted-config.md) (compose in the VM),
  [ADR-0038](./0038-the-box-checkout-at-the-images-workdir.md) (the box's own path view),
  `src/foldyard/vmpaths.py`, `src/foldyard/machine.py`, `src/foldyard/box.py`

## Context

The VM is the boundary: it mounts your repo and nothing else, and a box that holds its engine socket
can reach what the VM user can read — which is the point. But the mounts are at your paths on your
computer, so the **names** leak. `/proc/1/mounts` and `/proc/<pid>/mountinfo` in the VM,
`podman inspect <box>` (the `-v` source strings), the VM's mount table read through the socket, and
the stack containers all carry `/home/<you>/projects/<repo>`. An intruder who cannot open your files
still learns your user name, your project layout and your other checkouts, and has a path to name
for anything that later depends on one.

Mounting at fixed guest paths was the obvious fix, but the same-path invariant is load-bearing
today: compose requests carry host paths (the client runs in the VM), builds use a host context, the
box's `-v` sources and its baked env name the checkout, the to-box/from-box are host paths, and
worktree git metadata contains absolute host paths.

## Decision

**`[machine].concealed = true` mounts the same host directories at fixed guest paths and translates
every path that crosses into the VM.** It is opt-in; without it nothing changes.

- **The mount set** is the same four host locations, at
  `/var/lib/foldyard/mnt/{repo,worktrees,from-box,to-box}` (`vmpaths.py`). The host's Lima
  `location` is unchanged — only the guest `mountPoint` moves. What mountinfo shows is the VM's own
  share tags and devices (`virtiofs`, `mount0`, `9p`), not a host path.
- **Translation at the boundary, in one place per crossing.** `vmpaths.View` maps the four roots and
  is applied to: `guestcompose.request` (argv, cwd, env — so every compose call and every
  `podman build` the VM runs), the box create's `-v` sources (including the proxy CA and the
  transcript slots from the plugins' `box_args`), `ENV_FROM_BOX`/`ENV_TO_BOX`, and the machine's
  mount set. Paths outside the four roots are left alone (the engine socket, named volumes); a path
  that is one of your computer's but not one of the roots is a bug in the caller, not a translation.
- **The box itself** uses ADR-0038's view: the checkout is at the image's WORKDIR (or `/workspace`
  when the image declares none), never at your path. `[box].workdir = "host"` with concealed is
  refused. `FY_HOST_HOME` is not baked.
- **Main-only.** A worktree's `.git` file and git's admin files name absolute host paths; with the
  fixed mounts, git in the VM cannot resolve them. A project with a worktree (registered or found
  under `main/.git/worktrees`) is refused, and `fy worktree add` is refused while concealed is on.
  Worktrees get their own answer later (relative gitdirs or shadowed metadata).
- **Verification.** The host-side `fy verify` reads the VM's mount table and now sees fixed paths;
  the host-home row still runs with the real home. The in-box `fy verify` has no `FY_HOST_HOME` to
  name and reports its host-home row **unproven** (`WARN`), never a pass. The host-tier leak audit
  checks the box's `inspect`, `/proc/*/mountinfo|mounts`, env and the stack for the host path; with
  concealed off the same audit finds it (the negative control).

## Consequences

- The box cannot learn your directory hierarchy from what foldyard mounts or bakes. What it can
  reach is unchanged: the repo, the to-box/from-box, the engine socket.
- Changing `concealed` is a mount-point change: `fy machine recreate` (and a new box). A running
  VM/box says so.
- Consumer recipes that call `podman`/compose **on your computer with host paths** no longer work
  under concealed: the VM doesn't have those paths. foldyard's own verbs translate; a consumer's
  shell should go through `fy` (compose already runs in the VM since 0.16.0).
- State from before the switch (shell history, old transcripts/sessions, cache metadata) can still
  name host paths. A concealed box should start that state fresh (a layout-keyed volume or a cleaned
  slot); the audit names what it finds.
- The packaged generic box is unaffected: the default (`concealed = false`) keeps every mount and
  env var as before.

## Rejected alternatives

- **Mask `/proc/self/mountinfo`.** It is per-namespace kernel data: `/proc/1/mountinfo`, other pids,
  `/proc/thread-self`, `/proc/self/mounts` and `/etc/mtab` all show it; a bind of `/dev/null` is
  bypassable and breaks tools. The data has to not be there.
- **Change only the box's `-v` sources (VM aliases).** The VM's own mount table and `/proc/1/mounts`
  still name the host paths, and the box can read them through its socket.
- **Move the VM's mounts with no translation.** Every compose `-f`, build context and box `-v`
  source points at the host path; the same-path invariant is why they work today.
- **Make it the default.** It breaks consumer recipes that pass host paths to the engine, and
  worktrees are not solved. Opt-in is what can ship before those have answers.
