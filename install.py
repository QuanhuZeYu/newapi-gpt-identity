#!/usr/bin/env python3
"""在指定的 New API 源码树中离线检查、应用或撤销下游补丁。"""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys


PACKAGE = Path(__file__).resolve().parent
PATCHES = ("downstream-v1.0.0-rc.53.patch", "downstream-main-b373c5fee.patch")


def git(repo, *args, data=None, probe=False):
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(key, None)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    result = subprocess.run(
        ["git", *args], cwd=repo, env=env, input=data, capture_output=True, shell=False
    )
    if probe:
        return result.returncode == 0
    if result.returncode:
        raise ValueError("Git 操作失败。请检查仓库权限、补丁冲突和未提交改动。")
    return result.stdout


def read_patches():
    manifest = (PACKAGE / "patches/SHA256SUMS").read_text(encoding="utf-8")
    expected = {}
    for line in manifest.splitlines():
        digest, path = line.split("  ", 1)
        expected[path] = digest
    for name in PATCHES:
        relative = "patches/" + name
        data = (PACKAGE / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected.get(relative):
            raise ValueError(f"{name} 的校验值不符，请重新下载发布包。")
        yield name, data


def matches(repo, patch, reverse):
    options = ["--reverse"] if reverse else []
    return git(repo, "apply", "--check", *options, "-", data=patch, probe=True)


def run(action, repo):
    if not (repo / "go.mod").is_file() or not (repo / "web/package.json").is_file():
        raise ValueError("请选择包含 go.mod 和 web/package.json 的 New API 源码根目录。")
    module = (repo / "go.mod").read_text(encoding="utf-8").splitlines()[0]
    if module.strip() != "module github.com/QuantumNous/new-api" or git(repo, "rev-parse", "--show-prefix").strip():
        raise ValueError("目标不是 New API 的 Git 工作树根目录。")
    revision = git(repo, "rev-parse", "--short=12", "HEAD").decode().strip()
    candidates = []
    for name, patch in read_patches():
        for installed in (False, True):
            if matches(repo, patch, installed):
                candidates.append((name, patch, installed))
    if len(candidates) != 1:
        raise ValueError("没有唯一匹配的补丁。请检查源码版本、未完成的安装或本地修改，禁止强制覆盖。")
    name, patch, installed = candidates[0]
    print(f"源码 {revision}，匹配 {name}，当前{'已安装' if installed else '未安装'}。")
    if not installed and action in ("check", "apply"):
        changes = git(repo, "apply", "--numstat", "-z", "-", data=patch)
        paths = [item.split(b"\t", 2)[2].decode() for item in changes.split(b"\0") if item]
        if not paths or git(repo, "status", "--porcelain", "--untracked-files=all", "--", *paths):
            raise ValueError("补丁涉及的文件已有本地改动，请先在独立干净工作树处理。")
    if action == "verify" and not installed:
        raise ValueError("源码中未检测到完整补丁。")
    if action in ("check", "verify"):
        return
    reverse = action == "revert"
    if reverse != installed:
        print("源码已处于目标状态，无需重复操作。")
        return
    options = ["--reverse"] if reverse else []
    git(repo, "apply", *options, "-", data=patch)
    if not matches(repo, patch, not installed):
        raise ValueError("写入后校验失败，请检查工作树，暂勿构建或替换服务。")
    print("已撤销源码补丁。" if reverse else "已应用源码补丁。")
    print("尚未构建或重启服务，请继续按 INSTALL.md 操作。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "apply", "verify", "revert"))
    parser.add_argument("source", type=Path, help="New API 的源码根目录")
    args = parser.parse_args()
    try:
        run(args.action, args.source.resolve(strict=True))
    except (OSError, ValueError) as error:
        print(f"停止操作。{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
