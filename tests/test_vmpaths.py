"""vmpaths.py — the host→fixed-guest mapping `[machine].concealed` uses at every engine
crossing; plus the request the compose runner receives."""

from __future__ import annotations

from foldyard import guestcompose, vmpaths


def test_a_view_maps_the_four_roots_and_only_them(tmp_path):
    main, wt = tmp_path / "repo", tmp_path / "repo-worktrees"
    fb, tb = tmp_path / "state" / "from-box", tmp_path / "state" / "to-box"
    view = vmpaths.View(main, wt, from_box=fb, to_box=tb)
    assert view.at(str(main)) == vmpaths.CHECKOUT
    assert view.at(f"{main}/src/app.py") == f"{vmpaths.CHECKOUT}/src/app.py"
    assert view.at(str(wt / "feat")) == f"{vmpaths.WORKTREES}/feat"
    assert view.at(str(fb / "main" / "projects")) == f"{vmpaths.FROM_BOX}/main/projects"
    assert view.at(str(tb)) == vmpaths.TO_BOX
    # A VM path, a relative path and another host path are not invented.
    assert view.at("/var/run/docker.sock") == "/var/run/docker.sock"
    assert view.at("relative/x") == "relative/x"
    assert view.at("/home/other/repo") == "/home/other/repo"


def test_the_worktrees_root_wins_over_a_shared_prefix(tmp_path):
    main = tmp_path / "repo"
    view = vmpaths.View(main, main / "worktrees")
    assert view.at(f"{main}/worktrees/feat") == f"{vmpaths.WORKTREES}/feat"


def test_a_compose_request_translates_argv_cwd_and_env(tmp_path, monkeypatch):
    from foldyard import config

    main = tmp_path / "repo"
    monkeypatch.setattr(config, "machine_concealed", lambda: True)
    monkeypatch.setattr(vmpaths, "wanted", lambda: True)
    monkeypatch.setattr(guestcompose.boxmounts, "from_box_dir", lambda: tmp_path / "fb")
    monkeypatch.setattr(guestcompose.boxmounts, "to_box_dir", lambda: tmp_path / "tb")
    req = guestcompose.request(
        "compose",
        ["compose", "-f", f"{main}/compose.yml", "up"],
        {"MAIN_REPO": str(main), "WORKTREES_ROOT": f"{main}-worktrees"},
        str(main),
    )
    assert req["argv"][2] == f"{vmpaths.CHECKOUT}/compose.yml"
    assert req["cwd"] == vmpaths.CHECKOUT
    assert req["env"]["MAIN_REPO"] == vmpaths.CHECKOUT
    assert req["env"]["WORKTREES_ROOT"] == vmpaths.WORKTREES
