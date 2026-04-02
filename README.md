# 🚀 AI创新工具集

> 不是常见的工具，是真正解决AI开发痛点的创新系统

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)]()
[![License](https://img.shields.io/badge/License-MIT-green.svg)]()

---

## 工具一览

| 工具 | 解决的问题 | 技术亮点 |
|------|-----------|---------|
| **多Agent编排** | 多个AI角色如何协同工作 | 角色定义、Pipeline编排、团队讨论 |
| **Prompt VCS** | Prompt版本混乱、无法对比 | 版本控制、diff、回滚、A/B测试 |
| **输出Diff** | 两个模型/版本哪个更好 | 11维度评分、关键词分析、统计对比 |

---

## 🤖 多Agent编排系统 `multi_agent/`

定义多个AI角色，组成虚拟团队，协同完成任务。

```bash
# 快速启动研究团队
python multi_agent/agent_team.py quick \
  --type research \
  --task "分析2026年AI编程工具的趋势"

# 创建自定义团队
python multi_agent/agent_team.py create \
  --name 策略组 \
  --agents analyst,strategist,reviewer

# 团队讨论模式
python multi_agent/agent_team.py discuss \
  --team 策略组 \
  --topic "AI是否会取代程序员" \
  --rounds 3
```

**内置Agent角色：**
- `analyst` — 行业分析师，数据驱动
- `editor` — 内容编辑，通俗易懂
- `reviewer` — 质量审核，严格把关
- `creative` — 创意头脑，打破常规
- `strategist` — 战略顾问，全局视角
- `coder` — 代码专家，高质量实现

---

## 📝 Prompt版本控制系统 `prompt_vcs/`

像Git一样管理Prompt，支持版本、diff、回滚、分支。

```bash
# 初始化仓库
python prompt_vcs.py init myprompts

# 添加版本
python prompt_vcs.py add myprompts "你是一个专业的小红书文案专家..." -m "v1:初版"

# 查看历史
python prompt_vcs.py log myprompts

# 对比版本
python prompt_vcs.py diff myprompts v1 v2

# A/B测试
python prompt_vcs.py test myprompts v1 v2 \
  --task "写一个科技公司招聘文案"

# 回滚
python prompt_vcs.py rollback myprompts v1

# 打标签
python prompt_vcs.py tag myprompts production v3
```

---

## ⚖️ 输出对比分析器 `output_diff/`

深度对比两个AI输出的差异，找出哪个更好、好在哪里。

```bash
# 对比两个输出
python output_diff.py compare \
  --out1 "ChatGPT的输出..." \
  --out2 "Claude的输出..." \
  --label1 "GPT-4o" \
  --label2 "Claude"

# 关键词差异
python output_diff.py keyword "输出1文本" "输出2文本"

# 单文本分析
python output_diff.py analyze "你的AI输出..."
```

**分析维度：**
- 相似度、结构、列表、结论、案例
- AI模板化程度、正式程度、情感倾向
- 平均句长、段落对比
- 关键词差异、独特词汇

---

## 🏗️ 技术架构

```
innovative_tools/
├── multi_agent/          # 多Agent编排
│   ├── agent_team.py    # 核心引擎
│   └── agent_templates/ # Agent定义
├── prompt_vcs/          # Prompt版本控制
│   └── prompt_vcs.py    # VCS核心
└── output_diff/         # 输出对比
    └── output_diff.py    # 分析引擎
```

---

## 💡 适用场景

- **产品经理**：快速验证不同Prompt的效果
- **AI开发者**：构建多角色Agent系统
- **内容创作者**：对比AI助手的不同风格
- **研究者**：分析AI输出差异的成因

---

## 📜 License

MIT License — 随意Fork和改进
