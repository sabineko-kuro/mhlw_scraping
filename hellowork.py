import os
import sys
import time
import stat
import argparse
import pandas as pd
from tqdm import tqdm
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import re

# === 処理開始時刻を記録 ===
start_time = time.time()

# === 引数定義 ===
parser = argparse.ArgumentParser(
    description='厚生労働省の職業紹介事業者情報をスクレイピングするスクリプト。\n'
                '--show-browser を指定するとブラウザが表示されます。\n'
                '--max-page はページ数制限（例: --max-page 3）、--target-year は年度指定（例: --target-year 令和05年度）\n'
                '--area は都道府県ブロック指定（複数可、例: --area kanto chugoku）'
)
parser.add_argument('--show-browser', action='store_true', help='ブラウザを表示して処理を確認したい場合に使用（省略時はヘッドレス）')
parser.add_argument('--max-page', type=int, default=9999, help='最大ページ数（例: --max-page 3）')
parser.add_argument('--target-year', type=str, default='令和05年度', help='詳細ページから取得する年度（例: --target-year 令和05年度）')
parser.add_argument('--area', nargs='*', choices=[
    'hokkaido_tohoku', 'kanto', 'koshinetsu_hokuriku', 'tokai', 'kinki', 'chugoku', 'shikoku', 'kyushu_okinawa'
], help='検索対象の地域ブロック（複数可）')
args = parser.parse_args()

# === Chromeオプション設定 ===
options = webdriver.ChromeOptions()
if not args.show_browser:
    print("🧊 ヘッドレスモード：ON")
    options.add_argument('--headless')
else:
    print("🟢 ヘッドレスモード：OFF（ブラウザ表示）")
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')

# === ChromeDriver準備 ===
webdriver_path = ChromeDriverManager().install()
expect_binary_name = 'chromedriver'
if os.name == 'nt':
    expect_binary_name += '.exe'
actual_binary_name = os.path.basename(webdriver_path)
if actual_binary_name != expect_binary_name:
    webdriver_path = os.path.join(os.path.dirname(webdriver_path), expect_binary_name)
# 実行権限付与
if os.name != 'nt':  # Windows以外の場合のみ実行権限を付与
    st = os.stat(webdriver_path)
    os.chmod(webdriver_path, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
chrome_service = Service(executable_path=webdriver_path)
driver = webdriver.Chrome(service=chrome_service, options=options)
print("✅ ChromeDriver 準備完了")
wait = WebDriverWait(driver, 10)

# === ブロックIDマッピング ===
AREA_CHECKBOX_IDS = {
    'hokkaido_tohoku': 'ID_cbHokkaido_Tohoku1',
    'kanto': 'ID_cbKanto1',
    'koshinetsu_hokuriku': 'ID_cbKoshinetsu_Hokuriku1',
    'tokai': 'ID_cbTokai1',
    'kinki': 'ID_cbKinki1',
    'chugoku': 'ID_cbChugoku1',
    'shikoku': 'ID_cbShikoku1',
    'kyushu_okinawa': 'ID_cbKyushu_Okinawa1'
}

# === 追加処理：フォーマット統一関数 ===
def format_name(text: str) -> str:
    if not text: return ""
    text = re.sub(r'[ \u00A0\u2000-\u200B\u3000\t]+', '　', text)
    法人種別 = (
        '株式会社',
        '有限会社',
        '合同会社',
        '合名会社',
        '合資会社',
        '一般社団法人',
        '公益社団法人',
        '一般財団法人',
        '公益財団法人',
        '特定非営利活動法人',
        'ＮＰＯ法人',
        '事業協同組合',
        '農業協同組合'
        )
    for corp_type in 法人種別:
        escaped_corp_type = re.escape(corp_type)
        text = re.sub(rf'\s*?({escaped_corp_type})\s*', r'\1', text)
        text = re.sub(rf'　+({escaped_corp_type})', r'\1', text)
        text = re.sub(rf'({escaped_corp_type})　+', r'\1', text)
    return text.strip('　 ')

# === 詳細ページの値を取得する関数 ===
def get_detail_value(href: str, target_year: str) -> dict:
    try:
        main_window = driver.current_window_handle
        driver.execute_script("window.open(arguments[0]);", href)
        driver.switch_to.window(driver.window_handles[-1])
        #time.sleep(1)

        # BeautifulSoupでHTMLをパース
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')

        def get_text(selector):
            el = soup.select_one(selector)
            return el.text.strip().replace('\u3000', ' ') if el else ''

        result = {
            '許可番号': get_text('#ID_lbKyokatodokedeNo'),
            '事業主氏名': format_name(get_text('#ID_lbJigyonushiName')),
            '事業所名称': format_name(get_text('#ID_lbJigyoshoName')),
            '所在地': get_text('#ID_lbJigyoshoAddress').replace('\n', ''),
            '電話番号': get_text('#ID_lbTel'),
            f'{target_year}実績': '該当年度なし'
        }

        # 年度別実績のテーブル（2つ目のsearchDet）の取得
        tables = soup.select('table#searchDet')
        if len(tables) >= 2:
            for tr in tables[1].select('tr'):
                tds = tr.find_all('td')
                if len(tds) >= 2 and target_year in tds[0].text:
                    result[f'{target_year}実績'] = tds[1].text.strip()
                    break

        driver.close()
        driver.switch_to.window(main_window)
        return result

    except Exception as e:
        print(f"⚠️ 詳細ページ取得失敗: {e}")
        driver.close()
        driver.switch_to.window(main_window)
        return {
            '許可番号': '',
            '事業主氏名': '',
            '事業所名称': '',
            '所在地': '',
            '電話番号': '',
            f'{target_year}実績': '取得エラー'
        }

# === トップページにアクセス ===
driver.get("https://jinzai.hellowork.mhlw.go.jp/JinzaiWeb")
print("📄 トップページにアクセス中...")

# === 職業紹介事業者ページへ遷移 ===
intro_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="text_area"]/div[2]/dl/dt[2]/a/img')))
intro_button.click()
print("📄 職業紹介事業者ページに移動中...")

# === 検索条件の指定（都道府県ブロック） ===
if not args.area:
    print("🔎 検索対象エリア：全国")
    zenkoku_checkbox = wait.until(EC.element_to_be_clickable((By.ID, 'ID_cbZenkoku1')))
    if not zenkoku_checkbox.is_selected():
        zenkoku_checkbox.click()
else:
    print("🔎 検索対象エリア：", end="")
    readable_names = {
        'hokkaido_tohoku': '北海道／東北',
        'kanto': '関東',
        'koshinetsu_hokuriku': '甲信越／北陸',
        'tokai': '東海',
        'kinki': '近畿',
        'chugoku': '中国',
        'shikoku': '四国',
        'kyushu_okinawa': '九州／沖縄'
    }
    print("、".join([readable_names[a] for a in args.area]))
    
    for area_key in args.area:
        checkbox_id = AREA_CHECKBOX_IDS.get(area_key)
        if checkbox_id:
            checkbox = wait.until(EC.element_to_be_clickable((By.ID, checkbox_id)))
            if not checkbox.is_selected():
                checkbox.click()

# === 有料職業紹介事業にチェック ===
yuuryo_checkbox = wait.until(EC.element_to_be_clickable((By.ID, 'ID_cbJigyoshoKbnYu1')))
if not yuuryo_checkbox.is_selected():
    yuuryo_checkbox.click()
#time.sleep(1)

# === 検索実行 ===
search_buttons = driver.find_elements(By.ID, 'id_btnSearch')
if len(search_buttons) >= 2:
    search_buttons[1].click()
    print("🔍 検索実行...")
else:
    print("❌ 検索ボタンが見つかりませんでした。")
    driver.quit()
    sys.exit(1)
time.sleep(3)

# === 総件数の取得 ===
try:
    total_count_element = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="ID_lbSearchCount"]')))
    total_count_text = total_count_element.text.strip()
    # "〇〇件" のような形式から数字部分を抽出
    import re
    total_count_match = re.search(r'(\d+)', total_count_text)
    total_count = int(total_count_match.group(1)) if total_count_match else 0
    print(f"📊 検索結果総件数: {total_count}件")
except Exception as e:
    print(f"⚠️ 総件数の取得に失敗しました: {e}")
    total_count = 0

# === データ格納用リスト ===
all_results = []
error_results = []
current_page = 1
processed_count = 0

# === 全体の進捗バーを初期化 ===
pbar = tqdm(
    total=total_count,
    desc="📦 全体の進捗",
    unit="件",
    bar_format='{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} [{elapsed}]'  # 残り時間表示なし
    )

# === ページごとの処理ループ ===
while current_page <= args.max_page:
    try:
        # 進捗バーの説明を更新してページ移動を表示
        pbar.set_description(f"📦 全体の進捗 (ページ {current_page} 処理中)")

        search_area = driver.find_element(By.ID, "search")
        rows = search_area.find_elements(By.CSS_SELECTOR, 'table tr')[1:]
        valid_rows = [r for r in rows if len(r.find_elements(By.TAG_NAME, 'td')) >= 4]

        for row in valid_rows:
            cells = row.find_elements(By.TAG_NAME, 'td')

            # === 許可番号・最新実績 ===
            許可番号 = cells[0].text.strip().split('\n')[0]
            最新実績 = cells[3].text.strip()

            # === 詳細ページからの年度別実績 ===
            try:
                detail_link = row.find_element(By.NAME, "linkKyokatodokedeNo")
                href = detail_link.get_attribute("href")
                詳細データ = get_detail_value(href, args.target_year)
            except Exception as e:
                tqdm.write(f"⚠️ 行の処理中にエラー: {e}")
                詳細実績 = "取得エラー"
                error_results.append({
                    '許可番号': 詳細データ.get('許可番号'),
                    '事業主氏名': 詳細データ.get('事業主氏名'),
                    '事業所名称': 詳細データ.get('事業所名称'),
                    '所在地': 詳細データ.get('所在地'),
                    '電話番号': 詳細データ.get('電話番号'),
                    '最新実績': 最新実績,
                    f'{args.target_year}実績': 詳細データ.get(f'{args.target_year}実績', '取得エラー'),
                    'エラー内容': str(e)
                })

            all_results.append({
                '許可番号': 詳細データ.get('許可番号'),
                '事業主氏名': 詳細データ.get('事業主氏名'),
                '事業所名称': 詳細データ.get('事業所名称'),
                '所在地': 詳細データ.get('所在地'),
                '電話番号': 詳細データ.get('電話番号'),
                '最新実績': 最新実績,
                f'{args.target_year}実績': 詳細データ.get(f'{args.target_year}実績', '取得エラー')
            })

            # 全体の進捗バーを更新
            processed_count += 1
            pbar.update(1)

        # === 次ページに進む ===
        try:
            next_link = wait.until(EC.element_to_be_clickable((By.XPATH, f'//a[starts-with(@id,"ID_pager") and text()="{current_page + 1}"]')))
            next_link.click()
        except:
            try:
                next_block = wait.until(EC.element_to_be_clickable((By.XPATH, '//a[starts-with(@id,"ID_pager") and contains(text(), ">>")]')))
                next_block.click()
            except:
                break  # ページ送り不能＝終了

        current_page += 1
        time.sleep(2)

    except Exception as e:
        tqdm.write(f"⚠️ ページ {current_page} の処理中にエラー: {e}")
        current_page += 1
        continue

# === 進捗バーを閉じる ===
pbar.close()

# === 結果CSV出力 ===
driver.quit()
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
area_str = "_".join(args.area) if args.area else "zenkoku"
script_dir = os.path.dirname(os.path.abspath(__file__))
output_file = os.path.join(script_dir, f"hellowork_results_{area_str}_{timestamp}.csv")
error_file = os.path.join(script_dir, f"hellowork_errors_{area_str}_{timestamp}.csv")

if all_results:
    pd.DataFrame(all_results).to_csv(output_file, index=False, encoding="utf-8-sig")
    print(f"\n✅ {len(all_results)} 件のデータを {output_file} に出力しました。")
else:
    print("\n⚠️ データが取得できませんでした。")

if error_results:
    pd.DataFrame(error_results).to_csv(error_file, index=False, encoding="utf-8-sig")
    print(f"⚠️ エラー発生行を {error_file} に出力しました。")

# === 処理時間の出力 ===
print()
elapsed = time.time() - start_time
print(f"⏱️ 処理完了：{elapsed:.2f} 秒")
