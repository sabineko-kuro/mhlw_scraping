# 厚生労働省 職業紹介事業者 情報スクレイピングツール

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) ## 概要

このリポジトリには、厚生労働省が提供する「人材サービス総合サイト」（職業紹介事業検索）から、有料職業紹介事業者の情報をスクレイピングするためのPythonスクリプトが含まれています。

指定された条件（地域ブロック、取得対象年度など）に基づいて事業者情報を検索し、詳細ページから事業者名、所在地、電話番号、許可番号、指定年度の実績などを取得してCSVファイルに出力します。

**注意:** Webサイトのスクレイピングは、対象サイトの利用規約やrobots.txtを確認し、サーバーに過度な負荷をかけないよう注意して行ってください。本ツールの利用によって生じた問題について、作成者は一切の責任を負いません。

## 主な機能

* 厚生労働省の人材サービス総合サイトから有料職業紹介事業者の情報を取得
* 特定の地域ブロック（北海道/東北、関東、甲信越/北陸、東海、近畿、中国、四国、九州/沖縄）または全国を指定して検索可能
* 詳細ページから指定した年度（例: `令和05年度`）の事業実績を取得
* ヘッドレスモードでの実行（デフォルト）と、ブラウザ表示モードでの実行を選択可能
* 処理件数が多い場合でも、`tqdm`による進捗バー表示
* `webdriver-manager`により、実行環境に応じたChromeDriverを自動的にダウンロード・設定
* 処理結果をタイムスタンプ付きのCSVファイル (`hellowork_results_*.csv`) に出力
* 詳細ページの取得等でエラーが発生した場合、エラー情報を別のCSVファイル (`hellowork_errors_*.csv`) に出力
* 取得する最大ページ数を指定可能 (`--max-page`)

## 動作環境

* Python 3.8 以上
* Google Chrome ブラウザ
* 以下のPythonライブラリ (詳細は `requirements.txt` を参照)
    * `selenium`
    * `pandas`
    * `webdriver-manager`
    * `beautifulsoup4`
    * `tqdm`

## セットアップ

1.  **リポジトリのクローン:**
    ```bash
    git clone [https://github.com/your-username/your-repository-name.git](https://github.com/your-username/your-repository-name.git) <your_directory_name>
    cd <your_directory_name>
    ```
    *(注: `your-username/your-repository-name` は実際のリポジトリのURLに置き換えてください)*

2.  **Python仮想環境の作成（推奨）:**
    ```bash
    python -m venv venv
    # Windowsの場合
    .\venv\Scripts\activate
    # macOS/Linuxの場合
    source venv/bin/activate
    ```

3.  **必要なライブラリのインストール:**
    ```bash
    pip install -r requirements.txt
    ```
    *(注: このリポジトリに `requirements.txt` ファイルを作成し、以下の内容を記述してください)*

    ```plaintext
    # requirements.txt
    selenium
    pandas
    webdriver-manager
    beautifulsoup4
    tqdm
    ```

4.  **Google Chromeのインストール:**
    システムにGoogle Chromeがインストールされていない場合は、[公式サイト](https://www.google.com/chrome/)からダウンロードしてインストールしてください。

## 使い方

スクリプトはコマンドラインから実行します。

```bash
python scrape_hellowork.py [オプション]