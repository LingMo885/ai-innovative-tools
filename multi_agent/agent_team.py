#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多Agent编排系统
定义多个AI角色协同工作，像一个虚拟团队

核心概念：
- Agent: 一个有特定角色的AI（分析师/编辑/审核/创意）
- Task: 分配给Agent的任务
- Team: Agent的集合
- Pipeline: 任务在Agent间的流向

用法：
  python agent_team.py run --team analyst --task "分析最新的AI行业趋势"
  python agent_team.py create --name myteam --agents analyst,editor,reviewer
  python agent_team.py list
"""

import os
import sys
import json
import argparse
from datetime import datetime
from collections import defaultdict
import subprocess

# ========== Agent定义 ==========

AGENT_TEMPLATES = {
    "analyst": {
        "name": "行业分析师",
        "role": "你是一个资深的AI行业分析师，擅长收集信息、分析趋势、给出数据支撑的判断。",
        "output_format": "结构化报告，包含：核心发现、数据来源、分析结论",
        "traits": ["严谨", "数据驱动", "客观"],
    },
    "editor": {
        "name": "内容编辑",
        "role": "你是一个专业的内容编辑，擅长把复杂的信息转化为通俗易懂的文字。",
        "output_format": "清晰的文章结构，重点突出，有段落标题",
        "traits": ["清晰", "简洁", "有条理"],
    },
    "reviewer": {
        "name": "质量审核",
        "role": "你是一个严格的内容审核，专注于发现错误、逻辑漏洞和偏见。",
        "output_format": "问题列表+改进建议+总体评分",
        "traits": ["严格", "批判性思维", "不留情面"],
    },
    "creative": {
        "name": "创意头脑",
        "role": "你是一个充满创意的头脑风暴专家，擅长提出大胆的想法和新颖的角度。",
        "output_format": "创意点子列表，每个点子有简短的解释",
        "traits": ["创意", "大胆", "打破常规"],
    },
    "strategist": {
        "name": "战略顾问",
        "role": "你是一个经验丰富的战略顾问，擅长从宏观角度给出行动建议。",
        "output_format": "战略建议+执行路径+风险评估",
        "traits": ["战略眼光", "全局思维", "务实"],
    },
    "coder": {
        "name": "代码专家",
        "role": "你是一个经验丰富的全栈工程师，擅长写高质量、可维护的代码。",
        "output_format": "代码+注释+使用说明",
        "traits": ["高质量", "可维护", "简洁"],
    },
}

# ========== 团队管理 ==========

TEAMS_DIR = os.path.expanduser("~/.openclaw/workspace/memory/agent_teams")
os.makedirs(TEAMS_DIR, exist_ok=True)

def load_teams():
    files = {}
    for f in os.listdir(TEAMS_DIR):
        if f.endswith('.json'):
            with open(os.path.join(TEAMS_DIR, f), 'r', encoding='utf-8') as fp:
                files[f[:-5]] = json.load(fp)
    return files

def save_team(team_id, team_data):
    with open(os.path.join(TEAMS_DIR, f"{team_id}.json"), 'w', encoding='utf-8') as f:
        json.dump(team_data, f, ensure_ascii=False, indent=2)

def create_team(name, agents):
    team_id = name.lower().replace(' ', '_')
    team_data = {
        "name": name,
        "agents": agents,
        "created": datetime.now().isoformat(),
        "runs": []
    }
    save_team(team_id, team_data)
    print(f"✅ 团队创建: {name}")
    print(f"   成员: {', '.join(agents)}")
    return team_id

def list_teams():
    teams = load_teams()
    if not teams:
        print("还没有创建团队")
        print("\n💡 快速创建一个团队:")
        print("  python agent_team.py create --name 研究组 --agents analyst,editor,reviewer")
        return
    
    print(f"\n🏢 我的Agent团队 ({len(teams)}个)")
    print("=" * 60)
    for tid, team in sorted(teams.items()):
        print(f"\n  {team['name']} ({tid})")
        print(f"     成员: {', '.join(team['agents'])}")
        print(f"     运行次数: {len(team.get('runs', []))}")

def delete_team(team_id):
    filepath = os.path.join(TEAMS_DIR, f"{team_id}.json")
    if os.path.exists(filepath):
        os.remove(filepath)
        print(f"✅ 已删除: {team_id}")
    else:
        print(f"❌ 找不到: {team_id}")

# ========== Agent执行 ==========

def run_llm(prompt, model="deepseek-chat"):
    """调用LLM"""
    # 使用本地Ollama
    import urllib.request
    import urllib.parse
    
    endpoint = "http://192.168.1.3:11434/api/generate"
    
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 2048
        }
    }
    
    try:
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(endpoint, data=data)
        req.add_header('Content-Type', 'application/json')
        
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode())
            return result.get('response', '')
    except Exception as e:
        return f"[调用失败: {e}]"

def run_agent(agent_type, task, context=None):
    """运行单个Agent"""
    if agent_type not in AGENT_TEMPLATES:
        return f"❌ 未知Agent类型: {agent_type}"
    
    template = AGENT_TEMPLATES[agent_type]
    
    system_prompt = template['role']
    if context:
        system_prompt += f"\n\n上下文信息：\n{context}"
    
    full_prompt = f"[系统角色: {template['name']}]\n\n任务: {task}\n\n请按照以下格式输出:\n{template['output_format']}"
    
    print(f"\n{'='*60}")
    print(f"🤖 {template['name']} 工作中...")
    
    response = run_llm(full_prompt)
    
    print(f"✅ 完成 (输出{len(response)}字)")
    return response

def run_team_pipeline(team_id, initial_task, mode="sequential"):
    """运行团队pipeline"""
    teams = load_teams()
    if team_id not in teams:
        print(f"❌ 找不到团队: {team_id}")
        return
    
    team = teams[team_id]
    agents = team['agents']
    
    results = {}
    context = initial_task
    
    print(f"\n🚀 启动团队: {team['name']}")
    print(f"   模式: {mode}")
    print(f"   成员: {' → '.join(agents)}")
    
    for i, agent_type in enumerate(agents, 1):
        print(f"\n[Step {i}/{len(agents)}]")
        
        if agent_type not in AGENT_TEMPLATES:
            print(f"⚠️ 跳过未知Agent: {agent_type}")
            continue
        
        result = run_agent(agent_type, context)
        results[agent_type] = result
        
        # 更新context给下一个agent
        context = f"上一个Agent的输出:\n{result}\n\n请基于以上内容继续你的工作:"
    
    # 记录运行
    run_record = {
        "timestamp": datetime.now().isoformat(),
        "task": initial_task[:100],
        "agents": agents,
        "results": {k: v[:500] for k, v in results.items()}  # 截断保存
    }
    team.setdefault('runs', []).append(run_record)
    save_team(team_id, team)
    
    print(f"\n{'='*60}")
    print("📊 Pipeline完成!")
    
    return results

def run_quick_team(task, team_type="research"):
    """快速启动预设团队"""
    if team_type == "research":
        team_id = create_team("快速研究组", ["analyst", "editor", "reviewer"])
    elif team_type == "creative":
        team_id = create_team("快速创意组", ["creative", "editor"])
    elif team_type == "strategy":
        team_id = create_team("快速战略组", ["analyst", "strategist", "reviewer"])
    else:
        print(f"❌ 未知团队类型: {team_type}")
        return
    
    results = run_team_pipeline(team_id, task)
    return results

# ========== 团队讨论模式 ==========

def team_discuss(team_id, topic, rounds=2):
    """团队讨论模式 - 多轮讨论"""
    teams = load_teams()
    if team_id not in teams:
        print(f"❌ 找不到团队: {team_id}")
        return
    
    team = teams[team_id]
    agents = team['agents']
    
    print(f"\n💬 团队讨论: {topic}")
    print(f"   轮次: {rounds}")
    
    discussion = []
    
    # 第一轮：各自发言
    for agent_type in agents:
        if agent_type not in AGENT_TEMPLATES:
            continue
        template = AGENT_TEMPLATES[agent_type]
        prompt = f"[{template['name']}] 请针对以下话题发表你的观点:\n{topic}"
        response = run_llm(prompt)
        discussion.append(f"【{template['name']}】\n{response}")
        print(f"  {template['name']} 已发言")
    
    # 后续轮次：相互评论
    for r in range(rounds - 1):
        print(f"\n--- 第{r+2}轮 ---")
        all_opinions = "\n\n".join(discussion[-len(agents):])
        
        for agent_type in agents:
            if agent_type not in AGENT_TEMPLATES:
                continue
            template = AGENT_TEMPLATES[agent_type]
            prompt = f"[{template['name']}] 请针对以下团队观点给出你的评论和反驳:\n{all_opinions}"
            response = run_llm(prompt)
            discussion.append(f"【{template['name']} 第{r+2}轮评论】\n{response}")
            print(f"  {template['name']} 已评论")
    
    print(f"\n{'='*60}")
    print("💬 讨论结束!")
    print(f"   共 {len(discussion)} 条发言")
    
    return discussion

# ========== REPL模式 ==========

def repl_mode():
    """交互式REPL"""
    print("\n🎮 Agent团队 REPL 模式")
    print("=" * 60)
    print("命令:")
    print("  team <agents>    - 创建临时团队并运行 (例: team analyst,editor)")
    print("  discuss <topic>  - 团队讨论模式")
    print("  agents          - 列出所有可用Agent")
    print("  run <team> <task> - 运行已保存的团队")
    print("  quit            - 退出")
    print()
    
    while True:
        try:
            cmd = input(">> ").strip()
        except EOFError:
            break
        
        if not cmd:
            continue
        
        if cmd.startswith('team '):
            agents_str = cmd[5:].strip()
            if not agents_str:
                print("用法: team agent1,agent2,agent3")
                continue
            agents = [a.strip() for a in agents_str.split(',')]
            task = input("任务: ").strip()
            if task:
                results = run_team_pipeline("_temp", task, mode="pipeline")
                for a, r in results.items():
                    print(f"\n【{a}】\n{r[:500]}")
        
        elif cmd.startswith('discuss '):
            topic = cmd[9:].strip()
            if not topic:
                print("用法: discuss <话题>")
                continue
            # 使用默认团队讨论
            results = team_discuss("quick_discuss", topic)
            for r in results:
                print(f"\n{r[:300]}...")
        
        elif cmd == 'agents':
            print("\n可用Agent:")
            for aid, info in AGENT_TEMPLATES.items():
                print(f"  {aid:12s} - {info['name']}")
                print(f"              {info['traits']}")
        
        elif cmd.startswith('run '):
            parts = cmd[4:].split(' ', 1)
            team_id = parts[0]
            task = parts[1] if len(parts) > 1 else ""
            if not task:
                task = input("任务: ").strip()
            if task:
                results = run_team_pipeline(team_id, task)
        
        elif cmd in ['quit', 'exit', 'q']:
            print("👋 再见!")
            break
        
        else:
            print("未知命令，输入 help 查看")

# ========== CLI入口 ==========

def main():
    parser = argparse.ArgumentParser(description='多Agent编排系统')
    subparsers = parser.add_subparsers(dest='cmd', help='子命令')
    
    # create
    create_parser = subparsers.add_parser('create', help='创建团队')
    create_parser.add_argument('--name', '-n', required=True, help='团队名称')
    create_parser.add_argument('--agents', '-a', required=True, help='Agent列表(逗号分隔)')
    
    # list
    subparsers.add_parser('list', help='列出团队')
    
    # delete
    delete_parser = subparsers.add_parser('delete', help='删除团队')
    delete_parser.add_argument('team_id', help='团队ID')
    
    # run
    run_parser = subparsers.add_parser('run', help='运行团队')
    run_parser.add_argument('--team', '-t', required=True, help='团队ID')
    run_parser.add_argument('--task', required=True, help='任务')
    run_parser.add_argument('--mode', default='sequential', choices=['sequential','parallel'], help='运行模式')
    
    # quick
    quick_parser = subparsers.add_parser('quick', help='快速启动')
    quick_parser.add_argument('--type', '-t', default='research', choices=['research','creative','strategy'], help='团队类型')
    quick_parser.add_argument('--task', required=True, help='任务')
    
    # discuss
    discuss_parser = subparsers.add_parser('discuss', help='团队讨论')
    discuss_parser.add_argument('--team', '-t', required=True, help='团队ID')
    discuss_parser.add_argument('--topic', required=True, help='讨论话题')
    discuss_parser.add_argument('--rounds', '-r', type=int, default=2, help='讨论轮数')
    
    # agents
    subparsers.add_parser('agents', help='列出Agent')
    
    # repl
    subparsers.add_parser('repl', help='交互模式')
    
    args = parser.parse_args()
    
    if not args.cmd:
        parser.print_help()
        print("\n\n💡 快速开始:")
        print("  python agent_team.py quick --task '分析AI编程工具的趋势'")
        return
    
    if args.cmd == 'create':
        agents = [a.strip() for a in args.agents.split(',')]
        create_team(args.name, agents)
        
    elif args.cmd == 'list':
        list_teams()
        
    elif args.cmd == 'delete':
        delete_team(args.team_id)
        
    elif args.cmd == 'run':
        results = run_team_pipeline(args.team, args.task, args.mode)
        
    elif args.cmd == 'quick':
        results = run_quick_team(args.task, args.type)
        
    elif args.cmd == 'discuss':
        results = team_discuss(args.team, args.topic, args.rounds)
        
    elif args.cmd == 'agents':
        print("\n🤖 可用Agent:")
        for aid, info in AGENT_TEMPLATES.items():
            print(f"\n  {aid}: {info['name']}")
            print(f"       角色: {info['role'][:50]}...")
            print(f"       特质: {', '.join(info['traits'])}")
    
    elif args.cmd == 'repl':
        repl_mode()

if __name__ == '__main__':
    main()
