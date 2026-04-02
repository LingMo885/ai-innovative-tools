#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prompt版本控制系统
像Git一样管理AI Prompts，支持版本、diff、回滚

功能：
- init: 初始化Prompt仓库
- add: 添加Prompt版本
- log: 查看版本历史
- diff: 对比两个版本
- rollback: 回滚到指定版本
- branch: 创建Prompt分支
- test: A/B测试不同版本

用法：
  python prompt_vcs.py init myprompts
  python prompt_vcs.py add myprompts "v1 prompt"
  python prompt_vcs.py log myprompts
  python prompt_vcs.py diff myprompts v1 v2
  python prompt_vcs.py rollback myprompts v2
  python prompt_vcs.py branch myprompts exp_branch v3
  python prompt_vcs.py test myprompts v1 v2 --task "写一篇科技文章"
"""

import os
import sys
import json
import hashlib
import argparse
import re
from datetime import datetime
from difflib import unified_diff, SequenceMatcher

# ========== 仓库结构 ==========

REPOS_DIR = os.path.expanduser("~/.openclaw/workspace/memory/prompt_vcs")
os.makedirs(REPOS_DIR, exist_ok=True)

class PromptVCS:
    def __init__(self, repo_name):
        self.repo_name = repo_name
        self.repo_path = os.path.join(REPOS_DIR, repo_name)
        self.repo_file = os.path.join(self.repo_path, "repo.json")
        
        if not os.path.exists(self.repo_path):
            os.makedirs(self.repo_path)
    
    def _load(self):
        if os.path.exists(self.repo_file):
            with open(self.repo_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"versions": {}, "branches": {"main": "v1"}, "current_branch": "main", "tags": {}}
    
    def _save(self, data):
        with open(self.repo_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _generate_id(self, content):
        return hashlib.md5(content.encode()).hexdigest()[:8]
    
    def _next_version(self, data):
        vnum = len(data['versions']) + 1
        return f"v{vnum}"
    
    # ========== 命令 ==========
    
    def add(self, prompt, message="", metadata=None):
        """添加新版本"""
        data = self._load()
        
        vid = self._next_version(data)
        content_hash = self._generate_id(prompt)
        
        version = {
            "id": vid,
            "content": prompt,
            "hash": content_hash,
            "message": message or f"Version {vid}",
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
            "branch": data['current_branch']
        }
        
        data['versions'][vid] = version
        
        # 更新分支指针
        data['branches'][data['current_branch']] = vid
        
        self._save(data)
        
        print(f"✅ 添加版本: {vid}")
        print(f"   Hash: {content_hash}")
        if message:
            print(f"   Message: {message}")
        
        return vid
    
    def log(self, limit=20):
        """查看版本历史"""
        data = self._load()
        
        if not data['versions']:
            print("没有版本记录")
            return
        
        versions = sorted(data['versions'].values(), 
                         key=lambda x: x['timestamp'], reverse=True)
        
        print(f"\n📜 版本历史: {self.repo_name}")
        print(f"   当前分支: {data['current_branch']}")
        print("=" * 70)
        
        for v in versions[:limit]:
            current_marker = " ←" if data['branches'].get(data['current_branch']) == v['id'] else ""
            tag_marker = ""
            for tag, vid in data.get('tags', {}).items():
                if vid == v['id']:
                    tag_marker = f" [{tag}]"
            
            print(f"\n  {v['id']}{current_marker}{tag_marker}")
            print(f"     {v['message']}")
            print(f"     {v['timestamp'][:19]}")
            print(f"     {len(v['content'])} 字 | Hash: {v['hash']}")
    
    def diff(self, v1_id, v2_id=None):
        """对比两个版本"""
        data = self._load()
        
        v1 = data['versions'].get(v1_id)
        if not v1:
            print(f"❌ 找不到版本: {v1_id}")
            return
        
        if v2_id:
            v2 = data['versions'].get(v2_id)
            if not v2:
                print(f"❌ 找不到版本: {v2_id}")
                return
        else:
            # 自动找上一个版本
            versions = sorted(data['versions'].keys(), key=lambda x: int(x[1:]))
            idx = versions.index(v1_id) - 1
            if idx >= 0:
                v2 = data['versions'][versions[idx]]
            else:
                print("没有可对比的上一个版本")
                return
        
        # 计算相似度
        similarity = SequenceMatcher(None, v1['content'], v2['content']).ratio()
        
        print(f"\n⚖️ 版本对比")
        print("=" * 70)
        print(f"  {v1['id']} ({v1['timestamp'][:10]})")
        print(f"  {v2['id']} ({v2['timestamp'][:10]})")
        print(f"  相似度: {similarity*100:.1f}%")
        print("=" * 70)
        
        # 文本diff
        diff = list(unified_diff(
            v1['content'].splitlines(keepends=True),
            v2['content'].splitlines(keepends=True),
            fromfile=v1['id'], tofile=v2['id'], lineterm=''
        ))
        
        if not diff:
            print("\n(两版本内容相同)")
        else:
            print("\n文本差异:")
            print("-" * 50)
            for line in diff[:50]:  # 最多显示50行
                if line.startswith('---') or line.startswith('+++'):
                    print(f"\n{line}", end='')
                elif line.startswith('-'):
                    print(f"  {line}", end='')  # 删除行
                elif line.startswith('+'):
                    print(f"  {line}", end='')  # 添加行
                elif line.startswith('@@'):
                    print(f"\n{line}", end='')  # 位置标记
        
        # Token差异估算
        word_diff = abs(len(v1['content']) - len(v2['content']))
        print(f"\n\n📊 统计:")
        print(f"   {v1['id']}: {len(v1['content'])} 字")
        print(f"   {v2['id']}: {len(v2['content'])} 字")
        print(f"   差异: ±{word_diff} 字")
    
    def rollback(self, target_vid):
        """回滚到指定版本"""
        data = self._load()
        
        if target_vid not in data['versions']:
            print(f"❌ 找不到版本: {target_vid}")
            return
        
        # 创建新版本记录回滚
        old_vid = data['branches'][data['current_branch']]
        target = data['versions'][target_vid]
        
        new_vid = self.add(
            target['content'],
            f"Rollback to {target_vid} (from {old_vid})",
            {"rollback_from": old_vid, "rollback_to": target_vid}
        )
        
        print(f"✅ 已回滚到: {target_vid}")
        print(f"   新版本: {new_vid}")
        print(f"   内容: {len(target['content'])} 字")
    
    def branch(self, branch_name, base_vid=None):
        """创建分支"""
        data = self._load()
        
        if branch_name in data['branches']:
            print(f"⚠️ 分支已存在: {branch_name}")
            return
        
        if base_vid:
            if base_vid not in data['versions']:
                print(f"❌ 找不到版本: {base_vid}")
                return
            data['branches'][branch_name] = base_vid
        else:
            # 从当前分支最新版本创建
            data['branches'][branch_name] = data['branches'][data['current_branch']]
        
        old_branch = data['current_branch']
        data['current_branch'] = branch_name
        self._save(data)
        
        print(f"✅ 分支创建: {branch_name}")
        print(f"   基于: {old_branch} 的 {data['branches'][branch_name]}")
    
    def checkout(self, branch_name):
        """切换分支"""
        data = self._load()
        
        if branch_name not in data['branches']:
            print(f"❌ 找不到分支: {branch_name}")
            return
        
        data['current_branch'] = branch_name
        self._save(data)
        
        vid = data['branches'][branch_name]
        print(f"✅ 切换到分支: {branch_name} (当前版本: {vid})")
    
    def tag(self, tag_name, vid=None):
        """打标签"""
        data = self._load()
        
        if vid is None:
            vid = data['branches'][data['current_branch']]
        
        if vid not in data['versions']:
            print(f"❌ 找不到版本: {vid}")
            return
        
        data.setdefault('tags', {})[tag_name] = vid
        self._save(data)
        
        print(f"✅ 标签创建: {tag_name} → {vid}")
    
    def show(self, vid):
        """显示版本内容"""
        data = self._load()
        
        if vid not in data['versions']:
            # 尝试标签
            vid = data.get('tags', {}).get(vid, vid)
        
        v = data['versions'].get(vid)
        if not v:
            print(f"❌ 找不到版本: {vid}")
            return
        
        print(f"\n📄 版本: {v['id']}")
        print(f"   消息: {v['message']}")
        print(f"   时间: {v['timestamp']}")
        print(f"   分支: {v['branch']}")
        print("=" * 70)
        print(v['content'])
        print("=" * 70)
    
    def branches(self):
        """列出分支"""
        data = self._load()
        
        print(f"\n🌿 分支列表: {self.repo_name}")
        print("=" * 50)
        
        for name, vid in data['branches'].items():
            marker = " *" if name == data['current_branch'] else "  "
            tag_marker = ""
            for tag, tvid in data.get('tags', {}).items():
                if tvid == vid:
                    tag_marker = f" [{tag}]"
            print(f"  {marker}{name}: {vid}{tag_marker}")
    
    def test(self, v1_id, v2_id, task, model="deepseek-chat"):
        """A/B测试两个版本"""
        data = self._load()
        
        v1 = data['versions'].get(v1_id)
        v2 = data['versions'].get(v2_id)
        
        if not v1 or not v2:
            print("❌ 版本不存在")
            return
        
        print(f"\n🧪 A/B测试")
        print(f"   版本1: {v1_id} ({len(v1['content'])} 字)")
        print(f"   版本2: {v2_id} ({len(v2['content'])} 字)")
        print(f"   任务: {task[:50]}...")
        print(f"\n⏳ 调用AI中...\n")
        
        import urllib.request
        
        def call_llm(prompt):
            endpoint = "http://192.168.1.3:11434/api/generate"
            payload = {
                "model": model,
                "prompt": f"任务: {task}\n\n{prompt}",
                "stream": False,
                "options": {"num_predict": 500}
            }
            try:
                req = urllib.request.Request(endpoint, data=json.dumps(payload).encode())
                req.add_header('Content-Type', 'application/json')
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return json.loads(resp.read().decode()).get('response', '')
            except Exception as e:
                return f"[调用失败: {e}]"
        
        r1 = call_llm(v1['content'])
        r2 = call_llm(v2['content'])
        
        print("=" * 70)
        print(f"📝 版本{v1_id}输出:")
        print("-" * 50)
        print(r1[:500])
        
        print("\n" + "=" * 70)
        print(f"📝 版本{v2_id}输出:")
        print("-" * 50)
        print(r2[:500])
        
        # 简单评分（长度+结构）
        def score_output(text):
            score = min(len(text) / 10, 50)  # 长度分
            if '\n' in text:
                score += 10  # 有结构
            if text.count('。') > 3:
                score += 10  # 有句子
            if '。' in text and len(text) > 100:
                score += 20  # 基本完整
            return min(score, 100)
        
        s1, s2 = score_output(r1), score_output(r2)
        
        print("\n" + "=" * 70)
        print(f"📊 快速评分:")
        print(f"   {v1_id}: {s1:.0f}/100 {'✅ 更高' if s1 > s2 else ''}")
        print(f"   {v2_id}: {s2:.0f}/100 {'✅ 更高' if s2 > s1 else ''}")

# ========== CLI入口 ==========

def main():
    parser = argparse.ArgumentParser(description='Prompt版本控制系统')
    subparsers = parser.add_subparsers(dest='cmd', help='子命令')
    
    # init
    init_parser = subparsers.add_parser('init', help='初始化仓库')
    init_parser.add_argument('name', help='仓库名称')
    
    # add
    add_parser = subparsers.add_parser('add', help='添加版本')
    add_parser.add_argument('name', help='仓库名称')
    add_parser.add_argument('content', help='Prompt内容')
    add_parser.add_argument('--message', '-m', default='', help='版本消息')
    
    # log
    log_parser = subparsers.add_parser('log', help='查看历史')
    log_parser.add_argument('name', help='仓库名称')
    log_parser.add_argument('--limit', '-n', type=int, default=20)
    
    # diff
    diff_parser = subparsers.add_parser('diff', help='版本对比')
    diff_parser.add_argument('name', help='仓库名称')
    diff_parser.add_argument('v1', help='版本1')
    diff_parser.add_argument('v2', nargs='?', help='版本2(可选)')
    
    # rollback
    rollback_parser = subparsers.add_parser('rollback', help='回滚')
    rollback_parser.add_argument('name', help='仓库名称')
    rollback_parser.add_argument('version', help='目标版本')
    
    # branch
    branch_parser = subparsers.add_parser('branch', help='创建分支')
    branch_parser.add_argument('name', help='仓库名称')
    branch_parser.add_argument('branch_name', help='分支名')
    branch_parser.add_argument('--base', '-b', help='基于版本')
    
    # checkout
    checkout_parser = subparsers.add_parser('checkout', help='切换分支')
    checkout_parser.add_argument('name', help='仓库名称')
    checkout_parser.add_argument('branch', help='分支名')
    
    # tag
    tag_parser = subparsers.add_parser('tag', help='打标签')
    tag_parser.add_argument('name', help='仓库名称')
    tag_parser.add_argument('tag_name', help='标签名')
    tag_parser.add_argument('--version', '-v', help='版本(可选)')
    
    # show
    show_parser = subparsers.add_parser('show', help='显示内容')
    show_parser.add_argument('name', help='仓库名称')
    show_parser.add_argument('version', help='版本/标签')
    
    # branches
    subparsers.add_parser('branches', help='列出分支').add_argument('name')
    
    # test
    test_parser = subparsers.add_parser('test', help='A/B测试')
    test_parser.add_argument('name', help='仓库名称')
    test_parser.add_argument('v1', help='版本1')
    test_parser.add_argument('v2', help='版本2')
    test_parser.add_argument('--task', '-t', required=True, help='测试任务')
    
    args = parser.parse_args()
    
    if not args.cmd:
        parser.print_help()
        print("\n💡 快速开始:")
        print("  python prompt_vcs.py init myprompts")
        print("  python prompt_vcs.py add myprompts '你的Prompt内容'")
        print("  python prompt_vcs.py log myprompts")
        return
    
    vcs = PromptVCS(args.name)
    
    if args.cmd == 'init':
        vcs._save(vcs._load())  # 确保目录存在
        print(f"✅ 仓库初始化: {args.name}")
        
    elif args.cmd == 'add':
        vcs.add(args.content, args.message)
        
    elif args.cmd == 'log':
        vcs.log(args.limit)
        
    elif args.cmd == 'diff':
        vcs.diff(args.v1, args.v2)
        
    elif args.cmd == 'rollback':
        vcs.rollback(args.version)
        
    elif args.cmd == 'branch':
        vcs.branch(args.branch_name, args.base)
        
    elif args.cmd == 'checkout':
        vcs.checkout(args.branch)
        
    elif args.cmd == 'tag':
        vcs.tag(args.tag_name, args.version)
        
    elif args.cmd == 'show':
        vcs.show(args.version)
        
    elif args.cmd == 'branches':
        vcs.branches()
        
    elif args.cmd == 'test':
        vcs.test(args.v1, args.v2, args.task)

if __name__ == '__main__':
    main()
