"""讀取點擊紀錄，算出各來源、各標籤的點擊率，寫成 prefs.md。

用法：python3 learn.py
資料：picks.json（推薦過什麼）＋ Worker /stats（點了什麼，最近 90 天明細＋長期累計）
"""
import json, urllib.request, datetime
from collections import Counter

API = 'https://daily-sip.dailysip.workers.dev/stats'
WINDOW = 90       # 只看最近 90 天
MIN_CLICKS = 10   # 點擊總數不到這個數，就還不調整
PRIOR = 2         # 平滑：每一組先當作「推薦 2 次、點 0.4 次」，避免一兩筆資料就下結論

days = json.load(open('picks.json'))['days']
req = urllib.request.Request(API, headers={'User-Agent': 'daily-sip-learn'})
stats = json.load(urllib.request.urlopen(req, timeout=20))
recent = stats['recent']

today = datetime.date.today()
cut = (today - datetime.timedelta(days=WINDOW)).isoformat()
clicked = {(c['date'], c['url']) for c in recent}
active_days = {c['date'] for c in recent}  # 整天都沒點的日子不算（可能只是沒空看）

shown_src, shown_tag, hit_src, hit_tag = Counter(), Counter(), Counter(), Counter()
for d in days:
    if d['date'] < cut or d['date'] not in active_days:
        continue
    for p in d['picks']:
        shown_src[p['source']] += 1
        shown_tag[p['tag']] += 1
        if (d['date'], p['url']) in clicked:
            hit_src[p['source']] += 1
            hit_tag[p['tag']] += 1

base = (sum(hit_src.values()) / max(1, sum(shown_src.values()))) if shown_src else 0.2
rate = lambda h, s: (h + PRIOR * base) / (s + PRIOR)

def table(shown, hit):
    rows = sorted(shown, key=lambda k: -rate(hit[k], shown[k]))
    out = ['| 項目 | 推薦 | 點擊 | 分數 |', '|---|---|---|---|']
    out += [f'| {k} | {shown[k]} | {hit[k]} | {rate(hit[k], shown[k]) / base if base else 0:.2f} |' for k in rows]
    return '\n'.join(out), rows

total = len(recent)
lines = [f'# 閱讀偏好（{today.isoformat()} 自動產生）', '',
         f'- 最近 {WINDOW} 天點擊 {total} 篇，有點擊的日子 {len(active_days)} 天，整體點擊率 {base:.0%}。',
         '- 分數 1.00 = 平均；大於 1 = 比平均更常點，小於 1 = 較少點。']
if total < MIN_CLICKS:
    lines.append(f'- 資料還不夠（少於 {MIN_CLICKS} 篇點擊），今天照原本規則選，不做加權。')
else:
    t1, r1 = table(shown_src, hit_src)
    t2, r2 = table(shown_tag, hit_tag)
    lines += ['', '## 來源', t1, '', '## 主題標籤', t2]
long = stats['scores']
if long:
    lines += ['', '## 長期累計點擊（不會過期）', '| 來源 | 標籤 | 點擊 |', '|---|---|---|']
    lines += [f"| {s['source']} | {s['tag']} | {s['clicks']} |" for s in long[:20]]
open('prefs.md', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
