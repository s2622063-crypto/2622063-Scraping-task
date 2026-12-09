"""気象庁APIからデータを取得・整形するモジュール（画面のコードとは分けておく）"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import requests

AREA_URL = "http://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"
ICON_URL = "https://www.jma.go.jp/bosai/forecast/img/{file}"

# 予報データが別コードで配信されている地域（area.json のコード → 予報のコード）
FORECAST_CODE_ALIAS = {
    "014030": "014100",  # 十勝地方 → 釧路・根室・十勝地方
    "460040": "460100",  # 奄美地方 → 鹿児島県
}

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"

with open(BASE_DIR / "weather_codes.json", encoding="utf-8") as f:
    WEATHER_CODES = json.load(f)


@dataclass
class Office:
    code: str
    name: str


@dataclass
class Region:
    code: str
    name: str
    offices: list[Office]


@dataclass
class DailyForecast:
    date: str          # "2026-12-10"
    weather_code: str  # "302"
    weather_text: str  # "雨時々止む"
    icon: str          # 画像のパス（assets内）またはURL
    temp_min: str      # "" のときは未発表
    temp_max: str
    pop: str           # 降水確率（%）


@dataclass
class AreaForecast:
    area_name: str
    days: list[DailyForecast]


def get_json(url: str) -> dict | list:
    res = requests.get(url, timeout=10)
    res.raise_for_status()
    return res.json()


def fetch_regions() -> list[Region]:
    """地域リスト（地方 → 府県予報区）を取得する"""
    data = get_json(AREA_URL)
    return parse_regions(data)


def parse_regions(data: dict) -> list[Region]:
    offices = data["offices"]
    regions = []
    for center_code, center in data["centers"].items():
        children = [
            Office(code=c, name=offices[c]["name"])
            for c in center["children"]
            if c in offices
        ]
        regions.append(Region(code=center_code, name=center["name"], offices=children))
    return regions


def weather_info(code: str) -> tuple[str, str]:
    """天気コード → (天気の文字, アイコン)"""
    info = WEATHER_CODES.get(code)
    if info is None:
        return ("不明", ICON_URL.format(file="100.svg"))
    icon_file, text = info[0], info[3]
    # 先生配布のアイコンが assets に入っていればそれを使い、なければ気象庁のURLから読む
    icon = icon_file if (ASSETS_DIR / icon_file).exists() else ICON_URL.format(file=icon_file)
    return (text, icon)


def fetch_forecast(office_code: str) -> list[AreaForecast]:
    code = FORECAST_CODE_ALIAS.get(office_code, office_code)
    data = get_json(FORECAST_URL.format(code=code))
    return parse_forecast(data)


def parse_forecast(data: list) -> list[AreaForecast]:
    """予報JSONを、地域ごとの日別予報リストに変換する。

    data[0] = 3日間の短期予報、data[1] = 1週間の週間予報。
    週間予報を基本にして、週間予報で空欄になる初日の気温は短期予報で補う。
    """
    short = data[0]
    weekly = data[1] if len(data) > 1 else None

    # 短期予報の気温（地点ごと）を日付別に集める: {日付: [気温, ...]}
    short_temps: dict[str, list[int]] = {}
    if len(short["timeSeries"]) > 2:
        ts = short["timeSeries"][2]
        for t_def, t in zip(ts["timeDefines"], ts["areas"][0]["temps"]):
            if t != "":
                short_temps.setdefault(t_def[:10], []).append(int(t))

    if weekly is None:
        return [_from_short_only(short, short_temps)]

    weather_ts = weekly["timeSeries"][0]
    temp_ts = weekly["timeSeries"][1]
    dates = [d[:10] for d in weather_ts["timeDefines"]]

    results = []
    for i, area in enumerate(weather_ts["areas"]):
        # 気温の地点は天気の地域と同じ順番で並んでいる（なければ先頭を使う）
        temp_area = temp_ts["areas"][min(i, len(temp_ts["areas"]) - 1)]
        days = []
        for j, date in enumerate(dates):
            code = area["weatherCodes"][j]
            text, icon = weather_info(code)
            t_min = temp_area["tempsMin"][j]
            t_max = temp_area["tempsMax"][j]
            if (t_min == "" or t_max == "") and date in short_temps:
                temps = short_temps[date]
                t_min = t_min or str(min(temps))
                t_max = t_max or str(max(temps))
            days.append(DailyForecast(
                date=date, weather_code=code, weather_text=text, icon=icon,
                temp_min=t_min, temp_max=t_max, pop=area["pops"][j],
            ))
        results.append(AreaForecast(area_name=area["area"]["name"], days=days))
    return results


def _from_short_only(short: dict, short_temps: dict) -> AreaForecast:
    ts = short["timeSeries"][0]
    area = ts["areas"][0]
    days = []
    for t_def, code in zip(ts["timeDefines"], area["weatherCodes"]):
        date = t_def[:10]
        text, icon = weather_info(code)
        temps = short_temps.get(date, [])
        days.append(DailyForecast(
            date=date, weather_code=code, weather_text=text, icon=icon,
            temp_min=str(min(temps)) if temps else "",
            temp_max=str(max(temps)) if temps else "",
            pop="",
        ))
    return AreaForecast(area_name=area["area"]["name"], days=days)
