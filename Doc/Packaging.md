# Windows EXE 打包

版本：0.1  
目标：从源码一键生成无需目标机安装 Python 的 Windows x64 桌面发行包。

## 1. 构建边界

PyInstaller 不是交叉编译器。Windows EXE 必须在 64 位 Windows 上、使用 64 位 Python 构建；Linux/macOS 运行脚本时只做检查并明确退出，不生成伪装成 EXE 的无效文件。

官方依据：

- https://pyinstaller.org/en/stable/operating-mode.html
- https://pyinstaller.org/en/stable/usage.html

## 2. 一键入口

在 Windows 资源管理器双击：

```text
build_windows.bat
```

或在 PowerShell/CMD 中运行：

```bat
build_windows.bat
```

批处理会：

1. 定位脚本自身所在的项目目录；
2. 优先使用已激活虚拟环境的 Python；
3. 若未激活，则尝试项目父目录 `.venv\Scripts\python.exe`；
4. 安装/核对运行依赖和固定版本的 PyInstaller；
5. 清理项目内专用的 `build/` 与 `dist/`；
6. 构建无控制台窗口的 `CicadaMixer.exe`；
7. 复制 `config.toml` 与完整 `Sounds/`；
8. 检查 EXE 和 17 个媒体；
9. 生成 `dist\CicadaMixer-Windows-x64.zip`。

## 3. 输出

```text
dist\CicadaMixer\CicadaMixer.exe
dist\CicadaMixer\config.toml
dist\CicadaMixer\Sounds\...
dist\CicadaMixer\_internal\...
dist\CicadaMixer-Windows-x64.zip
```

必须整体分发 `CicadaMixer` 文件夹或 ZIP，不能只复制 EXE。EXE 虽不依赖外部 Python，但依赖同目录 `_internal` 中的运行库以及外部配置/媒体。

## 4. 为什么不使用单文件

`onefile` 会在每次启动时把 Python、原生库和数据释放到临时目录。项目含 17 个媒体且要求配置可编辑，因此会带来：

- 更慢的启动；
- 更大的临时磁盘占用；
- 配置和媒体不适合在单 EXE 内动态维护；
- 原生音频问题更难排查。

因此“独立”定义为“不需要安装 Python 或 pip 包”，而不是“只有一个物理文件”。

## 5. 构建依赖

- Windows 10/11 x64；
- 64 位 Python 3.11 或更高；
- 可访问 PyPI，或已在 venv 缓存全部 wheel；
- `requirements.txt`；
- `requirements-build.txt`。

构建机 Python 的版本和位数会进入发行包。首个正式发布包应优先使用生态兼容性更成熟的 Python 3.12 或 3.13；当前开发环境的 Python 3.14 可用于源码测试，但 Windows 构建仍需实际验证所有 wheel。

## 6. 验收

在一台没有安装 Python 的 Windows 10/11 x64 机器上：

1. 解压 ZIP；
2. 双击 `CicadaMixer.exe`，不出现命令行窗口；
3. 界面显示 17 个物种；
4. 手动选择至少两种，能混音、循环和停止；
5. 验证实时与四季模式；
6. 修改外部 `config.toml` 后重启，变化生效；
7. 路径包含空格或中文时仍可启动；
8. 检查日志中的解码/设备错误。

## 7. 诊断

构建前仅检查、不生成文件：

```bat
python build_exe.py --check
```

打包失败时保留完整终端输出。脚本只删除项目自身的 `build/`、`dist/`，不会清理 venv、源码或媒体。

### `_cffi_backend` 缺失

若 EXE 启动时在导入 `miniaudio` 阶段出现：

```text
ModuleNotFoundError: No module named '_cffi_backend'
```

原因是 miniaudio 的原生 CFFI 扩展在运行时动态导入 `_cffi_backend`，PyInstaller 的静态分析可能无法识别。项目构建方案必须：

- 在 `requirements.txt` 中直接固定 `cffi`；
- 向 PyInstaller 传入 `--hidden-import _cffi_backend`；
- 构建后确认发行目录中存在 `_cffi_backend*.pyd`，缺失时判定构建失败，不生成成功结论。

PyInstaller 对 hidden import 的官方说明：

- https://pyinstaller.org/en/stable/when-things-go-wrong.html
- https://pyinstaller.org/en/stable/operating-mode.html
