"""把仓库里的 skill 用真实的 `npx skills` 装进隔离的临时用户目录，供各主题的测试共用。

测试里通常只需要一行：

    SKILL = installed_skill.get()      # 装好的 skill 目录，整个进程只装一次

需要单独一份环境（例如测重装）时用 `Sandbox()`，用完 `close()`。
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Iterable, Optional

REPO = Path(__file__).resolve().parent.parent
SKILL_NAME = "econ-theory"
SKILLS_CLI = "skills@1.12.2"
# 同时装给一个读 ~/.agents/skills 的工具，才会得到维护者机器上的布局：
# 实体在 ~/.agents/skills，~/.claude/skills 下是软链接。只装 claude-code 时是直接复制。
_AGENTS = ("--agent", "claude-code", "--agent", "codex")

# 决定安装位置的变量，全部指进临时目录。
_LOCATION_VARS = {
    "HOME": "",
    "CLAUDE_CONFIG_DIR": ".claude",
    "XDG_CONFIG_HOME": ".config",
    "XDG_STATE_HOME": ".local/state",
    "XDG_DATA_HOME": ".local/share",
    "XDG_CACHE_HOME": ".cache",
}
# 只继承运行 npx 必需的变量，其余（CODEX_HOME 之类）一律不带进去。
_INHERITED_VARS = (
    "PATH", "LANG", "LC_ALL",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
    "http_proxy", "https_proxy", "all_proxy", "no_proxy",
)
# 允许指向临时目录之外的变量：程序搜索路径，以及只存下载包的 npm 缓存。
_OUTSIDE_OK = {"PATH", "npm_config_cache"}


class UnsafeTarget(RuntimeError):
    """安装会写到临时目录之外，或真实用户目录发生了变化。"""


def _is_inside(path: str, root: Path) -> bool:
    return Path(os.path.realpath(path)).is_relative_to(os.path.realpath(root))


def assert_targets_inside(env: Dict[str, str], root: Path) -> None:
    """安装前的最后一道检查：每个安装目标都必须在 root 之内。"""
    for var in _LOCATION_VARS:
        if var not in env:
            raise UnsafeTarget(f"没有设置 {var}，安装位置不受控")
    for var, value in env.items():
        if var not in _OUTSIDE_OK and os.path.isabs(value) and not _is_inside(value, root):
            raise UnsafeTarget(f"{var}={value} 指向临时目录之外")
    node_home = subprocess.run(
        ["node", "-p", "require('os').homedir()"],
        env=env, capture_output=True, text=True, check=True,
    ).stdout.strip()
    if not _is_inside(node_home, root):
        raise UnsafeTarget(f"node 认为用户目录是 {node_home}，在临时目录之外")


def real_user_state() -> Dict[str, tuple]:
    """真实用户目录里的 skill 和锁文件的指纹，用来确认安装前后没有变化。"""
    home = Path.home()
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
    state_home = os.environ.get("XDG_STATE_HOME")
    roots = [home / ".agents", claude / "skills"]
    if state_home:
        roots.append(Path(state_home) / "skills")
    state: Dict[str, tuple] = {}
    for root in roots:
        for path in _walk(root):
            info = path.lstat()
            link = os.readlink(path) if path.is_symlink() else ""
            size = info.st_size if path.is_file() else 0
            state[str(path)] = (info.st_mode, size, info.st_mtime_ns if size else 0, link)
    return state


def _walk(root: Path) -> Iterable[Path]:
    for folder, dirs, files in os.walk(root):
        for name in dirs + files:
            if name != ".DS_Store":
                yield Path(folder) / name


def _npm_config(key: str) -> str:
    return subprocess.run(
        ["npm", "config", "get", key], capture_output=True, text=True, check=True
    ).stdout.strip()


def _export_repo(dest: Path) -> None:
    """复制 git 会提交的那些文件，等同于一份含未提交改动的克隆。"""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO, capture_output=True, check=True,
    ).stdout.decode("utf-8")
    for rel in sorted(set(filter(None, listed.split("\0")))):
        src = REPO / rel
        if rel.startswith(".scratch/") or not (src.is_file() or src.is_symlink()):
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target, follow_symlinks=False)


class Sandbox:
    """一个隔离的临时用户目录，外加一份干净的安装来源。"""

    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="econ-theory-test-"))
        self.home = self.root / "home"
        self.source = self.root / "source"
        self.env = {k: os.environ[k] for k in _INHERITED_VARS if k in os.environ}
        for var, rel in _LOCATION_VARS.items():
            path = self.home / rel
            path.mkdir(parents=True, exist_ok=True)
            self.env[var] = str(path)
        (self.root / "tmp").mkdir()
        self.env.update(
            TMPDIR=str(self.root / "tmp"),
            DISABLE_TELEMETRY="1",
            DO_NOT_TRACK="1",
            SKILLS_NO_CONFIG="1",
            npm_config_cache=_npm_config("cache"),
            npm_config_registry=_npm_config("registry"),
        )
        _export_repo(self.source)

    @property
    def skill_dir(self) -> Path:
        """Claude Code 看到的安装位置。"""
        return self.home / ".claude" / "skills" / SKILL_NAME

    def install(self) -> Path:
        assert_targets_inside(self.env, self.root)
        before = real_user_state()
        result = subprocess.run(
            ["npx", "--yes", "--prefer-offline", SKILLS_CLI, "add", str(self.source),
             "--global", "--yes", *_AGENTS],
            cwd=self.home, env=self.env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=300,
        )
        if real_user_state() != before:
            raise UnsafeTarget("安装期间，真实用户目录里的 skill 或锁文件发生了变化")
        if result.returncode != 0 or not (self.skill_dir / "SKILL.md").is_file():
            raise RuntimeError(f"npx 安装失败（退出码 {result.returncode}）\n{result.stdout}\n{result.stderr}")
        return self.skill_dir

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


_shared: Optional[Sandbox] = None


def shared() -> Sandbox:
    global _shared
    if _shared is None:
        sandbox = Sandbox()
        atexit.register(sandbox.close)
        sandbox.install()
        _shared = sandbox
    return _shared


def get() -> Path:
    """装好的 skill 目录。只读使用；要改动请先复制一份。"""
    return shared().skill_dir
