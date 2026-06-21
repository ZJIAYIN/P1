"""
Scrapy 一键测试：所有活跃爬虫各跑 20 条
"""

import subprocess
import sys
import time
from news_spider.spiders import ACTIVE_SPIDERS
from crawler.config import SPIDERS

# 按配置顺序测试
test_list = [(s["name"], s["label"]) for s in SPIDERS if s["name"] in ACTIVE_SPIDERS]

results = []

for name, label in test_list:
    print(f"\n{'='*50}")
    print(f"🧪 测试: {label} ({name})")
    print(f"{'='*50}")

    start = time.time()
    cmd = [
        sys.executable, "-m", "scrapy", "crawl", name,
        "-s", "CLOSESPIDER_ITEMCOUNT=20",
        "-s", "LOG_LEVEL=WARNING",
    ]

    try:
        subprocess.run(cmd, timeout=60)
        elapsed = time.time() - start
        results.append((name, label, "✅", f"{elapsed:.0f}s"))
    except subprocess.TimeoutExpired:
        results.append((name, label, "⏰", "超时"))
    except Exception as e:
        results.append((name, label, "❌", str(e)[:20]))

print(f"\n\n{'='*50}")
print("📊 测试汇总")
print(f"{'='*50}")
print(f"{'爬虫':12s} {'结果':4s} {'耗时':8s}")
print("-" * 30)
for name, label, status, elapsed in results:
    print(f"{label:12s} {status:4s} {elapsed:8s}")
