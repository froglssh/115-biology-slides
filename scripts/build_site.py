#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_site.py — 把一疊投影片圖檔 + 逐頁旁白，組成一個「左圖右文、可朗讀、可全螢幕」的教學網頁。

用法：
  python3 build_site.py \
      --images   /path/to/origin_image \
      --narration /path/to/speech.md \
      --title    "115學年度分科測驗生物科逐題解題簡報" \
      --footer   "麗山高中生物科" \
      --out      /path/to/index.html
"""
import argparse, json, os, re, sys, glob

def parse_narration(path):
    """回傳 dict: {slide_number: {'title':str, 'paras':[str,...]}}"""
    if not path or not os.path.exists(path):
        return {}
    raw = open(path, encoding="utf-8").read()
    out = {}
    
    # 匹配 "## Slide 1: 第1題：卡爾文循環" 或 "## 12" 等格式
    pattern = r'^\s*##\s*(?:Slide\s*)?(?:第)?\s*(\d+)\s*(?:頁)?(?:\s*[:：]\s*(.*?))?\s*$'
    matches = list(re.finditer(pattern, raw, flags=re.M))
    
    for idx, match in enumerate(matches):
        num = int(match.group(1))
        title = (match.group(2) or "").strip()
        
        # 尋找內文起點與終點
        start_pos = match.end()
        end_pos = matches[idx+1].start() if idx + 1 < len(matches) else len(raw)
        
        body = raw[start_pos:end_pos].strip()
        
        # 如果內文中有 "標題：" 的行，則做為覆蓋/備用
        m = re.search(r'^\**\s*標題\s*\**\s*[：:]\s*\**\s*(.+?)\s*\**\s*$', body, flags=re.M)
        if m:
            title = m.group(1).strip()
            body = body.replace(m.group(0), "", 1)
            
        paras = [ln.strip() for ln in body.split("\n")
                 if ln.strip() and not ln.strip().startswith("---") and not ln.strip().startswith("#")]
        out[num] = {"title": title, "paras": paras}
    return out

def collect_images(images_dir):
    files = sorted(glob.glob(os.path.join(images_dir, "slide_*.png")))
    nums = []
    for f in files:
        m = re.search(r'slide_(\d+)\.png$', os.path.basename(f))
        if m:
            nums.append(int(m.group(1)))
    return sorted(nums)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True)
    ap.add_argument("--narration", default="")
    ap.add_argument("--title", default="教學簡報")
    ap.add_argument("--footer", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--img-dir", default="")
    ap.add_argument("--subtitle", default="115分科測驗生物科 · 逐題解題說明")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    tpl_path = os.path.join(here, "..", "assets", "template.html")
    if not os.path.exists(tpl_path):
        sys.exit(f"[錯誤] 找不到模板檔案 {tpl_path}")
        
    template = open(tpl_path, encoding="utf-8").read()

    nums = collect_images(args.images)
    if not nums:
        sys.exit(f"[錯誤] 在 {args.images} 找不到 slide_XX.png 圖檔。")
    narr = parse_narration(args.narration)

    slides = []
    for n in nums:
        info = narr.get(n, {})
        slides.append({
            "n": n,
            "title": info.get("title", "") or f"第 {n} 頁",
            "paras": info.get("paras", []),
        })

    if args.narration and set(narr.keys()) != set(nums):
        miss = sorted(set(nums) - set(narr.keys()))
        extra = sorted(set(narr.keys()) - set(nums))
        print(f"[提醒] 圖檔與旁白頁數不完全對應：缺旁白的頁={miss}；多出的旁白頁={extra}")

    img_dir = args.img_dir or os.path.basename(os.path.normpath(args.images))
    footer = args.footer or args.title

    html = template
    html = html.replace("__SLIDES_JSON__", json.dumps(slides, ensure_ascii=False))
    html = html.replace("__TITLE__", args.title)
    html = html.replace("__FOOTER__", footer)
    html = html.replace("__IMG_DIR__", img_dir)
    html = html.replace("研習教學簡報 · 圖文對照瀏覽", args.subtitle)
    html = html.replace("__TOTAL__", str(len(slides)))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    open(args.out, "w", encoding="utf-8").write(html)
    print(f"[完成] 已輸出 {args.out}")
    print(f"       共 {len(slides)} 頁；圖片相對路徑 = {img_dir}/slide_XX.png")
    print(f"       請確認 .html 與『{img_dir}』資料夾放在同一層，直接雙擊即可開啟。")

if __name__ == "__main__":
    main()
