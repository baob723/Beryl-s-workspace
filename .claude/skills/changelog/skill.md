# Changelog Skill

生成 Teon2 游戏更新公告。

## Description

自动生成符合 Teon: Revelation 规范的游戏更新公告。支持中英文双语、多种输入方式、智能分类和术语规范化。

## Usage

```
/changelog [options]
```

## Options

| 参数 | 说明 |
|------|------|
| `--text <内容>` | 直接输入更新内容文本 |
| `--file <路径>` | 从文件读取更新内容 |
| `--interactive` | 交互式分类输入模式 |
| `--git [范围]` | 从Git日志生成（默认7天） |
| `--edit` | 编辑已生成的公告 |
| `--lang <zh\|en\|both>` | 输出语言（默认both） |

## Examples

```bash
# 直接输入
/changelog --text "新增头像功能，优化组队"

# 从文件
/changelog --file updates.txt

# Git日志
/changelog --git 14

# 交互式
/changelog --interactive
```

## Notes

- 输出格式为 Notion 兼容的 Markdown
- 自动使用项目标准术语（血盟、魔物、交易所等）
- 敏感调整（削弱）不显示具体数值
- 编辑模式下中英文同步更新

## 重要注意事项

### 1. 调整内容表述必须完整
- 必须写"从X调整为Y"，不能只写"调整为Y"
- 示例：`将Extra Magic DMG+1、Max MP+15、MP REGEN+1调整为Extra Magic DMG+4、Magic RES+3、INT+3`

### 2. 属性用语必须统一
- 全部使用英文缩写（推荐）：AC、Magic RES、STR、DEX、INT、MP REGEN等
- 或全部使用中文：物理防御、魔法防御、力量、敏捷、智力、魔力恢复等
- 不能中英文混用

### 3. 游戏内属性用语规范
- MPR → MP REGEN
- HPR → HP REGEN
- MR → Magic RES
- Prince → Royal（王族）

### 4. 避免突出某个职业
- 使用中性标题如"平衡性调整"
- 避免使用"XX职业显著增强"等表述
- 敏感调整不写具体数值

### 5. 内容完整性
- 所有装备调整都要写出具体数值
- 没有遗漏或重复内容
- 同一内容只在一个章节详写

### 6. 名称准确性核对
- 翻译前必须核对所有游戏内名称（装备、技能、任务、地图、活动）
- 从 `teon2-asset/Data/data/LanguageInfo.jsonc` 获取官方翻译
- 未找到的名称标注为 `[待确认]`

详细注意事项请查看 `terms.json` 中的 `notes` 部分。
