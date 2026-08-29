#!/usr/bin/env python3
"""CF 22x8 反馈矩阵的解析与存档 (PLAN v2.3 §4.5a).

CF 每个测试直报 8 个字段, norm_tp / norm_c 分列 —— 吞吐侧与延迟侧
不需要反解就能分开读。只记总分等于丢掉 95% 的信息。
"""
import re, json, sys

FIELDS = ('tp','mean_tdr','mean_tpot','dist','norm_tp','norm_c',
          'normalized_score','points')

def parse(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r'\s*#(\d+):', line)
        if not m: continue
        rec = {}
        for f in FIELDS:
            mm = re.search(rf'\b{f}=([-\d.eE+]+)', line)
            if mm: rec[f] = float(mm.group(1))
        if len(rec) == len(FIELDS): out[int(m.group(1))] = rec
    return out

if __name__ == '__main__':
    d = parse(open(sys.argv[1]).read())
    print(f"parsed {len(d)} tests, total points = {sum(v['points'] for v in d.values()):.3f}")
    json.dump({str(k): d[k] for k in sorted(d)}, open(sys.argv[2],'w'), indent=1)
