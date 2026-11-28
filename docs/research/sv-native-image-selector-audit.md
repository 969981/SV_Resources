---
title: SV 4.0.0 原生图像选择器与 PKHeX ID 桥接
tags: [SV, ELF, Ghidra, PKHeX, ImageResources]
status: CATALOG_BUILDER_STATIC_EVIDENCE
---

# SV-I14–17 原生图像选择器研究

关联 [[sv-image-native-mapping]]、[[sv-complete-resource-layout]]、[[sv400-sysbot-mystatus-pointers]]。

## 固定来源与本轮工具

- Scarlet: Unpack/4.0.0/exefs/scarlet_main/scarlet_main.elf，SHA256 53776abb60a9d316b7b5365e0091cb7c971e62ffbf493e4541184f0d955aa79f。
- Violet: Unpack/4.0.0/exefs/violet_main/violet_main.elf，SHA256 84e1e6c1ae3d4122eb736045cda82d075a189c718e9ba024a9fa90ee726f7d30。
- Ghidra 12.2 C：此前扫描记录分别 97,871 / 97,873 份；本次需重新计数。
- [SVNativeImageSelectorAudit.py](../../scripts/resource_pipeline/SVNativeImageSelectorAudit.py)：读取 ELF PT_LOAD、原始字符串文件偏移/VA、相邻 ADRP+ADD 或 ADR 的机器码候选、Ghidra C 文件 SHA/行号及直接 FUN 调用候选。
- 地址转换暂按已有 Ghidra RVA+0x00100000 约定保留为候选，必须单独核对映射和真实反汇编，不将 decompiler 文本认作原始指令。
- [Actions](../../.github/workflows/sv-native-image-selector-audit.yml) 在两个版本分别扫描；不修改原始 ELF、ROM、Ghidra 文件或上游 vendored 源码。输出仅候选证据、摘要和短引用。

## SV-I14：道具路径格式化

已知原生 ItemData Id/IconName（1148 条记录），部分 item_001 → item_0001 是补零候选。搜索 icon_item、itemdata_array、IconName、item_%d / item_%04d 等锚点。优先验证调用者如何读取 IconName、是否进入格式化器、最终资源查找参数。数字后缀不能直接解释为 ItemID。特殊名称和多个 ItemID 共用图片保留独立样例。

## SV-I15：缎带及证章

113 张 PNG 已通过结构验收，不等价于 113 个 RibbonIndex。搜索 icon_ribbon、status_poke_ribbon、RibbonId/MarkId、akashi。确认索引来源、范围判断、表地址、元素步长、纹理加载路径、fallback；dummy/UI base 不参与正式 RibbonIndex 映射。必须证明 ID 到纹理的实际数据流。

## SV-I16：宝可梦图标

原生 catalog species/form/gender_raw 与文件路径已有精确原生引用，icon_big 仍是候选；pm 路径编号不等于全国图鉴号。搜索 poke_resource_table、PokemonIcon、PokeIcon、icon_big、shiny/rare/gender 锚点，追踪调用者及字段来源。以 100x100、256x256、性别差异、特殊形态、普通/异色和 fallback 作验收矩阵。文本匹配无法证明实际运行时选择。

## SV-I17：独立 PKHeX 参考空间

固定 [PKHeX 96e33e7](https://github.com/kwsch/PKHeX/tree/96e33e7432d900e5345afdfd117eabfac43f5bbd)，沿用既有项目研究引用版本。

- [PK9.cs](https://github.com/kwsch/PKHeX/blob/96e33e7432d900e5345afdfd117eabfac43f5bbd/PKHeX.Core/PKM/PK9.cs)：Species 通过 SpeciesConverter.GetNational9/GetInternal9 转换；HeldItem 读取 0x0A 的 u16；Gender 位于 0x22 的 bits 1–2。
- [Gender.cs](https://github.com/kwsch/PKHeX/blob/96e33e7432d900e5345afdfd117eabfac43f5bbd/PKHeX.Core/Game/Enums/Gender.cs)：Male=0, Female=1, Genderless=2；不能与 catalog gender_raw 自动等同。
- [Ball.cs](https://github.com/kwsch/PKHeX/blob/96e33e7432d900e5345afdfd117eabfac43f5bbd/PKHeX.Core/Game/Enums/Ball.cs) 和 [ItemStorage9SV.cs](https://github.com/kwsch/PKHeX/blob/96e33e7432d900e5345afdfd117eabfac43f5bbd/PKHeX.Core/Items/ItemStorage9SV.cs)：Ball enum 与道具 ID 属于不同空间，后者 28 个球类道具 ID。
- [Export-SVPKHeXImageIds.cs](../../scripts/reference/Export-SVPKHeXImageIds.cs) 使用实际 PK9 API 执行 1–1025 species 双向回读；直接枚举 Gender/Ball/RibbonIndex，导出 ItemStorage9SV 原始分类列表。该 JSON 为 PKHEX_REFERENCE_ONLY，不包含任何原生资源映射晋升。CI 仍待验证。

## 产物及后续准入

每版 strings.jsonl、arm64-xrefs.jsonl、ghidra-hits.jsonl、caller-candidates.jsonl、summary.json；另有 pkhex-reference.json。候选可能遗漏非相邻 ADRP+ADD、间接数据表引用、压缩或宽字符串；文本匹配可能包含非 UI 逻辑。需要逐候选核对真实机器码、调用参数数据流、原版文件输出样本，再写 source_mapping/business_mapping；仅凭同名或同号保持 CANDIDATE。当前未获得新扫描结果，不记录未验证的函数地址，confirmed_selector_rules=0。

## SV-N01–06 R2（2026-11-28）

Actions 46102264476 三项通过；下载朱紫 artifacts 15246331629/15245801921，逐条对比 strings、arm64-xrefs、caller-candidates，56/56、65/65、12/12 完全一致。PKHeX 实际导出 1025 species、28 球类道具、112 个 RibbonIndex 枚举名称。113 张缎带图不能按序号直接配对。

Ghidra 地址差值修正为 0x100000：原生 RVA 0092C640 -> Ghidra 00A2C640，Catalog 字符串 03AE2517。旧 bias 的符号关联需重跑。014A6CFC/014A6DF4 是盒子 pane 名称的二位/三位格式化，不是道具图片路径；014A67A4:32–79 为常量槽位调用。

Catalog 双版本反编译证据：00A2BD98 -> 011554AC -> 01157E38；01156FB0 将 /icon 句柄写入 builder+0x190。01157E38:175–197,1038 读取 species u16、form u16、gender u8，key = species | form<<16 | (gender_raw&1)<<32；1041–1088 对 icon_path 插入 /icon；1129–1136 保存条目 +0x138/+0x140/+0x148/+0x150 字段。011554AC 的 pm1120 四条特殊路径对应 local_24 key 4–7，不推断通用异色。01769F14 -> 0176ACDC -> 0176D374 是 UikitPokeIcon 注册链，不是已确认选择器；继续追 0176D574。02112F54 的 ItemData bin/bfbs 加载接收对象为 +0x1B30/+0x1B70，继续追 getter。

新增 SVNativeImageSelectorFocus.py，双版本核验八个原始 ADRP+ADD 锚点、17 个目标函数 B/BL 及 C 调用行；最近入口仅候选。新 CI 待验收；无完整 Ribbon、shiny、gender fallback 或大小图标运行时证据，不升级数据库映射。


## R3：Catalog 记录与 Uikit 注册描述符（2026-11-28）

Focus CI 46102794902 三项成功；双版本各 8 个原始锚点、254 个 B/BL、231 个 C 调用佐证、5 个字段证据。两个 Focus artifacts 15246407664 / 15246223016 已读取。011554AC -> 01157E38 的 BL 位于 Ghidra 01155630（word 94000a02）；0176D374 -> 0176D574 的 BL 位于 0176D414（word 94000058）；两版一致。完整函数边界仍依赖 Ghidra 入口近邻候选。

双版本 C 直接检查：01159C50 分配 0x158 对齐 8，0115B23C 复制记录尾部 qwords 0x27–0x2A（+0x138–0x150）；对 +0x150 指针调用 vtable +0x18 增引用，旧值及 0115A7D0 析构调用 +0x20。01159BB0 将 base prefix 与相对路径拼接，调用 00CF9768 创建字符串句柄，不是 PNG 解码。Catalog map 节点分配 0x170，返回数据起点与节点头应区分。

0176D574 分配 0xB0 对齐 0x10，调用 0176D6D0(node+0x10,param_4,param_5)。0176D6D0 复制描述符前四个 qword、持有引用，在描述符+0x20/+0x28/+0x30/+0x38 写 LAB_0214ACD0/02B2D8F0/02B2D8F4/02B2D900，并在 +0x40 保存捕获的 param_3[0]。换算 node 偏移为 +0x30/+0x38/+0x40/+0x48/+0x50。四个 LAB 均未找到独立 C 文件；不能推定哪一个是实际图标生成回调。节点与 Catalog 之间尚无直接证据。

新增 SVNativeImageConsumerAudit.py，按固定 SHA 扫描 Catalog 全局 047D8940/48、Uikit registry 全局 047DD008/10、注册 hash、四个标签及组合键/字段候选；读取标签原始 32 字节窗口和相关 B/BL。产物 callback-code-windows.jsonl、consumer-candidates.jsonl、direct-branches.jsonl、summary.json。偏移文本匹配只为候选，不升级映射。新 CI 待验收。


## R4：Catalog 查询链及回调入口（2026-11-28）

Actions 46103336278 三项全部成功。实际下载双版 artifact 15246199444 / 15245838670；各 584 候选、19 Catalog 全局引用、38 Uikit 全局引用、27 原始 B/BL。两版 callback-code-windows 与 direct-branches JSONL 字节完全一致，19/38 个函数地址集合也一致。此为 C 文本全局引用范围，不宣称覆盖所有间接调用。

- 00A9E0EC 与 013F728C 调用 011B047C 并返回结果 +0x140（空则 DAT_03C886BC）。013F728C 从 Pokemon 对象经 011B00EC 构建参数。011B0254 -> 011B0350 进行规范化。
- 011B0350：按 species u16/form u16/gender==1/flag6 组合 key；非零 flag6 特殊查询优先，随后原 gender、反 gender、form=0 原 gender、form=0 反 gender（仅原 form 非零）；失败返回 key 0x19。flag6 仍保留原始名。011B00EC 的 +5 byte 是由两组 u32 异或及阈值计算的异色标志，与 +6 独立；目前不证明 +5 到最终纹理选择。
- 011B047C 非特殊分支进入 manager+0x68 的 01E26330（后者读取 0x80/0x88 hash table，返回 node+0x18）；特判 0x3F3 和 form mask，使用 manager+0x70/+0x78 的另一表。Ghidra 011B047C 将 param_2 显示为 uint，调用者有 64-bit key，真实 ABI 必须以原生指令为准。01E26330 还有 flag bit33 归一及 +0xF0 间接过滤回调，不能忽略。
- 00A65EBC / 014C18BC 分别查询两个 gender key，00A65EBC 结合 Personal 表数据生成 0..7 选择索引候选，尚不认作纹理序号。00F51108 也保存独立 shiny byte。
- 0214ACD0 原始 6 指令 f9400068 b9400109 f9400021 f9400042 8b090103 14000001：读取并解引用参数、计算地址、跳到 0214ACE8。02B2D8F0 = RET；02B2D8F4/02B2D900 均为 LDR X8,[X0]; STR X8,[X1]; RET。两版相同。此为适配器/复制操作，非直接选择算法；0214ACE8 未有独立 C 导出，须追原始函数体。
- 新增 SVNativeCatalogQueryAudit.py：固定 ELF SHA，校验四个回调指令前缀，提取 0214ACE8 的 128 字节窗口，扫描目标调用和 19 个全局引用；fallback_key 是注入 lookup 的候选转写，合成测试不等于原版行为。新 CI 未验收，未写入正式映射数据库。下一步按 query-branches/query-callers 定位 Getter 上层及回调后续机器码，确认真实 64-bit ABI、flag6、异色/大小分支。


## R5：面向 UI 的 Getter 消费及显示索引（2026-11-28）

批量图片导出/SQLite 入库 Actions 46103336291 的五组任务全部通过；每组独立导入验收成功，不宣称完整多组正式数据库已合并。查询链 Actions 46103854071 的 PKHeX job 已通过，双 ELF 扫描仍进行中。

### 00A65EBC 显示索引的精确候选转写

两版 C 00A65EBC:26–59 一致：分别查询 bit32=0/1 的两条 Catalog 记录；00E9D320 查另一张按 species*10000+form 键的表；再读返回 FlatBuffer 表的 vtable offset 0x1C 对应 byte（personal_code）。设 both=两条记录均存在，low=param_4&1。优先 personal_code==1 -> 2+low；==3 -> 6+low；其余 gender_raw==0 且 both -> 2+low；gender_raw==1 且 both 或 personal_code==2 -> 4+low；否则 low。param_4 的来源、personal_code 枚举及返回值到纹理/材质/布局的消费者尚未闭合。特别不能把 bit0 直接认定为 Shiny。

00F51454 也是双 Catalog key 存在性判断，00F51108 将其结果写入另一记录 +0x56，而独立异色计算结果写 +0x55。017DAC64 消费 Catalog 查询结果并处理对象引用，仍不能认作已证明 UikitPokeIcon 纹理消费者。00A9E0EC/013F728C 的 +0x140 路径读取两版一致。

### 回调和调用点定向反汇编

旧的两版 callback-code-windows.jsonl 只包含 0214ACE8 的首两条字（a9ba7bfd / a9016ffc）；没有完整回调体，不能从这两条确认业务行为。GitHub 默认分支搜索没有返回 Getter 调用者。新增 SVNativeIconUIAudit.py：原始 ELF SHA 检查，Capstone 5.0.3 固定版本，提取 0214ACE8 的 0x200 字节窗口（不保证函数边界），按真实 B/BL 目标扫描 00A65EBC、013F728C、00A9E0EC、00F51454、0214ACE8；保存每个调用点前后指令、C 文本引用上下文和 SHA。合成测试覆盖 Personal code、gender、both、低位 flag 的全部定义域组合。工作流将这一步移至全量扫描前，以便尽早取得关键产物。

生成 callback-disassembly.jsonl、getter-callsite-disassembly.jsonl、getter-c-consumers.jsonl、summary.json。下一阶段必须依据真实 artifact 核实 X0 返回值之后的数据流、回调内分支目标及纹理加载参数；当前新 CI 未验收，未升级正式映射，不宣称已闭合 Catalog/UI。


## R6：DrawData Variant Key 与资源请求消费者（2026-11-28）

PR #108 head 0c1cb56 九个工作流均通过。Actions 46104202539 三项成功；实际下载 15247165549 / 15246901305（UI）和 15247410091 / 15246703403（Catalog Query）。双版 UI 指令及 callsite JSONL 字节一致：128 回调指令，14 直接分支（00A65EBC=5、00A9E0EC=1、00F51454=1、013F728C=6、0214ACE8=1），8 个 C 消费者函数。Query 各 51 分支、31 候选、19 全局引用函数、4 回调前缀。尚无实机证据。

00A65EBC：00A4DEF4 调用后 00A4DF20 STP W8,W0,[X19,#0x24] 写 +0x28；00A6554C 调用后 00A65554 MOV W1,W0 返回变体键；00A657D0 / 00A65858 / 00A65BF0 是 00A655BC 中的构建/查找调用。00A655BC:86–100、150–165、287–310 及原生诊断 GetDrawDataArray / pokedex_data_property.cpp 证明变体键用于图鉴 16-byte DrawData 记录比较。00A6608C 确认 vector 以 0x10 为步长复制/追加。记录 +0x00 species u32、+0x04 form u32、+0x08 variant u32、+0x0C extra u32（语义未知）。Species 0x365 有 extra=0..6 的扩展记录，0x385 form=1 有 odd variant 过滤；保留 raw ID。00A655BC 在 +0x00 写匹配位置（u8），未命中回退 0；该位置不同于 0..7 variant key。00A65EBC 不是已证明的 BNTX ordinal 或动画状态；low bit 来源仍需独立追踪。

013F728C -> 01DC0D88/01DC3390/01DC43F8 -> 00CF9884 字符串句柄 -> 01DC1B80。后者先 0181E6B8 比较路径 hash，必要时 014ACDD4 重置旧请求；再 011A6B30 规范化 data/ 路径并构建描述符，按 DAT_04836760 +0x2A0/+0x2A8 的指针数组选对象，调用 010614BC(object,descriptor,0)。010614BC 对路径 hash 与 mode 比较并更新对象 +0x40 指向的 pending 描述符；对象 +0xA0/+0xA4/+0x1E4 参与请求状态。014E6800 也进入 0181E6B8/010614BC。未证明实际 BNTX 解码、材质或纹理绑定。00A655BC/00A6608C/00A4DBBC/01DC1B80/010614BC/011A6B30/014E6800 双版 C 函数体完全相同（排除前四行版本头）。

0214ACE8 真实 128 条指令中 0214AD1C BL 0104B474（查找对象），0214AD84 BL 0104C208（复制容器），0214ADD8..0214AE10 FNV-1a64 字符串 hash，随后按 bucket 数及 key 查找；条件分支可至 0214C4E4，原 0x200 窗口不足以闭合 CFG。暂未找到与 00A65EBC 的直接数据流。后续应扩大有界 CFG、追 010614BC pending 请求消费者以及 DrawData +0x08/+0x0C 的最终绘制入口。不得晋升纹理 ordinal 映射或宣称 UI parity。


## R7：Pending 描述符、双槽位与 DrawData 消费者搜索（2026-11-28）

02169C28 确认 active index = u32(object+0xA0)，范围 0..1；返回 *(object+0x60+index*0x20)+0x68。02169B78 按 DAT_04836760 管理器 +0x2A0/+0x2A8 数组索引获取该描述符，复制 qword 0..4 与 +0x28 u32，引用计数持有 qword 0/4；越界返回空描述符与 FNV offset basis。010614BC 写入 *(object+0x40) 的同类字段和 +0x30 mode。+0x2C 尚未确认。路径、hash、长度、句柄名称依据 011A6B30，保留候选语义；不是宣称完整结构大小。

010614BC 去重：flag +0x1E4 非零时清零并直接写 pending；flag 为零，state +0xA4=0 直接写，=1 取与 +0xA0 相反槽位，=2 取当前槽位（范围检查）；其他非零 state 返回 0。比较 slot resource hash 与 mode(+0x98)，并检查 pending 的 hash/mode；满足条件返回 0，否则复制描述符返回 1。没有证据表明 1 即加载完成。014ACDD4 在 +0xA8/+0xB0 有效时，通过 0113CA0C (vtable +0x50/+0x58) 获取对象，将 object+0xC8 写入其 +0x18 指针指向的 index*0x10+8 条目（index=object+0xC0），置 +0x1E4=1。不是已证实释放/清空所有请求。双槽位是已证实布局，GPU 双缓冲语义未确认。

00A655BC 根据 mode 0/1/2 检查 Personal 记录 vtable slot 4/5/6（offset 8/10/12），00A65D24 读取 species record 对应的三个 form bitmask (+0x18/+0x1C/+0x20)；遍历 form、gender、两个标志位；构造 DrawData 列表后按 form/variant 寻找选中位置。不能把 mode 直接命名为游戏版本或图标大小。02169C28/02169B78/014ACDD4/00A65D24/0113CA0C/011A6EB8/01221998 两版 C 函数体（除头四行）完全一致。

新增 SVNativeDrawRequestAudit.py，固定双 ELF SHA，Capstone 5.0.3 逐指令解码，0214ACE8 起 0x1A00 有界直接 CFG，区分未跟随的调用/间接分支/区域外边；12 个目标原生 B/BL 调用点及 C 两跳调用引用，另筛同变量 +0x40、+0xA0/+0xA4 等共现候选。输出 callback-reachable-instructions.jsonl、callback-cfg-edges.jsonl、request-field-candidates.jsonl、draw-request-callers.jsonl、draw-request-branches.jsonl、summary.json。测试检查有界 CFG 和不同对象变量不混合。新脚本与测试、工作流均已提交；尚未取得新 CI 产物，因此 pending 执行器及 DrawData 最终绘制消费者仍未闭合。字段共现不是对象身份，直接 CFG 不是完整运行时控制流。


## R8：DrawData 导航消费者及状态写入者筛选（2026-11-28）

Actions 46106241005 双版 draw-request artifact 已实际下载：Scarlet 15247329190 / Violet 15247319241。各 354 字段候选、57 个直接 C caller、437 C reference rows、300 原生 B/BL、1664 bounded reachable instructions、1946 CFG edges、136 未跟随边。callback-cfg-edges、callback-reachable-instructions、draw-request-branches 三份 JSONL 字节一致；C 文本报告含各版本 SHA，不宣称字节一致。1664 等于整个 0x1A00 窗口指令数，有界遍历并未证明完整函数边界；间接调用、noreturn 及异常路径需继续验证。

00A655BC 三个直接上层：00A4D72C 从 owner+0x2C+species*0x18 生成 owner+0x61E8 的数组，将首字节选中位置复制到 owner+0x622A；00A4E2B0 根据列表长度以 (old+1)%count 前进；00A4E7FC 以 (old+count-1)%count 后退；当前列表索引在 owner+0x6228。普通分支 mode=0/1/2 选择 owner+0x6098/+0x6108/+0x6178 列表；另一分支 owner+0x64B8 非零，读取 owner+0x6480/+0x6488 的 32-byte records 并经 00A4E450，重置两个 DrawData index。上述为导航与选择数据消费，尚非最终绘制消费者。

资源请求：0106148C 是 manager+0x2A0/+0x2A8 的索引提交包装；02169CA8 同一数组的刷新包装。014ACC4C 先在旧关联有效时调用 014ACDD4，更新 +0xA8/+0xB0/+0xC0，然后读取下层 +0x18 数组第 index*0x10+8 项并保存到 +0xC8；014ACDD4 将 +0xC8 写回该项并设置 +0x1E4。这支持关联条目原值保存/恢复，不能据此命名为纹理指针。0181E2BC 和 00A6F134 分别调用数组 index 0xAA/0xAF 的 010614BC，mode=0。0214C514 创建/复制 descriptor 字段至新对象 +0x40..+0x58，调用 owner vtable+0x120 和 +0x80；未证明它是 Pokemon texture binding。

本轮排除 0087A310（字段为连续参数输入）、0078FD58（序列化字段读取）、015C52EC（uint32 指针索引被误当字节偏移）、02F12390（float 字段）、0323D260（指针结构）等共现候选。尚未确认真正的 +0xA0/+0xA4 写入者。新增 SVNativeRequestStateWriterAudit.py：SHA 固定双 ELF 扫描 STR/STUR W/X、STP W 偏移形式的真实 store，排除 SP，分别标记写覆盖 +0xA0/+0xA4 的地址、原始字、基址寄存器与附近函数，排名保留所有候选，前 80 个附机器码上下文。测试覆盖单独/成对写入及排除 LDR/SP。此扫描仍不涵盖所有别名、寄存器偏移及间接写入，最近 C entry 不是已证明的函数边界。新工作流待验收，禁止宣称完整生命周期、最终绘制或纹理映射完成。


## R9：DrawData 选中记录、逆向变体编码与状态写入报告（2026-11-28）

Actions 46106241005 三项全部通过。Actions 46106556438 的双版 StateWriter 报告已下载并解压验收（Scarlet 15247988144 / Violet 15247953246）：各 848 个最近 C entry 候选、1171 条 store 指令，其中 642 个候选覆盖两个字段。除 C SHA 外两份 JSONL 逐条内容一致。全流程在检查时仍运行。实际排名候选核对：020FBF18/020FCAF8 是大量连续字段复制/恢复；010CCB5C 是大型分派中的一般字段写入；008C1318 是 shader constant buffer 查询；033BCDB0 写入长度/偏移类值；021669A4 写入多个 -1；00FDFF3C/01D9BAC0 属于另一全局对象。没有确认它们属于 010614BC 的请求对象。02167B74 被归入最近的 02167614 C entry，而 C 文件只描述较短函数，说明最近 entry 不可作为边界。仍需对象 vtable/构造器、寄存器别名与真实控制流证明，不能宣称已恢复 active slot 写入者。

00A4E034：当 owner+0x64B8=0 时，读取 owner+0x622A u8，按 vector begin/end (+0x61F0/+0x61F8) 检查范围并选择 16-byte record。生成 32-byte 显示参数结构，8 个 u32：+0x00 Species、+0x04 mode 对应编号（24-byte species record +4+mode*2）、+0x08 Form、+0x0C 00A64A1C 返回值、+0x10 Variant、+0x14 首个 00A65174 成立的分类或 3、+0x18 Mode、+0x1C Extra。另一列表模式直接复制 owner+0x6480 中 32-byte record。不是已验证最终 renderer。

00A4E9A0/00A4EB30 在 DrawData 数组内循环前进/后退；读取 selected record 的 species/form/variant/extra，然后传 00A63FB0。Variant=4/5 -> category 1，6/7 -> 2，其他 0；flag 为 odd variant (1,3,5,7)。00A63FB0 将 form&0xff | (category&0xff)<<8 | (flag&1)<<16 | extra<<24 打包为 u32，并按 mode 0/1/2 写入每个 species 0x20-byte 业务记录的三个字段（相对 record 起点 +0x14/+0x18/+0x1C；以 00A63FB0 的 lVar10+0x54/+0x58/+0x5C 为准，record 起点为 lVar10+0x40）。与 00A65480 读取 mode 对应 packed value 的路径相呼应；尚不独立确认 flag 和 category 的最终 UI 语义。00A4ECDC 读取 selected Species 在另一列表查找索引。00A4E034/00A4E9A0/00A4EB30/00A63FB0/00A64A1C 双版 C 函数体除版本头完全一致。

新增 SVNativeDrawDataDisplayAudit.py，扫描所有 C 对 +0x622A 及同对象相关字段引用，输出 drawdata-index-candidates.jsonl、drawdata-display-callers.jsonl、drawdata-display-branches.jsonl、summary.json；固定 ELF SHA，直接 B/BL 证据与 C 上下文。合成测试覆盖全部 0..7 variant 逆向分类与 packed u32。新 CI 待验收。下一阶段优先确认 00A4E034 输出的 32-byte 显示参数消费者、对象构造/vtable 及 state writer 的基址身份；不晋升纹理映射。
