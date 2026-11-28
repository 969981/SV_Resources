# Research notebook

Store subsystem-focused notes here. Start from [the technical note template](TECHNICAL_NOTE_TEMPLATE.md) and link completed and in-progress notes in this index.

Initial proposed topics (not claims of completion):
- `scarlet-violet-exefs-diff.md` — main/NPDM Build IDs and instruction-level differences
- `trinity-container-index.md` — TRPFD/TRPFS/ONEPACK index and extraction verification
- `trevt-prefetch-format.md` — event and prefetch binary structures
- `resource-file-identification.md` — resource hashes, file magic and parser coverage

Keep evidence statuses visible. Do not present planned work as completed.

## SV 4.0.0 Lua / Haxe 源码还原工程（SLR 1.0）

- [BLUA → 可重编译 Lua / Haxe 的里程碑与任务路线图](sv-lua54-source-reconstruction-roadmap.md) — M0–M6、11 项可复验任务、六个 BLUA 输入、PokeDocs 符号恢复、Lua 5.4 AST/编译与 Haxe PoC；当前 **IN_PROGRESS**（M0/M1 首轮通过），跟踪 [EPIC #73](https://github.com/969981/SV_Resources/issues/73)。
- [SLR R7 Native：Lua VM 分派表与 OP_CLOSURE 逐条反汇编](sv-lua54-r7-native-opclosure-dispatch.md) — 紫 4.0.0 ELF 原生 opcode 79 → main+0x453FC、luaF_findupval 复用链、CallInfo.savedpc 与 GDB 只读取证方案；**实际 guest 对象身份尚 NOT_OBSERVED**。
- [SLR R7：实机 UpVal*/Table* 身份验收与 ELF 锚点](sv-lua54-r7-runtime-upval-table-identity.md) — 原版紫 4.0.0 ELF/BL、root PC48/49/50/12242 重读，GDB 装载观察及脱敏运行时日志校验器；**实际 UpVal* 和 Proto752 调用仍 NOT_OBSERVED**。
- [SLR R6：__newindex 字段登记与 R13 元表别名审计](sv-lua54-r6-metatable-newindex-alias.md) — Proto17 原生 `__fields__[key]=true; rawset` 语义严格校验、PC48/49/50 三个 R13 捕获；元表堆对象别名与完整 mainBody 实机行为仍 NOT_OBSERVED。
- [SLR R5：mainBody 的 Haxe Lua 元表、辅助闭包与 Upvalue 静态链](sv-lua54-r5-mainbody-haxe-runtime-captures.md) — root PC42→43→50→12242 溯源、56 条 C→F 方法捕获、40 个类 Hash；实际游戏运行时仍 NOT_OBSERVED。
- [SLR R4：可审查 Rust 补丁与上游 Lua5.4 真实可执行回归](sv-lua54-r4-upstream-rust-patch-runtime-ab.md) — 标准 git apply 修复、固定 100/100 原生严格编译、10/10 上游 Lua 程序行为 A/B；Proto752 真实 Upvalue 与游戏 C API 仍待验证。
- [SLR R3：完整 Proto752 的 HIR SETLIST nil 容量恢复](sv-lua54-r3-proto752-hir-nil-preallocation.md) — 原版数组长度反例 4/8 不等价、补足原始容量后 8/8；临时 patched unluac-rs v1.4.5 完整 2,071 指令严格反编译和 luac 编译通过，固定 100/100 语法通过。**完整游戏行为等价仍未验证。**
- [SLR R2：Proto752 的 NEWTABLE→SETLIST 归属与原始字节码 A/B](sv-lua54-r2-proto752-ownership-ab.md) — PC649–665 的 17 条原生指令已链接到安全限定的 Lua 发射器；生成源码和重编译版本各 163/163 原始字节码 A/B 通过。**不是完整 Proto 752 反编译。**
- [SLR R1：SETLIST/Upvalue/C→F 原生追踪与最后一个 HIR 缺口](sv-lua54-r1-setlist-upvalue-cf.md) — 24,085 条 C→F 赋值、54,803 条 Upvalue 词法捕获、509 个已映射命名空间候选；unluac-rs v1.4.5 的 100 原型静态严格语法通过率 99/100，最后 residual table-set-list 位于 main_dynamic Proto 752。
- [SLR R0：六个原生 BLUA 无损 IR 与 100 函数严格反编译基准](sv-lua54-r0-native-ir-benchmark.md) — 46,084 Prototype、2,715,837 指令、6/6 字节级 roundtrip；97/100 严格反编译样本通过 Lua 5.4 语法检查，3 个 SETLIST 降低失败。**不代表运行时语义等价**。

## Lua symbols (SV 4.0.0 / PokeDocs)

- [SV Lua C/E/F/S Hash 空映射恢复](sv-lua-hash-recovery.md) — 48 条 FNV-1a-64 精确 Hash 候选；保留原始文件、独立 merged TXT、可重复脚本和验证工作流。证据等级：`HASH_EXACT_CANDIDATE`，非原生运行时语义确证。

## Lua 方法定义证据（跨版本）

- [C 类与 F 方法源码结构索引](sv-lua-hash-context.md) — 18,948 条旧版原始定义，795 个未命名 C 类的文件定位；不冒充 SV 4.0.0 原生语义证据。

## ZA Lua symbols

- [ZA Lua C/E/F/S 空映射恢复](za-lua-hash-recovery.md) — 70 个 Hash 行精确匹配（69 种名称），完整候选 TSV、merged TXT、测试与 CI；上游 PokeDocs 不变。

## SV TREVT / TRPRE 原生事件与资源哈希

- [SV 4.0.0 原生关联证据：事件状态、FNV 哈希算法与 Prefetch 36 个名称恢复](sv-event-prefetch-native-links.md) — 17,714/17,760 个路径哈希关系可验证，保留剩余 46 个未知键和条件运行时语义的证据边界。

## ZA Lua 第二轮可复核证据

- [ZA Lua 完整 Hash 与原始行号/重建源码证据](za-lua-hash-recovery.md) — 578 个精确命中，其中 566 个具第三方固定源码 `@:hashAbi` 对照，原始空白剩 195（S 117、F 75、E 3）；不宣称已原生运行验证。

## SV 4.0.0 whole-file Lua native reverse engineering

- [直接读取 main.blua / main_dynamic.blua 的 C→F 原生关系](sv-lua-native-4.0.0.md) — 23,727 条真实 `prototype` 方法赋值、1,076 个原生 C 方法拥有者、25 个未知 F 的使用上下文，以及 14 个 Gem Setting 窗口回调接收对象；**不拆分大文件**。

- ZA Lua 第三轮：详见 [完整原始行号与事件源证据](za-lua-hash-recovery.md)，累计 611 条、第三轮新增 33、剩余 S 116 / F 43 / E 3。第三方源码不是原生确认。

## SV 4.0.0 Lua：直接读取整文件的 C/S/F 原生进展

- [C 类静态 S 闭包 + F 精确名称恢复（第三轮）](sv-lua-native-4.0.0-followup.md) — 103 个 C 新增静态闭包证据，281 条 C→S；213 个 C 全局注册；4 条新增 F 完整 Hash 命中。原始 `.blua` 和 PokeDocs 均不拆分、不覆盖。
- [小型原生证据 TSV/JSON](../../tools/PokeDocs-Supplement/SV/Hashlists/Lua/native-4.0.0/) — 无原始大文件，仅函数赋值、原始 PC 和独立候选。

## ZA Lua 第四轮：未命名符号与原生证据缺口

- [ZA Lua 剩余 116 条 S 的全部引用位置及原生证据入口](za-lua-native-evidence-gap.md)：85 个核心 Haxe + 5 个事件文件；258 条声明/调用/读写引用；F 43 / E 3 保留未知；没有伪称已原生 Lua 验证。

## SV 4.0.0 第四轮 Lua C/F/S 核对

- [7 个 C 类 `SETTABUP` 注册、12 个 F 原生调用、12 个新 S Hash](sv-lua-native-4.0.0-phase4.md) — 含 `GetInt8` 的精确 FNV 计算、S 增量工作流与证据等级。

## 朱紫遭遇到 PKHeX 数据库的证据链

- [SV 4.0.0 → PKHeX Gen9 遭遇结构与实际 .pkl 对账](sv-pkhex-gen9-encounter-bridge.md) — 原生表、pkNX 聚合流程、场景与版本条件、野生/固定/团体战/活动模板差异；工具与 CI 证明参考数据，不冒充重新提取 SV 4.0.0。

## 原生 4.0.0 遭遇包精准恢复

- [SV 4.0.0 原生 61 项遭遇文件与 11 个 Trinity 包的定位、提取和 PKHeX 对账](sv-4.0.0-pkhex-native-recovery.md) — Obsidian 中区分原始索引证据、真正的 61 项文件提取证据，以及尚未闭合的 Havok TRCOL / pkNX 合法性重建。

## 朱紫 4.0.0 地图碰撞间接依赖

- [原生 TRSCN → Havok TRCOL 动态引用与 PKHeX 遭遇几何闭合](sv-pkhex-trcol-collision-closure.md) — 从 TrinitySceneObjectTemplate 的第一子对象读取 CollisionComponent union，识别真实 TrcolFilePath，定位额外包与验证 SHA，明确与 PKHeX 参考遭遇数据库的证据分界。

## 186←176 最低等级与 #5046 重复点位的原始因果追踪

- [186←176 四条原匹配损失、PointData #5046／5072／5257 重复原生候选与五模式 focused trace 验收边界](sv400-186-min-only-and-worldend-5046-duplicate-source.md)：原始基线观察可复核；五模式变体因果回放仍需实证，不更改默认 `.pkl`。

## 野生 676 / 固定 203 参考残差与零损失研究

- [SV 4.0.0 原生 61+223 来源审计：676 条野生差异（372 上限／220 下限／74 双侧／10 多区间）与 203 条固定差异（189 额外 158 研究候选／14 独立原因），保护已匹配 26,185／774 条](sv400-reference-gap-676-wild-203-fixed-zero-loss.md) — 只读 SHA 固定来源差异诊断，不修改任何正式 `.pkl`。

## 4.0.0 原生六方案等级与 PointData #5046 最终 A/B 证据

- [实际 ROM→pkNX 六种等级 A/B：raw-max-only 439／389 保留；PointData #5046 七条件来源区域的四次拒绝、零序列化变化](sv400-original-rawmax-5046-verified-results.md) — 已通过 Actions #42538746081（61 项遭遇源文件、223 TRCOL），只读研究，不是游戏 PK9 合法性保证。

## 北上乡 158 跨区与六组等级的原始碰撞证据

- [SV 4.0.0：CrossFrom=158 真正源碰撞区域、0f/30f 容差和六组 Absorb 链](sv400-cross158-original-collider-six-level-merges.md) — 绑定原始 PointData 索引、TRSCN/TRCOL SHA、SourceCollisionArea；分清已核对参考差异与仍待真实 Actions 验证的新增诊断。

## ROM 原始资源→五张 .pkl Release 与 178 碰撞所有权实验

- [SV 4.0.0 从原始 Trinity/61 M2/223 TRCOL 到五张 PKHeX .pkl：完整 FlatBuffers/Havok、8B/20B/24B 格式、固定 SHA、手动发布与 178 的 source-collider A/B 硬验收](sv400-original-rom-to-pkl-release-and-178-owner.md) — 新发布工作流 [sv400-native-pkl-release.yml](../../.github/workflows/sv400-native-pkl-release.yml) 默认只验证基线、发布需显式同意；实验默认关闭，源 ROM/PKHeX 官方数据不变，游戏 PK9 合法性仍待实测。


## SV 4.0.0 原生 PKL 与 PKHeX 完整差异（2026-11-10）

- [原生 5 张 .pkl 对照固定 PKHeX 的完整 Obsidian 报告](sv400-native-vs-pkhex-full-comparison-20261110.md)：Wild 29,840 / 26,861，严格相同 26,185，原生独有 3,655、参考独有 676；Fixed 977 / 977，完全一致 774，差异 203 / 203；三地区 700 个普通 Raid 字节完全一致。
- [完整 14 份 CSV、逐文件 SHA256、比较汇总 JSON](data/sv400-native-vs-pkhex-20261110/README_对比报告.md)：666 条野生等级范围配对、10 条残差、Location 178 的 142 组重点，以及 Fixed 189 条仅多地点158配对和 14 条残差。均为历史原始 ROM 生成和固定 PKHeX 参考的静态对账，**不是游戏运行时合法性证明**。

## 真实原生 4.0.0 → PKHeX 合法性模板生成

- [朱紫 4.0.0 原生 → PKHeX 遭遇库：野生／固定／Raid 原始算法、独立 .NET 10 CLI、SHA 证明和逐字段对账](sv-pkhex-encounter-native-regeneration.md) — 详细说明 `EncounterSlotDumper9`、`FixedSymbolDumper9`、18 张团体战原始表的生成路径；TRCOL 不齐时仍保留可独立验证的原生 Raid 输出。


## SV 4.0.0 Haxe 源码恢复

- [SV 4.0.0 Haxe 目录、HashAbi、原生 Proto/PC、验证证据](sv-lua54-haxe-reconstruction.md) — SVScripts/ZAScripts 对照、当前已恢复范围和验收标准。
- [SV 4.0.0 R8：ZAScripts HashAbi/cppbindings/后处理与原生 Proto → Haxe → Lua 32/32 差异测试](sv400-haxe-zascripts-native-differential.md) — 原生字节码独立行为验收和批量扩展准入门槛。
- [SV 4.0.0 R9：field/battle/event 3,892 个原生 Proto/PC 候选及三个原生 RETURN0 Haxe 实例方法](sv400-haxe-field-battle-event-promotion.md) — 从原生指令恢复 3 个实例方法并完成 41/41 差异测试。
- [SV 4.0.0 R10：Lua 5.4 CFG/HIR/AST→Haxe 非空方法、56/56 原版差异测试与 64 个可恢复候选](sv400-haxe-r10-cfg-hir-ast-lowering.md) — 受限发射器和原生字节码验收。
- [SV 4.0.0 Haxe R11–R13：59 条字面量方法、GETI/SETI/LT/MOVE、三条 GETFIELD/SETFIELD 正式 Haxe、280/280 原始 Lua A/B](sv400-haxe-r11-r12-r13-native-lowering.md) — 两层 __index/__newindex 事件、嵌套表快照和异常前状态验收，游戏运行时尚未观察。
- [SV 4.0.0 Haxe R14：动态 SETFIELD、双 SETI 共享引用图、两次 EQI 分支，原版 329/329 A/B](sv400-haxe-r14-dynamic-field-shared-alias-branch.md) — 4 个具 Proto/PC 和 HIR 证据的方法，完整表快照、异常前状态、元方法事件和共享引用对账，游戏 VM 仍 NOT_OBSERVED。
- [SV 4.0.0 Haxe R15：原版 SELF/CALL/TEST、CFG/SSA 返回合流，357/357 模拟宿主 A/B，以及 886 条有界调用方法的 φ 候选扫描](sv400-haxe-r15-engine-call-cfg-ssa.md) — 两个有实际 Proto/PC 证据的方法已晋升 Haxe；引擎实机状态仍 NOT_OBSERVED，744 个合流只是只读候选。
- [SV 4.0.0 Haxe R16：双原版 ELF、ZAScripts cppbindings cE35B3EB3 / f558733FC 绑定线索、原始 Lua CALL 参数数量差异与保守 Memory SSA](sv400-haxe-r16-native-cppbindings-memory-effects.md) — 静态交叉验证及 只读 guest 轨迹协议；仍缺实机 CFunction*／TValue* 证据，禁止宣称原生引擎等价。
- [SV 4.0.0 Haxe R17：cE35B3EB3 原生方法注册表、f558733FC 指针 0x1959E40、Lua 参数 1/2 与离线 GDB](sv400-haxe-r17-native-registration-guest-call.md) — 双 ELF 原始机器码/重定位已通过，Ghidra 定点分析单独验收；真正 CClosure/child 身份与游戏运行时仍未观察。

## SV 4.0.0 新建训练家 ID32 / 双原版 ELF（Obsidian）

- [总览：新建训练家身份和 ID32 保存块结构](sv400-new-save-trainer-id-elf.md) — 朱紫双 ELF、KMyStatus 0xE3E89BD1、PKHeX 字段、原生函数地址、真实结论边界。
- [原生 ARM64 逐行汇编、原始指令字节和动态指针链](sv400-trainer-id-native-asm.md) — FUN_0168D238/FUN_020F8D00、MOVZ/MOVK、ELF offset/RVA/Ghidra 地址换算、直接调用者。
- [初始化器：FUN_0168D138 清零 0x68 字节和版本/语言/默认字段](sv400-trainer-id-initializer.md) — 朱紫相同 C 与 Ghidra 参数数量不一致的 ABI 验证关口。
- [新建→首次 ID32 写入→保存→重启读回的实机验收](sv400-trainer-id-validation.md) — 明确 ID 生成器、seed、保存 ACK 与 Switch UserID 仍 UNKNOWN；只读观察方案。

## SV 4.0.0 原生训练家 ID32 与 SysBot RAM 指针链（R4）

- [原版 21 KB ELF 逆向整合 Obsidian 文档（含 R4 修正）](sv400-new-save-trainer-id-elf-consolidated.md) — 保存此前的完整技术笔记，追加 setter/getter、指针链、X0 ABI 更正。
- [SysBot 4.0.0 MyStatusPointer → 双 ELF ID32 的逐层对账](sv400-sysbot-mystatus-pointers.md) — 本地 MyStatus、Config、Box、TradeMyStatus 分离；运行时两条指针链 A/B；原生 setter/getter/TID6 函数；Actions 双版交叉引用核验。
- [定向只读双版本交叉引用扫描](../../scripts/Trace-SV400-SysBot-MyStatus-Xrefs.py) — 固定 ELF SHA、原始 Ghidra C 97,871/97,873 文件、独立 Actions 证据。**setter 上层与 guest 物理地址一致性仍 NOT_OBSERVED**。

## SV 4.0.0 MyStatus 运行时指针一致性（准备就绪，尚未实机观测）

- [SysBot ↔ ELF MyStatus 0x68 实机一致性验收](sv400-mystatus-live-parity-verification.md) — 只读 Wi‑Fi botbase、完整 A/B 数据比较、三条公共管理器链辅助验证、多次稳定采样、脱敏报告与严格证据边界。
- [只读实机探针](../../scripts/Probe-SV400-MyStatus-Live.py) — 只发送查询类命令；[12 项合成单元测试](../../tests/test_sv400_mystatus_probe.py) 与 [对应 CI](../../.github/workflows/sv400-mystatus-live-probe-tests.yml) 仅验证工具正确性，不宣称真实 Switch 数据已读到。

## SV 4.0.0 蓝莓 BP / BBQ 免 Mod 运行时与存档研究（Obsidian）

- [蓝莓 BP 钱包 SCBlock、MissionDef 奖励字段、原生结算链与实机验收](sv400-blueberry-bp-no-mod.md) — 《紫》4.0.0 历史 ELF/BLUA 静态地址、sys-botbase 候选指针、PKHeX 无 Mod 改存档、单任务 9,999,999 BP 实验方案；**到账、保存和重载仍 NOT_OBSERVED**。

- [SV 4.0.0 图像资源审计 / SV-001–013](sv-image-resource-audit.md) — 原生清单、图像分类、候选映射及验证边界。

- [SVCompleteResources 标准资源目录](sv-complete-resource-layout.md) — 与 ZA 对齐的图像、模型、地图、数据库输出契约及原版路径。

- [SV 原生图像映射与 UI 图集](sv-image-native-mapping.md) — Catalog、ItemData、BNTX 多纹理与 SARC 原生证据及标准交付关联。

- [SV-I14–17 双 ELF 原生图像选择器与 PKHeX ID 桥接](sv-native-image-selector-audit.md) — 固定双 ELF、ARM64 字符串引用及 Ghidra 调用候选、独立 PKHeX 参考导出；原生语义尚待证据闭合。
