"""``[machine].concealed``: the VM's fixed guest paths, and the host↔guest translation they need.

By default the VM mounts your checkout, its worktrees root and foldyard's two directories AT
THEIR HOST PATHS. That is convenient — every engine call, compose file and `-f` resolves the
same way on both sides — but it also puts your directory hierarchy in the VM, where anything
holding the engine socket can read it (`/proc/1/mounts`, `podman inspect`, a bind of `/`).

With ``concealed = true`` the same host directories are mounted at fixed guest paths under
:data:`ROOT`. The host side keeps using host paths for its own file work; every argument that
crosses into the VM (engine argv, compose requests, box ``-v`` sources, the baked box env)
is translated by :class:`View`. A path that is not one of the four roots is returned unchanged;
the box's own arguments translate with :class:`foldyard.box.BoxPaths`, a different mapping.

This module is stdlib + :mod:`foldyard.config` only: it is imported from the machine, box,
boxmounts and guestcompose paths, and must stay import-light. It never reads the repo.
"""

from __future__ import annotations

from pathlib import Path

from . import config

ROOT = "/var/lib/foldyard/mnt"
CHECKOUT = f"{ROOT}/repo"
WORKTREES = f"{ROOT}/worktrees"
FROM_BOX = f"{ROOT}/from-box"
TO_BOX = f"{ROOT}/to-box"


def wanted() -> bool:
    """``[machine].concealed``, with ``FOLDYARD_CONCEALED`` winning. Off by default."""
    return config.machine_concealed()


def mount_points() -> tuple[str, str, str, str]:
    """``(checkout, worktrees, from-box, to-box)`` as the VM sees them."""
    return CHECKOUT, WORKTREES, FROM_BOX, TO_BOX


class View:
    """The host path → fixed guest path mapping for one project's VM."""

    def __init__(
        self,
        main: str | Path,
        worktrees: str | Path = "",
        *,
        from_box: str | Path = "",
        to_box: str | Path = "",
    ) -> None:
        self._pairs: list[tuple[str, str]] = []
        for host, guest in (
            (str(main) if main else "", CHECKOUT),
            (str(worktrees) if worktrees else "", WORKTREES),
            (str(from_box) if from_box else "", FROM_BOX),
            (str(to_box) if to_box else "", TO_BOX),
        ):
            if host:
                self._pairs.append((host.rstrip("/"), guest))
        # Longest host root first: a worktree lives under the worktrees root, and a root could in
        # principle be a prefix of another.
        self._pairs.sort(key=lambda p: len(p[0]), reverse=True)

    def at(self, host_path: str) -> str:
        """``host_path`` as the VM names it, or unchanged when it is not under a mounted root."""
        if not host_path.startswith("/"):
            return host_path
        for host, guest in self._pairs:
            if host_path == host:
                return guest
            if host_path.startswith(host + "/"):
                rest = host_path[len(host) + 1 :]
                return f"{guest}/{rest}"
        return host_path

    def argv(self, argv: list[str]) -> list[str]:
        """Translate standalone absolute paths in an engine argv (``-f`` values, build contexts).
        Option values like ``--label k=v`` are left alone because they do not start with ``/``."""
        return [self.at(a) for a in argv]

    def env(self, env: dict[str, str]) -> dict[str, str]:
        """Translate path-valued env entries (``FOLDYARD_CHECKOUT``, ``MAIN_REPO``, …)."""
        return {k: self.at(v) for k, v in env.items()}
