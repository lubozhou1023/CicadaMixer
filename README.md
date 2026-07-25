# CicadaMixer

一个配置驱动的本地蝉鸣混音器。可以手动混合多个蝉种，也可以按月份、时节和本地时间自动组合。

## 运行

在 `/home/lubo/Projects` 已启用的虚拟环境中：

```bash
cd /home/lubo/Projects/CicadaMixer
python run.py
```

如果当前 shell 没有激活虚拟环境：

```bash
cd /home/lubo/Projects
source .venv/bin/activate
cd CicadaMixer
python run.py
```

重新安装依赖：

```bash
python -m pip install -r requirements.txt
```

## 使用

- “手动混音”：勾选一个或多个蝉种，然后点击“播放”。
- “时节自动”：分别选择当前月份/春夏秋冬和每日时段；每日时段支持实时、配置预设和自定义时间。
- 实时每日时段默认每 30 分钟在整点/半点自动更新；候选未变化时不会打断当前声音。
- 再次点击“播放”会替换当前混音；“停止”会停止全部声音。
- 鼠标停留在物种名称上可查看物候证据说明。

物种、文件路径、月份、每日时段、鸣叫窗口、音量和自动资格均在 `config.toml` 中维护。

## 测试

```bash
python -m unittest discover -v
```

开发和架构变更必须先更新 `Doc/`。详细规则见 `Doc/README.md`。

## Windows EXE 打包

在 64 位 Windows 中双击：

```text
build_windows.bat
```

完成后得到：

```text
dist\CicadaMixer\CicadaMixer.exe
dist\CicadaMixer-Windows-x64.zip
```

发行时请发送整个 `CicadaMixer` 文件夹或 ZIP，不能只发送 EXE。目标电脑不需要安装 Python。详细说明见 `Doc/Packaging.md`。
