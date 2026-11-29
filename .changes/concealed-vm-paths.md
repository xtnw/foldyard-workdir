---
section: Added
bump: minor
experimental: true
---

- **`[machine].concealed = true` keeps your computer's paths out of the VM.** The same checkout,
  worktrees root and from/to-box are mounted at fixed guest paths (`/var/lib/foldyard/mnt/…`), every
  engine/compose/box argument is translated, and `FY_HOST_HOME` is not baked, so neither `/proc` nor
  `podman inspect` nor the VM's own mount table nor a stack container names your directory
  hierarchy. Opt-in and main-only (git's worktree metadata is absolute, so a project with a worktree
  is refused); the default and every old path are unchanged. It closes an information channel, not a
  file boundary: see `docs/security.md` for what it does not cover.
