# ADR-0038 — The box's checkout can live at the image's WORKDIR

- **Status:** Accepted (2026-11-29) — implemented (`config.box_workdir`, `box._up`, the
  `workdir` key). Opt-in; the default is the host layout
- **Sources:** [ADR-0014](./0014-consumer-supplied-box-image.md) (the image contract),
  [ADR-0004](./0004-one-machine-worktrees-as-compose-projects.md) and
  [ADR-0033](./0033-a-to-box-and-a-from-box-beside-the-checkout.md) (the same-path invariant),
  [ADR-0021](./0021-per-kernel-git-index-split.md) (the box git), `src/foldyard/box.py`

## Context

A devcontainer-style image says where its project belongs: `WORKDIR /workspace` is the
directory the image's own tooling, caches and shell expect. foldyard mounts the checkout at its
path on your computer and creates the box with `podman run -w <that path>`, so the image's
`WORKDIR` is never used. A shell starts at `/home/<you>/projects/<repo>`, the tools that were
configured for `/workspace` look at an empty directory, and — the reason this ADR exists — the
box's working directory and mount names carry your computer's directory hierarchy.

The same-path invariant is load-bearing: `FOLDYARD_CHECKOUT`, the box's git shim and hooks,
`fy box exec`, agents, VS Code's folder, the warmup/doctor/bootstrap scripts and the transcript
bind all use the checkout path. Moving only `-w` would leave every one of them pointing at a
directory the box does not mount.

## Decision

**`[box].workdir` chooses where the checkout lives INSIDE the box.** It is opt-in and defaults to
`"host"` (today's behaviour, byte for byte).

- `"host"` — the checkout at its path on your computer. The default.
- `"image"` — the image's effective `WORKDIR`, read by the existing image probe (`pwd -P` inside a
  throwaway container, so the path is proven to exist). An image with no `WORKDIR` (or `/`)
  falls back to `"host"`.
- an absolute path — mount the checkout there, for images that declare none.

One value object (`BoxPaths`) carries the host and box names; every box-side path is derived from
it: the bind destination, `-w`, the shadow volumes, `FOLDYARD_CHECKOUT`,
`FOLDYARD_ENV_OVERRIDE`, the bootstrap, warmup, doctor, git-hooks and staged-wheel paths. Host-side
operations (CA/wheel staging, transcript sources, build contexts, git) keep the host path. A
running box is read through its baked `FOLDYARD_CHECKOUT`, so boxes created before this ADR keep
working; a box whose layout no longer matches says so and asks for `fy box recreate`.

A mount at the image's path replaces whatever the image had there, so a path that is a system root
or that covers/sits inside one of foldyard's own mounts (the box HOME's volumes, `/opt/fy-tools`,
the CA, the engine socket, the caches) is refused by name before anything is created.

**Worktrees are deliberately out of scope.** A worktree's `.git` file and git's admin files name
absolute paths on your computer; a worktree box therefore keeps the host layout. A main box at an
image `WORKDIR` mounts no worktrees root and no crossmask — each sibling has its own box — and
`fy worktree add|remove` in it is refused with the reason. The box's own checkout still works.

**This is not a concealment feature.** `FY_HOST_HOME` and every other host-path hint stay exactly
as they are; whether a box should see no host paths at all is a separate, opt-in machine decision
(ADR-0039).

## Consequences

- A devcontainer image works as written: the project is at `/workspace`, `fy box shell` starts
  there, and its tooling's paths are the image's.
- The box's env and scripts change together with the mount, so nothing in the box is left pointing
  at a path it does not have.
- Adopting `workdir` on a running box requires `fy box recreate`; the already-up path says so.
- A worktree box ignores the setting (with a line saying why). A main box with registered worktrees
  loses their visibility until they have boxes of their own.
- The default is unchanged: a project that writes no `workdir` gets exactly the old commands.

## Rejected alternatives

- **Remove `-w` and let the image's WORKDIR win.** The checkout is not mounted there, so the box
  starts in an empty directory.
- **Mount the checkout at both paths.** The host path stays a name in the box, the two copies can
  drift in a reader's head, and the reason for the setting (a clean `/workspace`) is not achieved.
- **Follow the image unconditionally.** It would move every existing project's box at its next
  recreate, with no way to keep the old layout. Opt-in keeps the change a choice.
- **Translate worktree boxes too.** git's absolute `gitdir:` metadata cannot be satisfied from a
  moved checkout without rewriting your computer's `.git`; a separate decision (and shadowed
  metadata) would be needed.
