# SV 4.0.0 图像资源审计 / SV-001–013

历史 full-extract-audit.json 记录 408641 个原生哈希通过校验（237 个报告）。本次复用 Trinity 解包、PokeDocs、HashCaches、现有 BNTX 解码；独立重算清单一致性，不重复解包。来源 Violet 4.0.0，不推断 Scarlet 程序行为相同。

## 模块
- SVArchiveCore: 原生 manifest 归并、冲突、未知路径、原生 SHA256 与 Pack/Offset。
- SVImageResourceCore: 原版路径分类、候选编号、原生 SHA256、PNG CRC/尺寸检查；不宣称像素等价。
- SVImageResourceAudit: 原生清单、哈希字典、图像清单、候选映射、审计摘要。

## 命令
从仓库根目录运行：
    python -m scripts.resource_pipeline.SVImageResourceAudit --root Unpack/4.0.0/romfs/arc/data.trpfs --out ../SVImageAudit --expected-native 408641 --verify-local

去掉 --verify-local 为仅 manifest 模式；重复 --prefix 可限制实际文件检查。CI 检查全部 manifest 和一个原生缎带样本。全量本地验证需要完整 virtual 和 converted 文件。输出在源树之外，无原版文件写入、无素材自动发布。

## 原版目录
appli/tex/icon_item, icon_ribbon (038_a/b,039_a/b), icon_type, icon_type_gem, icon_type_gem_1c, icon_sick, chara_m, chara_s, emote_field, emote_photo, picnic_menu, restaurant_menu, photomode_deco, pokedex_capture_thum 及 DLC 变体, waza_thum, tips_pic, ymap_ter_*。
宝可梦映射原生入口：pokemon/catalog/catalog/poke_resource_table.trpmcatalog。

## 验收边界
| 任务 | 当前实现 |
|---|---|
| SV-001 | 复用历史 Trinity 解包记录 |
| SV-002–003 | 清单、哈希字典、扩展名统计 |
| SV-004 | BNTX 扩展名清单及本地头检查 |
| SV-005 | SHA256、PNG CRC/尺寸；像素一致性待验证 |
| SV-006–008 | 宝可梦路径候选；多纹理及原生 catalog 映射待实现 |
| SV-009–010 | 道具路径候选；原生 ItemID 映射待实现 |
| SV-011 | 缎带目录确认；语义对应待实现 |
| SV-012 | 属性分类；全量转换待验收 |
| SV-013 | UI ARC/SARC 候选；递归成员解析待实现 |

候选路径编号不是全国图鉴编号、ItemID、Ribbon/Mark ID 或性别/形态语义。多纹理 BNTX 不能静默输出第一张；现有单纹理解码器会阻止，标记 MULTI_TEXTURE_PENDING。扩展名清单不能证明所有嵌套 UI 纹理已发现。下一阶段应先实现多纹理解码、trpmcatalog Schema 关联、道具和缎带原生关联及 UI 包成员遍历。
