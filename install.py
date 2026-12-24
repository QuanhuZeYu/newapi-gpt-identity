#!/usr/bin/env python3
"""在指定的 New API 源码树中离线检查、应用或撤销下游补丁。"""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys


PACKAGE = Path(__file__).resolve().parent
BASELINES = ("downstream-v1.0.0-rc.53.patch", "downstream-main-b373c5fee.patch")
UPGRADE = "newapi-v2-channel-check.patch"
SIGNER = "relay/channel/newapi/identity.go"
V2_SIGNER = "27b5b270db6f17588eed5e96a191fd8d81fd8283addca26c4bffc67216118b41"
CURRENT_SIGNER = "615a49c689a72d1df28b1da2d19579e179173a8ac5e94d50d7db967227517007"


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
    patches = {}
    for name in (*BASELINES, UPGRADE):
        relative = "patches/" + name
        data = (PACKAGE / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected.get(relative):
            raise ValueError(f"{name} 的校验值不符，请重新下载发布包。")
        patches[name] = data
    return patches


def matches(repo, patch, reverse=False, exclude_signer=False):
    options = ["--reverse"] if reverse else []
    if exclude_signer:
        options.append("--exclude=" + SIGNER)
    return git(repo, "apply", "--check", *options, "-", data=patch, probe=True)


def identify(repo, patches):
    # 旧版可能仍是未提交的补丁。仅允许替换内容完全匹配的原版签名文件。
    path = repo / SIGNER
    if path.is_symlink() or not path.resolve().is_relative_to(repo):
        raise ValueError("签名入口必须位于目标源码树中，且不能是符号链接。")
    digest = None
    if path.is_file():
        digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    candidates = []
    for name in BASELINES:
        patch = patches[name]
        if digest is None and matches(repo, patch):
            candidates.append((name, "未安装"))
        elif digest == CURRENT_SIGNER and matches(repo, patch, reverse=True):
            candidates.append((name, "已安装"))
        elif (
            digest == V2_SIGNER
            and matches(repo, patch, reverse=True, exclude_signer=True)
            and matches(repo, patches[UPGRADE])
        ):
            candidates.append((name, "原版 v2.0.0"))
    if len(candidates) != 1:
        raise ValueError("无法唯一识别源码。请核对版本、本地修改及安装完整性，禁止强制覆盖。")
    return candidates[0]


def run(action, repo, to_v2):
    if not (repo / "go.mod").is_file() or not (repo / "web/package.json").is_file():
        raise ValueError("请选择包含 go.mod 和 web/package.json 的 New API 源码根目录。")
    module = (repo / "go.mod").read_text(encoding="utf-8").partition("\n")[0]
    if module.strip() != "module github.com/QuantumNous/new-api" or git(repo, "rev-parse", "--show-prefix").strip():
        raise ValueError("目标不是 New API 的 Git 工作树根目录。")
    revision = git(repo, "rev-parse", "--short=12", "HEAD").decode().strip()
    patches = read_patches()
    name, state = identify(repo, patches)
    print(f"源码 {revision}，匹配 {name}，当前状态为{state}。")
    patch = patches[name]
    if state == "未安装" and action in ("check", "apply"):
        changes = git(repo, "apply", "--numstat", "-z", "-", data=patch)
        paths = [item.split(b"\t", 2)[2].decode() for item in changes.split(b"\0") if item]
        if not paths or git(repo, "status", "--porcelain", "--untracked-files=all", "--", *paths):
            raise ValueError("补丁涉及的文件已有本地改动，请先在独立干净工作树处理。")
    if action == "verify" and state != "已安装":
        raise ValueError("尚未安装带渠道检测签名的完整补丁。")
    if action in ("check", "verify"):
        return
    reverse = action == "revert"
    expected = "已安装"
    if reverse:
        expected = "原版 v2.0.0" if to_v2 else "未安装"
    if state == expected:
        print("源码已处于目标状态，无需重复操作。")
        return
    if reverse and state != "已安装":
        raise ValueError("当前未安装本包，不能用本包撤销其他版本。")
    if to_v2 or state == "原版 v2.0.0":
        patch = patches[UPGRADE]
        if not matches(repo, patch, reverse=reverse):
            raise ValueError("渠道检测签名增量与当前源码不匹配。")
    options = ["--reverse"] if reverse else []
    git(repo, "apply", *options, "-", data=patch)
    if identify(repo, patches) != (name, expected):
        raise ValueError("写入后校验失败，请检查工作树，暂勿构建或替换服务。")
    print(f"已更新源码，当前状态为{expected}。")
    print("尚未构建或重启服务，请继续按 INSTALL.md 操作。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "apply", "verify", "revert"))
    parser.add_argument("source", type=Path, help="New API 的源码根目录")
    parser.add_argument("--to-v2", action="store_true", help="仅撤销渠道检测签名，保留原版 v2.0.0")
    args = parser.parse_args()
    if args.to_v2 and args.action != "revert":
        parser.error("--to-v2 仅适用于 revert。")
    try:
        run(args.action, args.source.resolve(strict=True), args.to_v2)
    except (OSError, ValueError) as error:
        print(f"停止操作。{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
