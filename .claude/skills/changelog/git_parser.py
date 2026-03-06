#!/usr/bin/env python3
"""
Git日志解析器 - 从Git提交记录生成更新公告内容

支持：
- 约定式提交（feat:, fix:, optimize:等）
- 任意格式的智能分类
- 时间范围筛选
"""

import re
import subprocess
import sys
import json
from datetime import datetime, timedelta
from typing import List, Dict, Tuple


class GitCommit:
    def __init__(self, hash: str, message: str, author: str, date: datetime):
        self.hash = hash
        self.message = message
        self.author = author
        self.date = date

    def categorize(self) -> Tuple[str, str]:
        """
        将commit分类到对应章节

        返回: (章节名称, 分类名称)
        章节名称: highlights, new_content, adjustments, fixes
        分类名称: 用于二级标题
        """
        msg_lower = self.message.lower()

        # 约定式提交格式
        conventional_match = re.match(r'^(\w+)(?:\(([^\)]+)\))?:\s*(.+)', self.message)
        if conventional_match:
            commit_type, scope, description = conventional_match.groups()
            commit_type = commit_type.lower()

            if commit_type in ['feat', 'feature']:
                # 判断是否是亮点（玩家角度的好处）
                if any(kw in description.lower() for kw in ['福利', '新功能', '新增系统', '回归', '活动']):
                    return ('highlights', self._highlight_category(description))
                return ('new_content', self._new_content_category(description))

            elif commit_type in ['fix', 'bugfix']:
                return ('fixes', '问题修复')

            elif commit_type in ['optimize', 'optimization', 'refactor']:
                return ('adjustments', self._adjustment_category(description))

        # 关键词智能分类
        if any(kw in msg_lower for kw in ['新增', '增加', '添加', 'new', 'add', '+']):
            if any(kw in msg_lower for kw in ['福利', '活动', '回归']):
                return ('highlights', '精彩活动')
            return ('new_content', self._new_content_category(self.message))

        if any(kw in msg_lower for kw in ['优化', '调整', '改善', 'optimize', 'adjust', 'improve']):
            # 判断是否是敏感调整（削弱）
            if any(kw in msg_lower for kw in ['削弱', '降低', '减少', 'nerf', 'reduce', 'decrease']):
                return ('adjustments', '平衡性调整')
            return ('adjustments', self._adjustment_category(self.message))

        if any(kw in msg_lower for kw in ['修复', '解决', 'fix', 'fixes', 'bug']):
            return ('fixes', '问题修复')

        # 默认归为优化
        return ('adjustments', '其他优化')

    def _highlight_category(self, description: str) -> str:
        """根据内容判断亮点分类"""
        desc_lower = description.lower()
        if '福利' in desc_lower or '回归' in desc_lower:
            return '福利活动'
        if '新功能' in desc_lower:
            return '新功能'
        return '精彩内容'

    def _new_content_category(self, description: str) -> str:
        """根据内容判断新增分类"""
        desc_lower = description.lower()
        if '任务' in desc_lower:
            return '新任务'
        if '道具' in desc_lower or '物品' in desc_lower:
            return '新道具'
        if 'npc' in desc_lower:
            return '新NPC'
        if '地图' in desc_lower:
            return '新地图'
        if '功能' in desc_lower or '系统' in desc_lower:
            return '新功能'
        return '其他新增'

    def _adjustment_category(self, description: str) -> str:
        """根据内容判断调整分类"""
        desc_lower = description.lower()
        if '任务' in desc_lower:
            return '任务'
        if '流程' in desc_lower:
            return '流程'
        if '界面' in desc_lower or 'ui' in desc_lower:
            return '界面及显示效果'
        if '魔物' in desc_lower or '怪物' in desc_lower or 'npc' in desc_lower:
            return '魔物与NPC'
        if '地监' in desc_lower or '副本' in desc_lower:
            return '地监与副本'
        if '装备' in desc_lower or '强化' in desc_lower:
            return '装备与强化'
        return '其他调整'

    def format_message(self) -> str:
        """格式化commit消息为公告内容"""
        # 移除约定式提交前缀
        formatted = re.sub(r'^\w+(?:\([^\)]+\))?:\s*', '', self.message)
        # 移除issue编号
        formatted = re.sub(r'#\d+', '', formatted)
        # 移除过多的空格
        formatted = ' '.join(formatted.split())
        # 首字母大写
        formatted = formatted[0].upper() + formatted[1:] if formatted else ''
        # 确保以句号结尾
        if formatted and not formatted.endswith('.'):
            formatted += '。'
        return formatted


def get_git_log(since: str = None, commit_range: str = None) -> List[GitCommit]:
    """
    获取Git提交记录

    Args:
        since: 时间范围，如 "7 days" 或 "14 days"
        commit_range: 提交范围，如 "v1.0..v1.1"

    Returns:
        GitCommit列表
    """
    try:
        if commit_range:
            cmd = ['git', 'log', commit_range, '--pretty=format:%H|%s|%an|%ai']
        else:
            days = since.split()[0] if since else '7'
            cmd = ['git', 'log', f'--since={days} days ago', '--pretty=format:%H|%s|%an|%ai']

        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')

        if result.returncode != 0:
            print(f"Git命令执行失败: {result.stderr}", file=sys.stderr)
            return []

        commits = []
        for line in result.stdout.strip().split('\n'):
            if not line:
                continue
            parts = line.split('|')
            if len(parts) >= 4:
                hash_val, message, author, date_str = parts[0], parts[1], parts[2], parts[3]
                try:
                    date = datetime.fromisoformat(date_str.replace('+00:00', ''))
                    commits.append(GitCommit(hash_val, message, author, date))
                except ValueError:
                    continue

        return commits

    except FileNotFoundError:
        print("错误: 未找到git命令，请确保已安装Git", file=sys.stderr)
        return []
    except Exception as e:
        print(f"获取Git日志时出错: {e}", file=sys.stderr)
        return []


def categorize_commits(commits: List[GitCommit]) -> Dict[str, Dict[str, List[str]]]:
    """
    将提交按章节和分类组织

    返回格式:
    {
        "highlights": {
            "福利活动": ["...", "..."],
            "新功能": ["..."]
        },
        "new_content": {
            "新任务": ["..."],
            "新道具": ["..."]
        },
        ...
    }
    """
    categorized = {
        "highlights": {},
        "new_content": {},
        "adjustments": {},
        "fixes": {}
    }

    for commit in commits:
        section, category = commit.categorize()
        formatted_msg = commit.format_message()

        if section not in categorized:
            categorized[section] = {}
        if category not in categorized[section]:
            categorized[section][category] = []

        categorized[section][category].append(formatted_msg)

    return categorized


def format_as_markdown(categorized: Dict[str, Dict[str, List[str]]]) -> str:
    """将分类结果格式化为Markdown"""
    output = []

    section_titles = {
        "highlights": "## 更新亮点",
        "new_content": "## 新增内容",
        "adjustments": "## 优化与调整",
        "fixes": "## 问题修复"
    }

    for section in ["highlights", "new_content", "adjustments", "fixes"]:
        if section not in categorized or not categorized[section]:
            continue

        output.append(section_titles[section])

        for category, items in categorized[section].items():
            output.append(f"### {category}")
            for item in items:
                output.append(f"- {item}")
            output.append("")  # 空行分隔

    return "\n".join(output)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="从Git日志生成更新公告内容")
    parser.add_argument("--since", default="7 days", help="时间范围，如 '7 days' 或 '14 days'")
    parser.add_argument("--range", help="提交范围，如 'v1.0..v1.1'")
    parser.add_argument("--json", action="store_true", help="以JSON格式输出")
    parser.add_argument("--output", "-o", help="输出文件路径")

    args = parser.parse_args()

    commits = get_git_log(since=args.since, commit_range=args.range)
    if not commits:
        print("未找到任何提交记录")
        return

    categorized = categorize_commits(commits)

    if args.json:
        # 转换为可序列化的格式
        json_output = {}
        for section, categories in categorized.items():
            json_output[section] = categories
        print(json.dumps(json_output, ensure_ascii=False, indent=2))
    else:
        markdown = format_as_markdown(categorized)
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(markdown)
            print(f"已输出到: {args.output}")
        else:
            print(markdown)


if __name__ == "__main__":
    main()
