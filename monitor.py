import requests
from bs4 import BeautifulSoup
import hashlib
import os
import json
import re
from datetime import datetime, timezone, timedelta

# 目标网址
URL = "https://ga.sc91.org.cn/app/article/list/3008.shtml"

# Server酱 SendKey，从 GitHub Secrets 读取
SENDKEY = os.environ["SENDKEY"]

# 存储已发送链接的文件路径（利用 GitHub Actions 的缓存机制）
SENT_FILE = "sent_links.json"

def get_page():
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(URL, headers=headers, timeout=15)
    r.encoding = "utf-8"
    return r.text

def parse_articles(html):
    soup = BeautifulSoup(html, "html.parser")
    # 请根据实际网页结构调整选择器。
    # 常见公告列表是 ul > li > a，或用 class 选择。
    # 此处示例：选取所有 class="article-list" 下的 a 标签
    items = soup.select("a")
    articles = []
    for a in items:
        title = a.get_text(strip=True)
        href = a.get("href", "")
        if not title or not href:
            continue
        # 只关注标题匹配“招聘公告”或“招聘...公告”的链接
        if re.search(r"招聘.*公告", title):
            # 补全相对链接
            if href.startswith("/"):
                href = "https://ga.sc91.org.cn" + href
            articles.append({"title": title, "url": href})
    return articles

def load_sent():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_sent(sent_urls):
    with open(SENT_FILE, "w") as f:
        json.dump(list(sent_urls), f)

def send_wechat(title, desp):
    url = f"https://sctapi.ftqq.com/{SENDKEY}.send"
    data = {"title": title, "desp": desp}
    requests.post(url, data=data, timeout=10)

def main():
    print(f"Check start at {datetime.now(timezone.utc)}")
    html = get_page()
    articles = parse_articles(html)
    current_urls = {art["url"] for art in articles}
    
    sent_urls = load_sent()
    new_urls = current_urls - sent_urls
    
    if new_urls:
        # 构建推送内容
        new_articles = [art for art in articles if art["url"] in new_urls]
        desp = "\n\n".join([f"[{a['title']}]({a['url']})" for a in new_articles])
        send_wechat("【新招聘公告】", desp)
        print(f"Found {len(new_articles)} new article(s). Notification sent.")
    else:
        print("No new recruitment notice.")
    
    # 更新已发送集合（只保留本次出现的链接，防止集合无限扩大）
    save_sent(current_urls)

if __name__ == "__main__":
    main()
