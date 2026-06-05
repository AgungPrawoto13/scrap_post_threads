import pandas as pd
import json
import re 
import time
import urllib.parse
from curl_cffi import requests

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
print(platform_name)

if not platform_name:
    print("Pilihan tidak valid")
    exit()

SOURCES = pd.read_json('source.json')

if platform_name not in SOURCES:
    print("Platform tidak valid")
    exit()

config = SOURCES[platform_name]
COOKIES = {
    "li_at": config["li_at"].strip(),
    "JSESSIONID": config["jsessionid"].strip(),
    "main_api": config["main_api"]
}
session = requests.Session(
    impersonate="chrome136"
)

def twitter():
    AUTH_TOKEN = config["auth_token"]
    CT0 = config["ct0"]

    if not AUTH_TOKEN and not CT0:
        raise Exception("Cookie auth_token and ct0 tidak ditemukan")

    headers = {
        "x-csrf-token": CT0,
        "x-twitter-active-user": "yes",
        "x-twitter-client-language": "en",
    }

    cookies = {
        "auth_token": AUTH_TOKEN,
        "ct0": CT0,
    }

    response = session.get(
        "https://x.com/home",
        headers=headers,
        cookies=cookies
    )

    print(response.status_code)
    print(response.text[:500])

def get_list_job_id(url):

    li_at = config["li_at"].strip()
    jsessionid = config["jsessionid"].strip()
    clean_csrf = jsessionid.replace('"', '')

    headers = {
        "accept": "application/vnd.linkedin.normalized+json+2.1",
        "accept-language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
        "csrf-token": clean_csrf,
        "x-li-lang": "en_US",
        "x-restli-protocol-version": "2.0.0",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
        "referer": "https://www.linkedin.com/jobs/search/?keywords=Data%20Engineer",
    }

    cookies = {
        "li_at": li_at,
        "JSESSIONID": jsessionid,
    }

    print("Sedang memanen daftar lowongan kerja...")
    response = session.get(url, headers=headers, cookies=cookies)
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
    
        with open("debug_list_jobs.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        print("Sip, data list berhasil disimpan di 'debug_list_jobs.json'")
    
        string_data = json.dumps(data)
        found_ids = re.findall(r'urn:li:fsd_jobPosting:(\d+)', string_data)
        unique_ids = list(set(found_ids))
        
        print(f"\n=== BERHASIL MENDAPATKAN {len(unique_ids)} JOB ID ===")
        print(unique_ids)
        return unique_ids
    else:
        print("Gagal mengambil list job, cek cookies.")
        return []

def clean_csrf_token(jsessionid):
    """Fungsi membersihkan tanda kutip pada JSESSIONID untuk digunakan sebagai CSRF Token"""
    return jsessionid.replace('"', '')

def get_header():
    csrf = clean_csrf_token(COOKIES["JSESSIONID"])
    return {
        "accept": "application/json, text/plain, */*",
        "accept-language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
        "csrf-token": csrf,
        "x-li-lang": "en_US",
        "x-restli-protocol-version": "2.0.0",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    }

def run_job_id(keyword_job, id_job):
    all_job_id = []
    keyword_encoded = urllib.parse.quote(keyword_job)
    
    for start_index in range(0, id_job, 25):
        print(f"[*] Get Main API {keyword_job} | Index Start: {start_index}...")
        
        main_url = f"{COOKIES['main_api']}{keyword_encoded},locationUnion:(geoId:103644278),selectedFilters:(distance:List(25.0)),spellCorrectionEnabled:true)&start={start_index}"
        
        headers = get_header()
        headers["referer"] = "https://www.linkedin.com/jobs/search/"
        
        response = session.get(main_url, headers=headers, cookies=COOKIES)
        
        if response.status_code == 200:
            data_string = json.dumps(response.json())
            # Ekstrak all
            found_ids = re.findall(r'urn:li:fsd_jobPosting:(\d+)', data_string)
            
            all_job_id.extend(found_ids)
            print(f"   [+] Sukses memanen {len(set(found_ids))} ID baru.")
        else:
            print(f"   [!] Mentok/Gagal di index {start_index}. Status: {response.status_code}")
            break
            
        time.sleep(5)
        
    id_unik = list(set(all_job_id))
    print(f"\n[V] SELESAI! Total Berhasil Mengumpulkan {len(id_unik)} ID untuk posisi {keyword_job}!")
    return id_unik

list_id_baru = run_job_id("Database Administration", 5)
list_urn_custom = []
for job_id in list_id_baru:
    urn_format = f"urn%3Ali%3Afsd_jobPostingCard%3A%28{job_id}%2CJOB_DETAILS%29"
    list_urn_custom.append(urn_format)

string_urn_siap_pakai = ",".join(list_urn_custom)
url_prefetch_custom = f"{COOKIES['url_jobs']}({string_urn_siap_pakai}),count:5),jobDetailsContext:(isJobSearch:true))&queryId=voyagerJobsDashJobCards.e2f4bbd51b4b4ed8ad8cb2a3d8177989"

get_list_job_id(url_prefetch_custom)
print("daftar id yang baru", list_id_baru)

