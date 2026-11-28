# SVCompleteResources — 与 ZA 对齐的标准资源输出

基线：Violet 4.0.0，复用现有 Unpack；原版 4.0.0/0、4.0.0/1 和 Unpack 三层证据不变。以下是输出契约，不是已经生成的素材清单。仅本地生成实际素材；按授权决定是否发布。所有路径相对输出根。

```text
SVCompleteResources/
├── SVImageResources/
│   ├── pokemon/ (icons/, portraits/, normal/, shiny/)
│   ├── items/
│   ├── balls/
│   ├── types/
│   ├── tera_types/
│   ├── moves/
│   ├── ribbons/
│   ├── marks/
│   ├── markings/
│   ├── badges/
│   ├── status/
│   ├── characters/
│   ├── clothing/
│   ├── hairstyles/
│   ├── accessories/
│   ├── ingredients/
│   ├── sandwiches/
│   ├── meals/
│   ├── picnic/
│   ├── phone_cases/
│   ├── emotes/
│   ├── photo_frames/
│   ├── pokedex/ (paldea/, kitakami/, blueberry/)
│   ├── books/
│   ├── logos/
│   ├── maps/
│   ├── illustrations/
│   ├── tutorials/
│   ├── languages/
│   ├── ui/
│   ├── atlases/
│   └── manifest.json
├── SVModelResources/
│   ├── pokemon/
│   ├── characters/
│   ├── clothing/
│   ├── balls/
│   ├── items/
│   ├── buildings/
│   ├── environment/
│   ├── animations/
│   ├── skeletons/
│   ├── materials/
│   ├── textures/
│   ├── effects/
│   └── manifest.json
├── SVMapResources/
│   ├── world/ (paldea/, kitakami/, blueberry/, area_zero/)
│   ├── wild_zones/
│   ├── dungeons/
│   ├── interiors/
│   ├── terrarium/
│   ├── minimap/
│   ├── locations/
│   ├── spawn_points/
│   ├── raid_points/
│   ├── outbreak_points/
│   ├── item_points/
│   ├── collision/
│   ├── navmesh/
│   ├── geojson/
│   ├── tiles/
│   └── manifest.json
├── SVResourceDatabase/
│   ├── catalog.sqlite
│   ├── images.sqlite
│   ├── models.sqlite
│   ├── maps.sqlite
│   ├── pokemon.sqlite
│   ├── localization.sqlite
│   ├── inventory.csv
│   ├── category-summary.csv
│   └── summary.json
├── manifest.json
└── README.md
```

## 原版路径对应（相对于 virtual/）
| 输出 | 原版路径 | 状态 |
|---|---|---|
| pokemon | pokemon/data/ 下 icon 资源 | 已定位目录，语义待关联 |
| items | appli/tex/icon_item/ | 已定位 |
| balls | icon_item 子集 | 待 ItemID 证据 |
| types | appli/tex/icon_type/ | 已定位 |
| tera_types | appli/tex/icon_type_gem/、icon_type_gem_1c/ | 已定位 |
| moves | appli/tex/waza_thum/ | 已定位 |
| ribbons / marks | appli/tex/icon_ribbon/ | 已定位，分类待证据 |
| status | appli/tex/icon_sick/ | 已定位 |
| characters | appli/tex/chara_m/、chara_s/、btl_dan_icon_chara/ | 已定位 |
| emotes | appli/tex/emote_field/、emote_photo/ | 已定位 |
| photo_frames | appli/tex/photomode_deco/、photomode_deco_s/ | 已定位 |
| meals | appli/tex/restaurant_menu/ | 已定位 |
| picnic | appli/tex/picnic_menu/ | 已定位 |
| pokedex | appli/tex/pokedex_capture_thum/、_dlc1、_dlc2 | 已定位 |
| books | appli/tex/original_book_pic/ | 已定位 |
| logos | appli/tex/logo_brand/ | 已定位 |
| maps | appli/tex/ymap_ter_*、ymap_frame_*、ymap_pic_mission/ | 已定位 |
| tutorials | appli/tex/tips_pic/ | 已定位 |
| ui | appli/data/、appli/tex/ | 部分定位，成员待解析 |
| atlases | UI 封包内纹理与布局引用 | 待定位 |
| other image categories | 原版路径待证据 | 不推测 |
| pokemon models | pokemon/data/ | 目录已定位；依赖图待验收 |
| other model categories | chara/、field_graphic/ 等候选 | 逐条验证 |
| map textures | appli/tex/ymap_ter_{large,normal,small}/、ymap_ter_dlc1_*、ymap_ter_dlc2_* | 目录已定位，坐标/分块待验证 |
| map gameplay layers | world/ 数据与场景，复用既有遭遇研究 | 逐条验证，不推定完整 |

## 跨游戏输出契约
- 通用类别与 ZA 对齐；ZA donuts/hyperspace 不在 SV 强制生成。SV 特有 tera_types、sandwiches、terrarium 单独保留。
- 宝可梦索引由 SpeciesID/FormID/Gender/Shiny/Role + 原版资源 ID 构成；原版图标、渲染立绘、派生图明确区分。没有独立图片的角色不伪造原版资源。
- PNG 保留原版纹理名、尺寸、BRTI ordinal；同名不同源不覆盖；多纹理逐张关联。GLB 为推荐交付格式，保留模型/网格/骨骼/材质/纹理/动画依赖及转换版本。
- 地图保留原生区域、地图分块、坐标轴、单位、变换矩阵及坐标证据。GeoJSON 仅作派生交换格式，不把游戏坐标当经纬度。
- catalog.sqlite 是统一索引；images/models/maps/pokemon/localization.sqlite 是领域数据库，用相同 resource_id、source_version、source_edition、schema_version 关联，不靠 SQLite 跨文件外键。独立验证引用完整性。
- 原版 SourcePath、Hash64、SHA256、PackName、PackOffset、成员索引、纹理名/序号、OutputPath、OutputSHA256、EvidenceLevel、DerivationKind、ConverterVersion 必须可追溯。
- inventory.csv 为逐原版记录清单；category-summary.csv 按类别和状态统计；summary.json 记录原版计数、已验证输出、失败、待定位、未匹配和未解码，不混淆容器数、纹理数与图片数。
- 路径分类只能作为候选，不能把 item 文件名、ribbon 文件名或模型编号直接当语义 ID。未知资源保留原始索引，不丢弃。
- 空目录或规划项不是完成证据；未生成资源的 manifest 标记 PLANNED。图像、模型、地图可以独立生成，数据库索引只收录实际证据。

## 阶段
1. SV-001–013: 验收原生清单、完整纹理解码、原生映射及 UI 成员。生成标准图像目录。
2. SV-014–016: 地图纹理、分块、坐标与游戏数据映射。
3. SV-017–020: 模型依赖、骨骼动画和 GLB。
4. SV-021–026: 多语言、数据库、跨游戏兼容和 CI。未完成的工作保留证据状态。

参见 [图像资源审计](sv-image-resource-audit.md)。本规范不改变现有审计输出或原始目录。V1 导出器已加入；模型、地图几何、宝可梦语义及多语言实际导出仍需实现。


## V1 可执行导出
```powershell
python -m scripts.resource_pipeline.SVCompleteResourceCore --root Unpack/4.0.0/romfs/arc/data.trpfs --out ../SVCompleteResources --expected-native 408641
```
`--prefix appli/tex/icon_ribbon/icon_ribbon_001` 仅检查并导出该原生资源；`--metadata-only` 不复制图片。输出目录必须不存在，不覆盖现有交付。每次生成临时快照，失败不留下正式输出。保留原生相对路径作为分类目录下的后缀，防止同名冲突。其他纹理放 textures/，宝可梦非图标纹理放 pokemon/textures/。缎带与证章未区分前集中保留 ribbons/；文件名候选不作为已验证业务 ID。

catalog.sqlite 包含 native_resource、asset、business_mapping、image_audit 四表。source_id 与 resource_id 是包含游戏、版本、版本分支及原生哈希/成员身份的稳定 SHA256 标识。V1 中 asset 只有已通过原版 SHA256、PNG CRC 和尺寸检查的现有独立 PNG；不等同像素一致性。各领域数据库创建 schema，images.sqlite 具有实际图像记录，其他领域状态为 PLANNED。未提供原生语义证据时，不会写入 CONFIRMED 业务映射。SQLite 外键、完整性及 images 领域与 catalog 的反向关联均校验。未来多源资产依赖需另建 asset_source_link。

### 双向查询示例
```sql
-- 原版路径 → 交付图片
SELECT a.resource_id,a.output_path
FROM native_resource n JOIN asset a USING(source_id)
WHERE n.source_path = ?;
-- 交付路径 → 原版文件、封包与偏移
SELECT n.source_path,n.hash64,n.sha256,n.pack_name,n.pack_offset
FROM asset a JOIN native_resource n USING(source_id)
WHERE a.output_path = ?;
-- 业务 ID → 交付资源（仅确认映射，V1 无此类记录）
SELECT a.output_path FROM business_mapping b JOIN asset a USING(resource_id)
WHERE b.namespace = ? AND b.business_id = ? AND b.evidence_level = 'CONFIRMED';
```
CI 在合成测试之外，使用 408641 条历史清单及一个真实缎带 PNG 做端到端验证。Artifact 只上传数据库、索引及 manifest，不上传游戏图片。
