# SV 4.0.0 原生图像映射与 UI 图集 (SV-C05–10)

## 已观察的原版证据
- 历史审计复验：408641 个资源；994 个未恢复路径；67225 个图像相关 BNTX/UI 封包候选。
- Catalog: pokemon/catalog/catalog/poke_resource_table.trpmcatalog，原生版本 6，已存 flatc JSON 含 1012 条记录、1004 个不同 icon_path。Species 908 对应 pm1012；原生 gender 取值 0/1，不等于已证明的 PKHeX 枚举。icon_big 以相邻文件名候选记录。
- 玛力露丽两个原生 BNTX 分别 100x100 与 256x256，均单纹理。
- 原生 itemdata_array.bin 按 pinned ItemDataArray schema 字段位置检查得到 1148 个不同 ID、562 个不同 IconName、28 条 ITEMTYPE_BALL。item_001 与原生 item_0001 文件和纹理名称存在补零差异；CANDIDATE_ZERO_PAD 不是确认映射。
- bag_pp_00.arc 与 status_poke_ribbon_00.arc 均为 SARC，每个 27 成员，timg/__Combined.bntx 分别 10、11 张原生纹理。后者包括 dummy_icon_ribbon^q 和 status_ribbon_base_00^s，不是缎带 ID 映射证明。

## 新模块
- SVPokemonIconMapping: 从原始 catalog 重新 flatc 解码、SHA256 与 manifest 核对、路径与原生引用对照。
- SVItemIconMapping: 原生 Id/IconName/ItemType，精确名称与补零候选分别记录。
- SVRibbonMarkAudit: 缎带纹理与路径候选证据；不推断 PKHeX RibbonIndex。
- SVUIArchiveCore: SARC SFAT/SFNT 边界、成员索引/偏移/哈希、BNTX 原生指针表及纹理名称、递归 SARC。未支持 magic 保留报告。
- tools/SV.BntxExport: 独立 Windows .NET10 CLI，源码链接现有 pinned BnTxx，不修改上游树。按原生序号单独输出基础 mip PNG；不支持的格式、数组或异常保留失败记录。Windows CI 验证两个真实图集共 21 张纹理是否完整解码，像素忠实度仍需独立验证。
- SVCompleteResourceCore --native-mappings：重新解析原生表，source_mapping 关联原版资源；已导出的 PNG 通过 business_mapping 反查。pokemon.sqlite 的 native_pokemon_catalog 保存原生角色字段和路径；不填充未经证实的 shiny 或标准 gender。模型仍不实际导出。
- CI 新增 native-mapping、multi-bntx 两个 job；报告与数据库 artifact 不含 PNG 原版素材。

## 命令
```powershell
$root = "Unpack/4.0.0/romfs/arc/data.trpfs"
python -m scripts.resource_pipeline.SVPokemonIconMapping --root $root --out ../SVNativeImageAudit
python -m scripts.resource_pipeline.SVItemIconMapping --root $root --out ../SVNativeImageAudit
python -m scripts.resource_pipeline.SVRibbonMarkAudit --root $root --out ../SVNativeImageAudit
python -m scripts.resource_pipeline.SVUIArchiveCore --root $root --out ../SVUIAudit --prefix appli/data
python -m scripts.resource_pipeline.SVCompleteResourceCore --root $root --out ../SVCompleteResources --expected-native 408641 --native-mappings
dotnet build tools/SV.BntxExport/SV.BntxExport.csproj -c Release
dotnet run --no-build -c Release --project tools/SV.BntxExport/SV.BntxExport.csproj -- <validated-bntx> <new-output-directory>
```

## 验收边界
本次实现不是全量 PNG 转换。需 CI 验收多纹理导出及真实业务关联，随后将每个嵌套成员的纹理 ordinal 与 parent/member-chain 接入标准交付库；对全量 BNTX、UI 封包运行批处理并审计未解码项。Ribbon/Mark 语义、道具补零原生选择器、异色规则和 PKHeX gender 仍需独立证据。不得将候选映射或同尺寸 PNG 宣称为原版像素完全一致。原始 RomFS 和 pinned upstream 不变。


## SV-I01–09 批处理与标准交付接入（2026-11-28）

PR #108 初次批处理 run 46101675400 的已完成任务：sample 21/21 PNG、ribbons 113/113 PNG、UI 953/953 SARC，32958 成员、24054 嵌套纹理结构记录。pokemon/items 在本次查验时仍运行中。两项其他 CI 的同源错误是 SARC BOM 字典键使用 bytearray，已修为 bytes；新提交的 CI 仍需验收。

新增 SVImageBatchCatalog，按 source_id + 完整 member_chain + ordinal 建立 native_image_member / native_image_texture；PNG 文件、尺寸、CRC、SHA256 复验后才写 asset/images。UI 结构记录没有 PNG 时 resource_id 保持 NULL。批次 scope、清单来源及计数不符时拒绝导入；标准目录原子发布。source_mapping 仅向已确认的独立单纹理容器传播，不把一个容器级业务 ID 扩散到全部图集成员。

本地运行（Windows；flatc 与 .NET10 已安装；所有输出目录必须不存在）：

```powershell
$root = "Unpack/4.0.0/romfs/arc/data.trpfs"
dotnet build tools/SV.BntxExport/SV.BntxExport.csproj -c Release
$exe = "tools/SV.BntxExport/bin/Release/net10.0-windows/SV.BntxExport.exe"
foreach ($g in @("sample","pokemon","items","ribbons","ui")) {
    python -m scripts.resource_pipeline.SVImageBatchExport --root $root --out "../SVBatch/$g" --group $g --decoder $exe
    if ($LASTEXITCODE -ne 0) { throw "Batch failed: $g" }
}
python -m scripts.resource_pipeline.SVCompleteResourceCore --root $root --out ../SVCompleteResources --expected-native 408641 --native-mappings --batch-root ../SVBatch/sample --batch-root ../SVBatch/pokemon --batch-root ../SVBatch/items --batch-root ../SVBatch/ribbons --batch-root ../SVBatch/ui
```

### 尚未闭合的语义证据

- SV-I06：IconName 精确路径映射与四位补零候选分别保留。需找到 ELF 中 IconName 到资源路径的实际 formatter/selector，并验证有前导零、无前导零及特殊名称；不能仅以存在同名 PNG 提升置信等级。
- SV-I07：113 张缎带证章 PNG 结构通过，不代表 113 个 PKHeX RibbonIndex。需原生 ID 到纹理名的表/选择器证据，区分 ribbon、mark、dummy 及 UI 基底。
- SV-I08：保留 Species/Form/GenderRaw 和 icon/icon_big 候选；不得将 raw gender 直接强制转换成 PKHeX Gender，也不得由文件名直接推断 shiny。需选择器及普通/异色/性别分支证据。
- PKHeX 兼容层仍需 pinned revision 的实际索引与语义对照；当前原生业务映射不能冒充 PKHeX ID。
- SV-I09：已提交标准导入器、合成回归测试及实际 batch 导入 CI；实际新一轮验收尚未完成。UI 全量 PNG 解码和像素独立对照未完成，整体 complete 仍为 false。
