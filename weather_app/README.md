# 天気予報アプリ（個別課題2）

気象庁のAPIを使って、地域を選ぶとその地域の1週間の天気予報を表示するFletアプリです。

## 機能

- 気象庁APIから地域リスト（`area.json`）を取得し、左のサイドバーに「地方 → 都道府県（予報区）」の形で表示
- 地域をクリックすると、その地域の天気予報（`forecast/{地域コード}.json`）を取得
- 日付・天気アイコン・天気・最低/最高気温・降水確率をカードで表示

## ファイル構成

```
src/
├── main.py            # 画面（Flet）
├── jma.py             # 気象庁APIからの取得とデータの整形
├── weather_codes.json # 天気コード → アイコン・天気の対応表
└── assets/            # 天気アイコン（weather.zip の中身を入れる）
```

## 実行方法

```bash
pip install -r requirements.txt
flet run src/main.py
```

天気アイコンは `src/assets/` に入っていればそれを使い、入っていなければ気象庁のサイトから直接読み込みます。

## 使ったAPI

- 地域リスト：http://www.jma.go.jp/bosai/common/const/area.json
- 天気予報：https://www.jma.go.jp/bosai/forecast/data/forecast/{地域コード}.json
- 天気アイコン：https://www.jma.go.jp/bosai/forecast/img/{アイコン}.svg
