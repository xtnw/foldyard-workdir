---
section: Added
bump: minor
---

- **`[box].workdir` puts the checkout where your image expects it.** A devcontainer-style image
  that says `WORKDIR /workspace` can now have the project there: `workdir = "image"` mounts the
  checkout at the image's own `WORKDIR` (or an absolute path you name), starts the box there, and
  moves the baked paths, the warmup/bootstrap/doctor steps and `fy box exec` with it. The default
  stays `"host"` — a project that sets nothing gets exactly the old layout. Worktree boxes keep
  the host path for now, because git's worktree metadata names absolute paths.
