# 技术架构

版本：0.1（开发前基线）

## 1. 技术选型

| 领域 | 基线方案 | 原因与约束 |
|---|---|---|
| Python | 3.11+ | 标准库自带 `tomllib`，减少配置依赖 |
| GUI | PySide6 Widgets | 当前 Python 3.14 环境没有 Tkinter；Qt Widgets 可用且适合动态单页界面 |
| 解码 | PyAV | Wheel 自带所需 FFmpeg 能力，已验证 17 个 MP4 的 AAC 音轨 |
| 混音 | NumPy | 对多个 16-bit PCM 轨道做向量化叠加、衰减和限幅 |
| 输出 | miniaudio | Wheel 自带底层实现，不依赖系统 VLC、PulseAudio 或 PortAudio |
| 配置 | TOML | 可读性好，支持重复物种表；Python 3.11 可直接读取 |
| 测试 | `unittest` | MVP 不增加测试框架依赖 |
| 打包 | PyInstaller 6.21 `onedir` | 生成不依赖目标机 Python 的 Windows EXE，同时保留外部可编辑配置和媒体 |

PySide6 只使用 Qt Core/Widgets，不使用 Qt Multimedia；后者在当前环境缺少 `libpulse.so.0`。声音链路由 PyAV、NumPy 和 miniaudio 完成。

## 2. 开发前必须完成的技术探针

2026-07-24 的一次性探针结果：

- 当前环境没有 Tkinter、VLC/libVLC、PulseAudio 或 PortAudio；
- PySide6 Widgets 可在 offscreen 平台创建界面；
- PyAV 可打开全部 17 个 MP4；
- 全部音轨均为 AAC、44.1 kHz、立体声；
- 文件名中的空格和 `│` 不影响 PyAV 读取；
- miniaudio 可创建播放设备，但容器内仅检测到空输出设备；
- PCM 多轨混音、循环、停止和真实声卡输出由实现测试继续验证。

若目标桌面无法由 miniaudio 输出，才考虑系统 VLC 或离线转换资源；替换前必须更新本文档、配置约束和变更日志。

## 3. 拟定目录结构

以下是未来实现目标，不代表当前已创建：

```text
CicadaMixer/
├── Doc/
├── Sounds/
├── cicada_mixer/
│   ├── __init__.py
│   ├── app.py
│   ├── config.py
│   ├── domain.py
│   ├── scheduler.py
│   ├── audio.py
│   └── ui.py
├── tests/
│   ├── test_config.py
│   ├── test_scheduler.py
│   └── test_audio_state.py
├── config.toml
├── requirements.txt
└── run.py
```

## 4. 模块职责

### `domain.py`

纯数据模型，不导入 GUI 或 VLC：

- `Cicada`
- `CallingWindow`
- `DayPeriod`
- `SeasonPreset`
- `AppConfig`
- 配置校验错误类型

模型对象加载后只读，避免 UI 和播放层各自改写规则。

### `config.py`

- 读取 TOML；
- 按配置文件目录解析媒体路径；
- 做语法和语义校验；
- 返回有效条目和逐项警告；
- 不启动播放、不创建控件。

### `scheduler.py`

纯函数规则：

```text
配置物种 + 模式 + 日期/季节 + 本地时间
                    ↓
              候选物种列表
```

它不读取系统时间；调用方显式传入 `datetime`，以便测试。日内区间使用半开区间 `[start, end)`。跨午夜区间（例如 `18:00-01:00`）必须正确处理。

### `audio.py`

封装解码、混音和输出：

- `play(cicadas)`：先停止旧会话，再创建新会话；
- `stop()`：幂等停止全部轨道；
- `close()`：释放实例；
- PyAV 仅解码首个音频流并统一重采样为 44.1 kHz、立体声、signed 16-bit；
- NumPy 在内存中混合循环轨道；
- miniaudio 使用单一回调流输出；
- 解码在工作线程执行，完成前可取消旧请求；
- 将解码/设备错误通知上层。

UI 不得直接持有解码器或播放设备。后端接口应允许测试替身，以便在无声卡的 CI 环境测试状态机。

### `ui.py`

- 根据配置生成控件；
- 保存手动勾选状态；
- 调用 scheduler 得到自动候选；
- 调用 audio 执行播放或停止；
- 所有 Qt 控件只在 GUI 主线程更新。

耗时解码放到工作线程；结果通过 Qt signal 回到 GUI 主线程。

### `app.py`

组合配置、scheduler、audio 和 UI；处理启动错误、日志路径与退出清理。

## 5. 播放状态机

```text
STOPPED ──播放有效集合──> STARTING ──全部成功/部分成功──> PLAYING
   ▲                         │                              │
   │                         └──全部失败────────────────────┤
   └──────────停止 / 重新播放 / 关闭窗口────────────────────┘
```

- `STOPPED`：没有活动 player。
- `STARTING`：正在解码多个轨道并创建输出流。
- `PLAYING`：至少一个轨道成功。
- 部分轨道失败时继续播放成功轨道，并显示失败清单。
- 再次播放必须先结束旧会话，防止输出流或解码任务泄漏。
- `stop()` 和 `close()` 必须幂等。

## 6. 并发与线程

- Qt event loop 是唯一 GUI 线程；
- MVP 不使用持续的 scheduler 后台线程；
- 解码工作线程不得直接更新 Qt 控件；
- 工作线程只通过 signal 投递不可变结果；
- 退出时先标记 closing，再停止和释放，避免晚到回调访问已销毁控件。

实时自动更新使用 GUI 主线程中的单次 `QTimer`：

1. scheduler 计算严格晚于当前时刻的下一个墙上时钟边界；
2. QTimer 到期后重新计算候选；
3. 候选 ID 未变化时只重排下一次 QTimer，不触碰音频引擎；
4. 候选变化时调用现有 `play_async()` 原子替换会话；
5. 每次触发后重新计算边界，避免长期重复计时的漂移；
6. 停止或退出实时自动条件时立即停止 QTimer。

“自动会话仍启用”和“当前有声音播放”必须是两个独立状态。无匹配物种时后者为假、前者仍可为真，以便后续边界自动恢复。

## 7. 音量策略

配置中的 `volume` 表示单轨基础音量（0–100）。解码后先乘单轨音量。为避免多轨总响度过大，播放会话应用统一的轨道数衰减：

```text
effective_volume = configured_volume / sqrt(number_of_tracks)
```

混音使用 float32 累加，之后限制到 `[-1, 1]` 并转回 signed 16-bit。该公式属于基线方案，仍需主观试听确认。MVP 不做压缩器或响度标准化。

## 8. 自动选择算法

### 实时

```text
enabled
AND auto_eligible
AND current_month in active_months
AND current_local_time matches calling_windows
AND media is usable
```

### 时节与每日时段组合

```text
enabled
AND auto_eligible
AND (
  current_month in active_months
  OR intersection(preset_season_months, active_months) is not empty
)
AND (
  current_local_time matches calling_windows
  OR custom_time matches calling_windows
  OR selected_day_period overlaps calling_windows
)
AND media is usable
```

月份条件和时间条件分别只能采用一个分支。窗口采用半开区间，并在拆分跨午夜窗口后计算严格交集；仅在端点相接不算重叠。

排序由 `display_order` 决定。MVP 播放全部匹配物种，不做随机抽样。若同时命中太多轨道，可在配置根节点设置 `max_auto_tracks`；超出时依 `auto_priority`、月份证据强度、`display_order` 稳定截取。默认建议为 6。

自动刷新间隔来自根配置 `auto_refresh_minutes`，默认 30，必须整除 60。边界计算使用本地 aware/naive `datetime` 原有时区信息，不自行转换时区。

## 9. 错误处理

| 情况 | 行为 |
|---|---|
| TOML 无法解析 | 阻止进入主界面，显示文件和行列信息 |
| 单一物种字段错误 | 跳过该物种，启动后集中展示警告 |
| 媒体不存在 | 该物种不可播放，保留警告 |
| PyAV/miniaudio 不可导入 | 禁用播放按钮，提示在 venv 安装依赖 |
| 无音频输出设备 | 播放失败并提示检查系统音频设备 |
| 部分轨道解码失败 | 继续其他轨道，状态区报告失败项 |
| 自动模式无匹配 | 不播放，明确说明月份/时段 |
| 重复停止 | 无错误、无副作用 |

异常详情写日志；对用户的提示避免直接显示长堆栈。

## 10. 测试策略

- 配置：必填字段、重复 ID、错误月份、错误时间、路径基准、未知字段；
- scheduler：月初/月末、四季映射、窗口边界、跨午夜、资格与禁用；
- audio：验证 PCM 混音、循环、重播先停止、部分解码失败和幂等清理；
- GUI：最少做启动烟雾测试和动态控件数量检查；
- 集成：在有真实声卡的目标平台手动验证 17 个文件及多轨混音；
- 发布：Windows/macOS/Linux 各自建立兼容性矩阵，未验证的平台不得宣称支持。

## 11. 安全与资源约束

- 不执行配置中的命令；
- 不从 URL 加载媒体；
- 路径可指向配置目录外的本地文件，但应在状态中显示解析后的路径；
- 不写入或替换原始 MP4；
- 限制同时轨道数，避免恶意或错误配置耗尽内存与 CPU；
- 日志不得记录无关环境变量。

## 12. Windows 发布结构

Windows 发行版使用 `onedir`，不使用 `onefile`：

```text
dist/
├── CicadaMixer/
│   ├── CicadaMixer.exe
│   ├── config.toml
│   ├── Sounds/
│   └── _internal/
└── CicadaMixer-Windows-x64.zip
```

理由：

- `CicadaMixer.exe` 自带 Python 与所需包，目标机无需安装 Python；
- `config.toml` 和 `Sounds/` 保持在 EXE 外部，符合配置驱动和可替换媒体的需求；
- `onedir` 比 `onefile` 更容易诊断原生音频/解码依赖问题；
- 避免每次启动将大型音视频资源解压到临时目录。

冻结运行时，资源根目录必须取 `sys.executable` 所在目录；源码运行时仍取项目根目录。构建必须在 64 位 Windows 上执行，因为 PyInstaller 产物与构建操作系统和 Python 位数绑定，不能在当前 Linux 环境直接生成 Windows EXE。

miniaudio 使用 CFFI 原生扩展，其 `_cffi_backend` 由扩展在运行时动态导入。PyInstaller 构建参数必须显式加入该 hidden import，并在构建后检查对应 Windows `.pyd` 已进入 `_internal`。仅成功生成 EXE 不视为构建验收通过。
