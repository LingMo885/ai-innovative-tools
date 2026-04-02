#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI输出对比分析工具
对比不同模型/不同Prompt的输出差异，找出导致差异的关键因素

用法：
  python output_diff.py compare --model1 gpt-4o --model2 claude "写一个算法"
  python output_diff.py analyze --outputs file1.txt file2.txt
  python output_diff.py keyword "AI输出1" "AI输出2"
"""

import os
import sys
import re
import json
import argparse
import hashlib
from difflib import SequenceMatcher, unified_diff
from collections import Counter

# ========== 核心分析 ==========

def analyze_text(text):
    """深度分析文本特征"""
    features = {}
    
    # 基本统计
    features['length'] = len(text)
    features['char_count'] = len(text)
    features['word_count'] = len(re.findall(r'[\u4e00-\u9fff]+', text))
    features['sentences'] = len(re.split(r'[。！？\n]', text))
    features['paragraphs'] = len([p for p in text.split('\n') if p.strip()])
    
    # 标点分析
    features['punctuation_ratio'] = len(re.findall(r'[，。！？；：""''（）]', text)) / max(len(text), 1)
    
    # 结构分析
    features['has_structure'] = bool(re.search(r'^#{1,3}\s|\n[0-9]+[.)、]', text, re.MULTILINE))
    features['has_list'] = bool(re.search(r'\n[-*●]|\n[0-9]+[.)]', text))
    features['has_conclusion'] = bool(re.search(r'总结|结论|因此|所以|综上所述', text))
    features['has_examples'] = bool(re.search(r'例如|比如|比如|案例|实例', text))
    
    # 表达分析
    features['ai_patterns'] = _count_ai_patterns(text)
    features['formal_ratio'] = _analyze_formality(text)
    features['emotion_score'] = _analyze_emotion(text)
    
    # 词汇分析
    words = re.findall(r'[\u4e00-\u9fff]{2,}', text)
    features['unique_word_ratio'] = len(set(words)) / max(len(words), 1)
    
    # 句子分析
    sentences = [s.strip() for s in re.split(r'[。！？\n]', text) if len(s.strip()) > 5]
    if sentences:
        avg_len = sum(len(s) for s in sentences) / len(sentences)
        features['avg_sentence_length'] = avg_len
        long_sentences = sum(1 for s in sentences if len(s) > 50)
        features['long_sentence_ratio'] = long_sentences / len(sentences)
    else:
        features['avg_sentence_length'] = 0
        features['long_sentence_ratio'] = 0
    
    return features

def _count_ai_patterns(text):
    """检测AI模板化表达"""
    patterns = [
        (r'作为一个人工智能', 3),
        (r'首先、其次、最后', 5),
        (r'总的来说', 3),
        (r'总而言之', 3),
        (r'值得注意的是', 3),
        (r'这意味着', 2),
        (r'让我们来', 3),
        (r'需要注意的是', 3),
        (r'事实上', 2),
        (r'从某种意义上', 3),
        (r'不言而喻', 3),
        (r'毋庸讳言', 3),
    ]
    
    total_penalty = 0
    found = []
    for pattern, penalty in patterns:
        count = len(re.findall(pattern, text))
        if count > 0:
            total_penalty += penalty * count
            found.append(pattern)
    
    # 归一化到0-100
    score = max(0, 100 - total_penalty)
    return score

def _analyze_formality(text):
    """分析正式程度"""
    formal_words = ['因此','综上所述','基于此','由此可见','毫无疑问']
    informal_words = ['其实','不过','当然','反正','话说']
    
    formal_count = sum(1 for w in formal_words if w in text)
    informal_count = sum(1 for w in informal_words if w in text)
    
    if formal_count + informal_count == 0:
        return 50  # 中性
    
    return 50 + (formal_count - informal_count) * 10

def _analyze_emotion(text):
    """情感分析"""
    positive = ['好','优秀','棒','赞','厉害','完美','卓越','精彩','成功','幸福']
    negative = ['差','糟糕','烂','垃圾','失败','痛苦','困难','问题','错误']
    neutral = ['中','一般','普通','正常']
    
    pos = sum(1 for w in positive if w in text)
    neg = sum(1 for w in negative if w in text)
    neu = sum(1 for w in neutral if w in text)
    
    if pos + neg == 0:
        return 50
    
    return 50 + (pos - neg) * 15

def compare_outputs(out1, out2, labels=None):
    """全面对比两个输出"""
    if labels is None:
        labels = ['输出1', '输出2']
    
    f1 = analyze_text(out1)
    f2 = analyze_text(out2)
    
    # 计算总体相似度
    similarity = SequenceMatcher(None, out1, out2).ratio()
    
    # 结构化对比
    print(f"\n{'='*70}")
    print(f"⚖️ AI输出对比分析")
    print(f"{'='*70}")
    
    print(f"\n📊 基本信息:")
    print(f"   {labels[0]}: {f1['char_count']}字, {f1['word_count']}词, {f1['sentences']}句")
    print(f"   {labels[1]}: {f2['char_count']}字, {f2['word_count']}词, {f2['sentences']}句")
    
    print(f"\n🔗 相似度: {similarity*100:.1f}%")
    if similarity > 0.8:
        print("   结论: 内容高度相似")
    elif similarity > 0.5:
        print("   结论: 内容有一定差异")
    else:
        print("   结论: 内容差异显著")
    
    # 逐项对比
    print(f"\n📈 深度对比:")
    print("-" * 70)
    
    metrics = [
        ('has_structure', '有结构', lambda a,b: '✅' if a > b else '❌' if a < b else '➖'),
        ('has_list', '有列表', lambda a,b: '✅' if a > b else '❌' if a < b else '➖'),
        ('has_conclusion', '有结论', lambda a,b: '✅' if a > b else '❌' if a < b else '➖'),
        ('has_examples', '有案例', lambda a,b: '✅' if a > b else '❌' if a < b else '➖'),
        ('ai_patterns', 'AI味(低=模板)', lambda a,b: '✅' if a < b else '❌' if a > b else '➖'),
        ('formal_ratio', '正式程度', lambda a,b: '📝' if a > b else '📄' if a < b else '➖'),
        ('emotion_score', '情感倾向', lambda a,b: '😊' if a > b else '😟' if a < b else '➖'),
        ('avg_sentence_length', '平均句长', lambda a,b: '📏' if a > b else '📐' if a < b else '➖'),
    ]
    
    for key, name, icon_fn in metrics:
        v1 = f1.get(key, 0)
        v2 = f2.get(key, 0)
        icon = icon_fn(v1, v2)
        
        # 特殊格式化
        if key == 'ai_patterns':
            v1_str = f"{v1:.0f}"
            v2_str = f"{v2:.0f}"
        elif key == 'formal_ratio':
            v1_str = f"{v1:.0f}%"
            v2_str = f"{v2:.0f}%"
        elif key == 'avg_sentence_length':
            v1_str = f"{v1:.0f}字"
            v2_str = f"{v2:.0f}字"
        else:
            v1_str = '有' if v1 else '无'
            v2_str = '有' if v2 else '无'
        
        diff = v2 - v1
        diff_str = f"({diff:+.1f})" if isinstance(v1, float) else ""
        
        print(f"   {icon} {name:15s}  {labels[0]}: {v1_str:>10}  {labels[1]}: {v2_str:>10}")
    
    # 关键词对比
    words1 = set(re.findall(r'[\u4e00-\u9fff]{2,}', out1))
    words2 = set(re.findall(r'[\u4e00-\u9fff]{2,}', out2))
    
    common = words1 & words2
    unique1 = words1 - words2
    unique2 = words2 - words1
    
    print(f"\n🔤 关键词分析:")
    print(f"   共同词汇: {len(common)}个")
    print(f"   {labels[0]}独用: {len(unique1)}个 → {', '.join(list(unique1)[:5])}...")
    print(f"   {labels[1]}独用: {len(unique2)}个 → {', '.join(list(unique2)[:5])}...")
    
    # 文本差异展示
    print(f"\n📝 文本差异片段:")
    print("-" * 70)
    
    diff_lines = list(unified_diff(
        out1.splitlines(keepends=True),
        out2.splitlines(keepends=True),
        lineterm=''
    ))
    
    if diff_lines:
        for line in diff_lines[:20]:
            if line.startswith('---'):
                print(f"\n{line}", end='')
            elif line.startswith('+++'):
                print(f"{line}", end='')
            elif line.startswith('@@'):
                print(f"{line}", end='')
            elif line.startswith('-'):
                print(f"  -{line[1:]}", end='')
            elif line.startswith('+'):
                print(f"  +{line[1:]}", end='')
    else:
        print("   (文本高度相似)")
    
    # 综合评分
    score1 = _calculate_overall_score(f1)
    score2 = _calculate_overall_score(f2)
    
    print(f"\n" + "=" * 70)
    print(f"🏆 综合评分:")
    print(f"   {labels[0]}: {score1:.1f}/100 {'✅ 更高' if score1 > score2 else ''}")
    print(f"   {labels[1]}: {score2:.1f}/100 {'✅ 更高' if score2 > score1 else ''}")
    print(f"=" * 70)
    
    return {'scores': (score1, score2), 'similarity': similarity}

def _calculate_overall_score(features):
    """计算综合评分"""
    score = 0
    
    # 结构完整性 (25分)
    if features.get('has_structure'):
        score += 8
    if features.get('has_list'):
        score += 8
    if features.get('has_conclusion'):
        score += 9
    
    # 内容质量 (30分)
    score += min(features.get('unique_word_ratio', 0) * 15, 15)
    score += min(features.get('has_examples', 0) * 5, 5)
    score += min((100 - features.get('long_sentence_ratio', 0)) / 10, 10)
    
    # AI味 (25分)
    score += features.get('ai_patterns', 50) * 0.25
    
    # 表达质量 (20分)
    score += features.get('emotion_score', 50) * 0.2
    
    return min(score, 100)

def keyword_analysis(out1, out2):
    """关键词差异分析"""
    words1 = Counter(re.findall(r'[\u4e00-\u9fff]{2,}', out1))
    words2 = Counter(re.findall(r'[\u4e00-\u9fff]{2,}', out2))
    
    all_words = set(words1.keys()) | set(words2.keys())
    
    print(f"\n🔍 关键词差异分析:")
    print("-" * 50)
    
    diff_data = []
    for word in all_words:
        c1 = words1.get(word, 0)
        c2 = words2.get(word, 0)
        if c1 != c2:
            diff = c2 - c1
            diff_data.append((word, c1, c2, diff))
    
    diff_data.sort(key=lambda x: abs(x[3]), reverse=True)
    
    print(f"{'关键词':^10} | {'输出1':^6} | {'输出2':^6} | {'差异':^6}")
    print("-" * 50)
    
    for word, c1, c2, diff in diff_data[:15]:
        diff_icon = '📈' if diff > 0 else '📉'
        print(f"  {word:^8} | {c1:^6} | {c2:^6} | {diff_icon}{abs(diff):^4}")
    
    return diff_data

def streaming_compare(out1, out2):
    """逐句逐段对比"""
    import textwrap
    
    print(f"\n📖 逐段对比:")
    print("=" * 70)
    
    # 分割成段落
    para1 = [p.strip() for p in re.split(r'\n\n+', out1) if p.strip()]
    para2 = [p.strip() for p in re.split(r'\n\n+', out2) if p.strip()]
    
    print(f"{'段落':^5} | {'输出1':^28} | {'输出2':^28}")
    print("-" * 70)
    
    max_para = max(len(para1), len(para2))
    
    for i in range(max_para):
        p1 = para1[i] if i < len(para1) else ""
        p2 = para2[i] if i < len(para2) else ""
        
        # 截断显示
        p1_short = textwrap.shorten(p1, width=26, placeholder="...")
        p2_short = textwrap.shorten(p2, width=26, placeholder="...")
        
        # 相似度
        if p1 and p2:
            sim = SequenceMatcher(None, p1, p2).ratio()
            sim_icon = '🔄' if sim > 0.5 else '❌'
        else:
            sim_icon = '➖'
        
        print(f"  {i+1:^5} | {sim_icon}{p1_short:^26} | {p2_short:^28}")

def main():
    parser = argparse.ArgumentParser(description='AI输出对比分析工具')
    subparsers = parser.add_subparsers(dest='cmd', help='子命令')
    
    # compare
    cmp_parser = subparsers.add_parser('compare', help='对比输出')
    cmp_parser.add_argument('--out1', '-1', help='输出1文本')
    cmp_parser.add_argument('--out2', '-2', help='输出2文本')
    cmp_parser.add_argument('--file1', '-f1', help='输出1文件')
    cmp_parser.add_argument('--file2', '-f2', help='输出2文件')
    cmp_parser.add_argument('--label1', '-l1', default='模型A', help='标签1')
    cmp_parser.add_argument('--label2', '-l2', default='模型B', help='标签2')
    
    # keyword
    kw_parser = subparsers.add_parser('keyword', help='关键词分析')
    kw_parser.add_argument('out1', help='输出1')
    kw_parser.add_argument('out2', help='输出2')
    
    # analyze
    ana_parser = subparsers.add_parser('analyze', help='单文本分析')
    ana_parser.add_argument('text', help='要分析的文本')
    
    args = parser.parse_args()
    
    if not args.cmd:
        parser.print_help()
        return
    
    if args.cmd == 'compare':
        if args.file1:
            with open(args.file1, 'r', encoding='utf-8') as f:
                out1 = f.read()
        else:
            out1 = args.out1 or input("输入输出1: ")
        
        if args.file2:
            with open(args.file2, 'r', encoding='utf-8') as f:
                out2 = f.read()
        else:
            out2 = args.out2 or input("输入输出2: ")
        
        compare_outputs(out1, out2, [args.label1, args.label2])
        
    elif args.cmd == 'keyword':
        keyword_analysis(args.out1, args.out2)
        
    elif args.cmd == 'analyze':
        f = analyze_text(args.text)
        print(f"\n📊 文本分析:")
        for k, v in f.items():
            print(f"   {k}: {v}")

if __name__ == '__main__':
    main()
