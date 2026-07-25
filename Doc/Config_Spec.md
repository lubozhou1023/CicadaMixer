# 配置文件规范

版本：0.2

## 1. 格式与位置

- 文件名：`config.toml`
- 默认位置：项目根目录，与 `Sounds/` 和 `Doc/` 同级
- 编码：UTF-8
- 解析：Python 3.11+ 标准库 `tomllib`
- 媒体相对路径：相对于 `config.toml` 所在目录

选择 TOML 是为了兼顾人工维护、注释与零额外解析依赖。学名是数据，不从文件名推导；重命名媒体时只需改 `media`。

## 2. 示例

以下仅定义结构，未来正式 `config.toml` 必须根据 `Cicada_Research.md` 校订后建立：

```toml
schema_version = 2
max_auto_tracks = 6
auto_refresh_minutes = 30

[seasons]
spring = [3, 4, 5]
summer = [6, 7, 8]
autumn = [9, 10, 11]
winter = [12, 1, 2]

[[day_periods]]
id = "dawn"
label_zh = "黎明"
windows = ["05:00-07:30"]

[[day_periods]]
id = "dusk"
label_zh = "黄昏"
windows = ["16:30-19:00"]

[[cicadas]]
id = "purana_apicalis"
display_order = 10
enabled = true
auto_eligible = true
auto_priority = 70
common_name_zh = "台湾姬蝉"
scientific_name = "Purana apicalis"
media = "Sounds/Purana apicalis - Cicadas in Taiwan.mp4"
volume = 62
active_months = [5, 6, 7, 8, 9]
peak_months = []
calling_windows = ["05:30-08:00"]
evidence_level = "high"
evidence_note = "台湾种级文献：成虫5–9月，雄虫约05:30–08:00鸣叫。"
source_ids = ["lee_2003_part2"]
```

## 3. 根字段

| 字段 | 类型 | 必填 | 规则 |
|---|---|---:|---|
| `schema_version` | integer | 是 | 当前只能为 `2` |
| `max_auto_tracks` | integer | 是 | 1–17，建议 6 |
| `auto_refresh_minutes` | integer | 否 | 自动更新分钟数，默认 30；必须是 60 的正整数因数 |
| `seasons` | table | 是 | 必须含 spring/summer/autumn/winter |
| `day_periods` | table array | 是 | 一个或多个可选每日时段 |

四季数组必须覆盖 1–12 月且每个月只出现一次。基线映射是春 3–5、夏 6–8、秋 9–11、冬 12–2。

`auto_refresh_minutes` 用于实时每日时段的墙上时钟对齐。基线值 30 表示每小时的 `:00` 和 `:30`。允许 5、10、15、20、30、60 等能整除 60 的值；修改后 GUI 文案和调度边界同步变化。

## 4. `day_periods` 字段

| 字段 | 类型 | 必填 | 规则 |
|---|---|---:|---|
| `id` | string | 是 | 全局唯一 `snake_case`；不能使用保留值 `realtime`、`custom` |
| `label_zh` | string | 是 | GUI 显示名称 |
| `windows` | string array | 是 | 至少一个 `HH:MM-HH:MM`，允许跨午夜 |

每日时段按配置顺序显示。它们是试听筛选区间，不要求无缝覆盖全天，也允许互相重叠。物种的 `calling_windows` 与所选每日时段任一窗口有非空交集时，即满足时段条件。

`实时（当前时间）`和`自定义时间`是程序内建选项，不写入 `day_periods`。

## 5. `cicadas` 字段

| 字段 | 类型 | 必填 | 规则 |
|---|---|---:|---|
| `id` | string | 是 | 全局唯一，`snake_case`，稳定不随显示名改变 |
| `display_order` | integer | 是 | 非负；相同值再按 ID 排序 |
| `enabled` | boolean | 是 | `false` 时不生成可播放选项 |
| `auto_eligible` | boolean | 是 | 是否可进入时节自动模式 |
| `auto_priority` | integer | 是 | 0–100，自动轨道超限时高者优先 |
| `common_name_zh` | string | 是 | 中文显示名；不确定时也需明确标注 |
| `scientific_name` | string | 是 | 完整学名，允许配置记录当前接受名 |
| `media` | string | 是 | 本地文件路径；不允许 URL |
| `volume` | integer | 是 | 0–100，单轨基础音量 |
| `active_months` | integer array | 是 | 去重后的 1–12；未知可为空 |
| `peak_months` | integer array | 是 | 必须是 `active_months` 子集；未知可为空 |
| `calling_windows` | string array | 是 | `HH:MM-HH:MM`，允许跨午夜；未知可为空 |
| `evidence_level` | string | 是 | `high`、`medium`、`low`、`unknown` |
| `evidence_note` | string | 是 | 简短说明实测、文献或推定范围 |
| `source_ids` | string array | 是 | 对应研究文档来源 ID；未知可为空 |

### 5.1 自动资格约束

`auto_eligible = true` 时必须同时满足：

- `active_months` 非空；
- `calling_windows` 非空；
- `evidence_level` 不是 `unknown`；
- `enabled = true`。

`low` 级资料是否进入自动模式必须逐项人工决定；默认设为 `false`。

### 5.2 时段语义

- 采用本地民用时间，不带时区；
- 区间为 `[开始, 结束)`；
- `05:30-08:00` 包含 05:30，不包含 08:00；
- `18:00-01:00` 表示跨午夜；
- 不允许开始和结束相同；
- 重叠窗口在加载时合并或报告警告。

“黎明”“黄昏”等文字资料必须在配置中转成明确时间，并在 `evidence_note` 说明这是实现近似。基线近似：

- 黎明：`05:00-07:30`
- 白天：`06:00-18:30`
- 上午：`05:30-12:00`
- 下午：`12:00-18:00`
- 黄昏：`16:30-19:00`

这些是固定时钟窗口，不随经纬度和日出日落变化。以后若引入太阳时计算，需先更新架构。

## 6. 来源目录

为了避免在每个条目复制 URL，正式配置可增加：

```toml
[sources.shieh_2015]
title = "Acoustic and Temporal Partitioning of Cicada Assemblages..."
url = "https://doi.org/10.1371/journal.pone.0116794"
accessed = "2026-07-24"
```

配置加载器只校验来源 ID 存在，不联网访问 URL。生态研究的完整解释仍保留在 `Doc/Cicada_Research.md`。

## 7. 版本迁移

- 加载器必须先检查 `schema_version`；
- 遇到高于程序支持版本的配置时拒绝加载；
- 更改字段含义或删除字段时递增版本；
- 只增加可选字段可保持版本，但仍需先改本文档和变更日志；
- 不在加载时静默重写用户配置。

版本 2 相对版本 1 的变化：

- 新增必填 `[[day_periods]]`；
- GUI 的时节“实时”改为只表示当前月份；
- 每日时间来源由独立控件选择。
