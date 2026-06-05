import time
import json
import pandas as pd
from playwright.sync_api import sync_playwright

print("""
Choose Platform:
1. Threads
2. LinkedIn
3. Twitter
""")

choice = input("Enter number: ").strip()

platform_map = {
    "1": "threads",
    "2": "linkedin",
    "3": "twitter"
}

platform_name = platform_map.get(choice)

if not platform_name:
    print("Pilihan tidak valid")
    exit()

SOURCES = pd.read_json('source.json')

if platform_name not in SOURCES:
    print("Platform tidak valid")
    exit()

config = SOURCES[platform_name]
collected_posts = set()
collected = set()

with sync_playwright() as p:

    context = p.chromium.launch_persistent_context(
        user_data_dir=config["profile"],
        channel="chrome",
        headless=False,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--start-maximized"
        ]
    )

    SEARCH_QUERY=config["query"] #harusnya input user
    print("cek query",SEARCH_QUERY )
    page = context.new_page()
    print(f"\nOpen {platform_name} ...")
    page.goto(f"{config['url']}q={SEARCH_QUERY}&src=typed_query")
    page.wait_for_timeout(2000)

    # tutup popup jika muncul
    try:
        page.keyboard.press("Escape")
    except:
        pass

    # lakukan scroll beberapa kali
    for scroll in range(10):

        print(f"\nSCROLL KE-{scroll+1}")
        element = page.locator(config["selector"])
        total = element.count()
        print(f"Total element ditemukan: {total}")

        for i in range(total):

            try:
                text = element.nth(i).inner_text()
                if not text:
                    continue

                if text not in collected_posts:
                    collected_posts.add(text)
                    print("\n" + "=" * 60)
                    print(text)

            except Exception as e:
                print(e)

        page.mouse.wheel(0, 5000)
        time.sleep(3)

    print("\nTOTAL UNIQUE POSTS:", len(collected_posts))
    print(f"{config['url']}q={SEARCH_QUERY}&src=typed_query")
    context.close()