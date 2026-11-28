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
