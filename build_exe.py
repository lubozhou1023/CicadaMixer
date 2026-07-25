from __future__ import annotations

import argparse
import os
import platform
import shutil
import struct
import subprocess
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
CONFIG_PATH = PROJECT_ROOT / "config.toml"
SOUNDS_PATH = PROJECT_ROOT / "Sounds"
BUILD_PATH = PROJECT_ROOT / "build"
DIST_PATH = PROJECT_ROOT / "dist"
APP_NAME = "CicadaMixer"
EXPECTED_MEDIA_COUNT = 17


class BuildError(RuntimeError):
    """A user-facing packaging error."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the standalone CicadaMixer Windows distribution."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate the environment and resources without building.",
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="Do not install requirements before invoking PyInstaller.",
    )
    return parser.parse_args(argv)


def validate_project() -> list[Path]:
    required_files = [
        PROJECT_ROOT / "run.py",
        CONFIG_PATH,
        PROJECT_ROOT / "requirements.txt",
        PROJECT_ROOT / "requirements-build.txt",
        PROJECT_ROOT / "cicada_mixer" / "app.py",
    ]
    missing = [path for path in required_files if not path.is_file()]
    if missing:
        raise BuildError(
            "缺少构建文件："
            + "、".join(str(path.relative_to(PROJECT_ROOT)) for path in missing)
        )
    if not SOUNDS_PATH.is_dir():
        raise BuildError("找不到 Sounds 文件夹。")

    try:
        with CONFIG_PATH.open("rb") as handle:
            config = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise BuildError(f"无法读取 config.toml：{exc}") from exc

    cicadas = config.get("cicadas")
    if not isinstance(cicadas, list):
        raise BuildError("config.toml 缺少 [[cicadas]] 数组。")
    configured_media: list[Path] = []
    for index, item in enumerate(cicadas, start=1):
        media = item.get("media") if isinstance(item, dict) else None
        if not isinstance(media, str) or "://" in media:
            raise BuildError(f"第 {index} 个物种的 media 无效。")
        path = (PROJECT_ROOT / media).resolve()
        try:
            path.relative_to(PROJECT_ROOT)
        except ValueError as exc:
            raise BuildError(f"媒体必须位于项目内：{media}") from exc
        if not path.is_file():
            raise BuildError(f"配置引用的媒体不存在：{media}")
        configured_media.append(path)

    if len(configured_media) != EXPECTED_MEDIA_COUNT:
        raise BuildError(
            f"配置应包含 {EXPECTED_MEDIA_COUNT} 个媒体，"
            f"当前为 {len(configured_media)} 个。"
        )
    if len(set(configured_media)) != len(configured_media):
        raise BuildError("config.toml 中存在重复媒体路径。")

    disk_media = sorted(SOUNDS_PATH.glob("*.mp4"))
    if set(disk_media) != set(configured_media):
        unconfigured = set(disk_media) - set(configured_media)
        unexpected = set(configured_media) - set(disk_media)
        details: list[str] = []
        if unconfigured:
            details.append(
                "未配置：" + "、".join(path.name for path in sorted(unconfigured))
            )
        if unexpected:
            details.append(
                "不在 Sounds："
                + "、".join(path.name for path in sorted(unexpected))
            )
        raise BuildError("媒体清单不一致；" + "；".join(details))
    return configured_media


def validate_python() -> None:
    if sys.version_info < (3, 11):
        raise BuildError("需要 Python 3.11 或更高版本。")
    if struct.calcsize("P") * 8 != 64:
        raise BuildError("需要 64 位 Python 才能生成 Windows x64 发行包。")


def install_requirements() -> None:
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "-r",
        str(PROJECT_ROOT / "requirements.txt"),
        "-r",
        str(PROJECT_ROOT / "requirements-build.txt"),
    ]
    print("安装/核对打包依赖…")
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def clean_output() -> None:
    for path in (BUILD_PATH, DIST_PATH):
        if path.exists():
            print(f"清理 {path.name}\\")
            shutil.rmtree(path)
    (BUILD_PATH / "spec").mkdir(parents=True, exist_ok=True)


def pyinstaller_command() -> list[str]:
    return [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onedir",
        "--noupx",
        "--name",
        APP_NAME,
        "--contents-directory",
        "_internal",
        "--distpath",
        str(DIST_PATH),
        "--workpath",
        str(BUILD_PATH / "work"),
        "--specpath",
        str(BUILD_PATH / "spec"),
        "--paths",
        str(PROJECT_ROOT),
        "--collect-all",
        "av",
        "--collect-all",
        "miniaudio",
        "--hidden-import",
        "_cffi_backend",
        "--exclude-module",
        "PySide6.QtMultimedia",
        "--exclude-module",
        "PySide6.QtMultimediaWidgets",
        "--exclude-module",
        "PySide6.QtQml",
        "--exclude-module",
        "PySide6.QtQuick",
        "--exclude-module",
        "PySide6.QtWebEngineCore",
        str(PROJECT_ROOT / "run.py"),
    ]


def build_distribution() -> Path:
    print("运行 PyInstaller…")
    subprocess.run(pyinstaller_command(), cwd=PROJECT_ROOT, check=True)
    app_dir = DIST_PATH / APP_NAME
    executable = app_dir / f"{APP_NAME}.exe"
    if not executable.is_file():
        raise BuildError(f"PyInstaller 未生成预期文件：{executable}")

    shutil.copy2(CONFIG_PATH, app_dir / "config.toml")
    shutil.copy2(PROJECT_ROOT / "README.md", app_dir / "README.md")
    shutil.copytree(SOUNDS_PATH, app_dir / "Sounds")
    build_info = (
        f"{APP_NAME} Windows x64\n"
        f"Built: {datetime.now(timezone.utc).isoformat()}\n"
        f"Python: {platform.python_version()}\n"
        "Packaging: PyInstaller onedir\n"
    )
    (app_dir / "BUILD-INFO.txt").write_text(build_info, encoding="utf-8")
    return app_dir


def verify_distribution(app_dir: Path) -> Path:
    executable = app_dir / f"{APP_NAME}.exe"
    media = sorted((app_dir / "Sounds").glob("*.mp4"))
    if not executable.is_file() or executable.stat().st_size == 0:
        raise BuildError("发行目录中的 EXE 缺失或为空。")
    if not (app_dir / "config.toml").is_file():
        raise BuildError("发行目录缺少 config.toml。")
    if len(media) != EXPECTED_MEDIA_COUNT:
        raise BuildError(
            f"发行目录应有 {EXPECTED_MEDIA_COUNT} 个媒体，当前为 {len(media)} 个。"
        )
    verify_native_extensions(app_dir)
    archive_base = DIST_PATH / f"{APP_NAME}-Windows-x64"
    archive_path = Path(
        shutil.make_archive(
            str(archive_base),
            "zip",
            root_dir=DIST_PATH,
            base_dir=APP_NAME,
        )
    )
    if not archive_path.is_file() or archive_path.stat().st_size == 0:
        raise BuildError("ZIP 发行包生成失败。")
    return archive_path


def verify_native_extensions(app_dir: Path) -> None:
    required_patterns = {
        "_cffi_backend": "_cffi_backend*.pyd",
        "_miniaudio": "_miniaudio*.pyd",
    }
    missing = [
        name
        for name, pattern in required_patterns.items()
        if not any(app_dir.rglob(pattern))
    ]
    if missing:
        raise BuildError(
            "发行目录缺少原生扩展："
            + "、".join(missing)
            + "。请检查 PyInstaller hidden import 和构建日志。"
        )


def print_check_summary(media: list[Path]) -> None:
    print(f"Python：{platform.python_version()} ({struct.calcsize('P') * 8} 位)")
    print(f"系统：{platform.system()} {platform.release()}")
    print(f"项目：{PROJECT_ROOT}")
    print(f"配置媒体：{len(media)}/{EXPECTED_MEDIA_COUNT}")
    if os.name == "nt":
        print("平台检查：可以在此环境生成 Windows EXE。")
    else:
        print(
            "平台检查：资源有效，但当前不是 Windows；"
            "不能在这里生成 Windows EXE。"
        )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        validate_python()
        media = validate_project()
        print_check_summary(media)
        if args.check:
            print("检查完成，未修改 build/ 或 dist/。")
            return 0
        if os.name != "nt":
            raise BuildError(
                "PyInstaller 不能跨平台生成 Windows EXE。"
                "请把项目放到 64 位 Windows 后运行 build_windows.bat。"
            )
        if not args.skip_install:
            install_requirements()
        clean_output()
        app_dir = build_distribution()
        archive = verify_distribution(app_dir)
        print()
        print("构建成功。")
        print(f"EXE：{app_dir / (APP_NAME + '.exe')}")
        print(f"ZIP：{archive}")
        return 0
    except BuildError as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        print(
            f"构建失败：命令返回退出码 {exc.returncode}。",
            file=sys.stderr,
        )
        return exc.returncode or 1
    except Exception as exc:
        print(f"构建失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
