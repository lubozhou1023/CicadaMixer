# 蝉类月份与鸣叫时段研究

研究日期：2026-07-24  
用途：为 CicadaMixer 自动模式建立可追溯的初始数据；不是野外调查指南。

## 1. 方法与限制

媒体文件覆盖 17 个学名，多数为台湾物种或台湾录音。优先采用：

1. 台湾种级论文与自动录音实测；
2. 台湾政府、国家公园、博物馆或生命大百科；
3. 可追溯到专业图鉴/分类论文的教育资料；
4. 属级习性或其他地区资料，仅作低置信度暂定。

月份表示成虫出现或有鸣叫记录的范围，不保证范围内每天都鸣叫。声音还受温度、湿度、降雨、海拔、纬度、光照与都市灯光影响。固定时钟窗口是软件近似，并非太阳高度模型。

2015 年台湾研究（Shieh 等）在 2011 年每天 05:30–19:00 每半小时录 5 分钟，并提供物种日内与半月活动表。它对山平、澄清湖和寿山的特定地点非常有价值，但不应被外推成全台湾绝对边界。研究没有覆盖 19:00–05:30，因此不能用它证明夜间绝对无鸣叫。

## 2. 证据等级

- **高**：台湾种级研究直接给出月份和/或时刻。
- **中**：可靠台湾资料给出范围，时段有种级或属级支持。
- **低**：只有邻近地区、属级习性、单次标本或间接资料。
- **未知**：当前未找到足以配置自动模式的资料。

`auto_eligible` 建议值体现的是资料可靠性，不是物种是否真实会鸣叫。

## 3. 初始物种数据

| 媒体中的学名 | 中文名 | 活跃月份 | 软件时段建议 | 证据 | 自动资格 | 依据摘要 |
|---|---|---|---|---|---:|---|
| *Purana apicalis* | 台湾姬蝉 | 5–9 | 05:30–08:00 | 高 | 是 | 台湾分类研究直接记载成虫 5–9 月，雄虫通常仅约 05:30–08:00 鸣叫。 |
| *Tanna sozanensis* | 阳明山暮蝉 | 暂定 5–9 | 05:00–07:30；16:30–19:00 | 中 | 是 | 国家公园与声音资料一致描述黎明、黄昏、阴天鸣叫；幽暗森林可全天。月份采用台湾常见资料范围，后续仍应补强种级月表。 |
| *Meimuna opalifera* | 寒蝉 | 6–11，8–10 多 | 06:30–18:30 | 高 | 是 | 台湾生命大百科给出 6–11 月、8–10 月最多；2011 实测主要在 8 月下半至 11 月初，日内为白天且约 13:00–15:00 较强。 |
| *Cryptotympana holsti* | 台湾熊蝉 | 5–11，6–7 强 | 06:30–18:00 | 高 | 是 | 2011 台湾山地实测 5 月下半至 11 月初，6–7 月最强；日内约 08:00–12:00 强。 |
| *Tanna ornatipennis* | 纹翅暮蝉 | 7–8 | 16:30–19:00 | 高 | 是 | 教育百科依据 Lee & Hayashi 和陈振祥：成虫 7–8 月，在傍晚鸣叫。 |
| *Tanna taipinensis* | 太平暮蝉 | 5–10 | 12:30–19:00 | 高 | 是 | 2011 台湾山地实测从 5 月上半至 10 月上半；日内活动集中下午至黄昏，18:30 仍有记录。 |
| *Platypleura kaempferi*（现也作 *Planopleura kaempferi*） | 蟪蛄 | 暂定 4–9 | 06:00–18:30 | 低 | 否 | 台湾资料确认分布且阳明山 4–9 月群落包含本种，但尚未找到足够明确的台湾种级月份边界。日本新研究确认以日间为主，但区域不可直接等同。 |
| *Platypleura takasagona*（现也作 *Planopleura takasagona*） | 小蟪蛄 | 4–8 | 05:30–18:30 | 高 | 是 | 台湾生命大百科给出成虫 4–8 月；2011 实测在 5 月下半至 6 月上半最明显，几乎整个采样白昼有记录。 |
| *Platypleura hilpa* | 黄蟪蛄 | 未定 | 未定 | 未知 | 否 | 台湾本岛为较新的记录；现有权威页面未给出足够物候和日内资料。不可用同属数据冒充种级事实。 |
| *Cryptotympana atrata* | 红脉熊蝉 | 6–9 | 06:00–18:30 | 高 | 是 | 国家公园资料给熊蝉属约 6–9 月；2011 城市实测 6–8 月明显，日内为白天。其他文献也记白天/黄昏。 |
| *Meimuna iwasakii* | 岩崎寒蝉 | 未定 | 暂定 06:00–18:30 | 低 | 否 | 当前检索未取得台湾种级月份资料。寒蝉属通常日间鸣叫，但不足以决定自动月份。 |
| *Mogannia formosana* | 黑翅草蝉 | 5–9 | 07:00–15:00 | 高 | 是 | 2011 台湾山地实测 5 月上半至 9 月上半，主要日内活动约 07:30–14:30。 |
| *Euterpnosia varicolor* | 太平姬春蝉 | 5–6 | 06:00–18:30 | 高 | 是 | 分类修订记载成虫主要 5–6 月；研究资料指雄虫喜晴天鸣叫，按日间实现。注意旧记录的分类鉴定存在历史争议，配置应保留来源注释。 |
| *Leptosemia sakaii* | 细蝉 | 5–7 | 07:00–18:30 | 高 | 是 | 台湾分类研究直接记载成虫 5–7 月、雄虫喜阳光；2011 实测 5 月上半至 6 月下半，午后更强。 |
| *Hyalessa maculaticollis* | 斑透翅蝉／日本“ミンミンゼミ” | 7–9 | 06:00–18:30 | 中 | 是 | 此媒体名称明确是 Min-min cicada，资料主要来自日本：地方博物馆/市政府给 7 月中下旬至 9 月，环境省说明日中鸣叫。需在 UI 说明不是台湾季相数据。 |
| *Mogannia hebes* | 草蝉 | 3–9 | 06:00–18:30 | 中 | 是 | 台湾生命大百科直接给出成虫 3–9 月；台湾声音资料把草蝉属列为日间鸣叫。 |
| *Semia watanabei* | 渡边幽蝉 | 4–6 | 06:30–19:00 | 高 | 是 | 2011 台湾山地实测 4 月下半至 6 月下半；白天少量，18:30 活动较明显，因此保留白天至黄昏宽窗口。 |

### 3.1 对 2011 实测表的取值说明

为避免把单年零星观测切得过窄，月份范围取“出现非零活动的半月区间”并结合其他来源。日内窗口取有重复活动的连续区段，不按单个半小时的极小非零值机械扩张。原始实测表应作为复核依据，而不是直接把活动率当作播放音量。

### 3.2 暂不自动的物种

首版建议将下列三种设为 `auto_eligible = false`：

- *Platypleura kaempferi*
- *Platypleura hilpa*
- *Meimuna iwasakii*

它们仍应出现在手动多选区。找到可靠种级资料后，先更新本文件与变更日志，再调整配置。

## 4. 来源

### `shieh_2015`

Shieh, B.-S., Liang, S.-H., & Chiu, Y.-W. (2015). *Acoustic and Temporal Partitioning of Cicada Assemblages in City and Mountain Environments*. PLOS ONE 10(1): e0116794.  
https://doi.org/10.1371/journal.pone.0116794

用途：台湾 13 种蝉的日内、半月鸣叫活动及声学特征；本项目直接使用其补充资料 Tables A–D。覆盖本项目的 *C. holsti, C. atrata, L. sakaii, M. opalifera, M. formosana, P. takasagona, S. watanabei, T. taipinensis* 等。

### `lee_2003_part2`

Lee, Y. J. & Hayashi, M. (2003). *Taxonomic Review of Cicadidae from Taiwan, Part 2: Dundubiini*. Insecta Koreana 20(3,4), 359–392.  
可访问版本：https://citeseerx.ist.psu.edu/document?doi=d3cecb395f5af9270b87569c4675e8c642450d08

用途：*Purana apicalis* 成虫 5–9 月及约 05:30–08:00 鸣叫；*Leptosemia sakaii* 成虫 5–7 月、晴天鸣叫。

### `taieol_meimuna_opalifera`

台湾生命大百科，寒蝉 *Meimuna opalifera*。  
https://taieol.tw/pages/93280/articles

用途：成虫 6–11 月，以 8–10 月为多。

### `taieol_mogannia_hebes`

台湾生命大百科，草蝉 *Mogannia hebes*。  
https://taieol.tw/pages/93298/articles

用途：成虫 3–9 月。

### `taieol_planopleura_takasagona`

台湾生命大百科，小蟪蛄 *Planopleura takasagona*。  
https://taieol.tw/pages/93250/articles

用途：接受名/异名关系、成虫 4–8 月。

### `nps_taiwan_cicadas`

台湾国家公园主题网，台湾常见蝉类介绍。  
https://www.taiwan.nps.gov.tw/home/zh-tw/quarterly/7938/7013

用途：熊蝉属约 6–9 月；暮蝉属主要在傍晚、黎明和阴天鸣叫，幽暗林内可全天。

### `froghome_cicadas`

夜间动物声音资讯网，蝉类索引及阳明山暮蝉条目。  
https://www.froghome.org/Night/cicada/index.html  
https://www.froghome.org/Night/cicada/Tanna_sozanensis.html

用途：按属归纳日间/晨昏类型；阳明山暮蝉黎明、黄昏和阴雨/暗林习性。

### `moe_tanna_ornatipennis`

教育部教育百科，纹翅暮蝉 *Tanna ornatipennis*。  
https://pedia.cloud.edu.tw/Entry/Detail/?title=Tanna%20ornatipennis%20Esaki%2C%201933

用途：成虫 7–8 月，傍晚鸣叫；页面说明资料参考 Lee & Hayashi (2004) 与陈振祥 (2004)。

### `euterpnosia_varicolor_review`

Lee, Y. J. (研究页面). *Redescription of Euterpnosia varicolor, and Description of Two New Species of Cicadas from Taiwan*.  
https://www.readkong.com/page/redescription-of-euterpnosia-varicolor-and-description-of-1752142

用途：成虫主要 5–6 月。分类记录存在历史修订，配置需保留说明。

### `japan_hyalessa_sources`

日本大阪市立自然史博物馆：  
https://www2.omnh.jp/learning/ent/semi/minminzemi.html

日本环境省皇居外苑：  
https://www.env.go.jp/garden/kokyogaien/news/2018/09/post_294.html

用途：*Hyalessa maculaticollis* 约 7 月下旬至 9 月下旬、日中鸣叫。该资料用于日本来源媒体，不代表台湾季相。

## 5. 后续研究清单

- 为 *Platypleura kaempferi* 找到台湾种级成虫月份和日内鸣叫资料；
- 为 *Platypleura hilpa* 找到台湾/金门种级物候资料；
- 为 *Meimuna iwasakii* 找到其实际录音地区对应的物候资料；
- 补强 *Tanna sozanensis* 的种级月份范围；
- 核对全部中文名与 2026 年台湾物种名录的接受学名；
- 在建立正式配置前，试听媒体，确认文件内容确实与文件名物种一致；
- 获得 FFmpeg/ffprobe 或 VLC 探针后记录每份媒体的时长、编码、声道和循环接缝质量。

