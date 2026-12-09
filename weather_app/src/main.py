"""個別課題2：気象庁APIを使った天気予報アプリ（Flet）"""

from __future__ import annotations

import flet as ft

import jma

WEEKDAYS = ["月", "火", "水", "木", "金", "土", "日"]


def format_date(date_str: str) -> str:
    """'2026-12-10' → '2026-12-10 (木)'"""
    from datetime import date

    d = date.fromisoformat(date_str)
    return f"{date_str} ({WEEKDAYS[d.weekday()]})"


def forecast_card(day: jma.DailyForecast) -> ft.Card:
    """1日分の天気カード"""
    t_min = f"{day.temp_min}°C" if day.temp_min else "--°C"
    t_max = f"{day.temp_max}°C" if day.temp_max else "--°C"
    pop = f"降水確率 {day.pop}%" if day.pop else ""
    return ft.Card(
        elevation=2,
        content=ft.Container(
            padding=12,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Text(format_date(day.date), weight=ft.FontWeight.BOLD, size=13),
                    ft.Image(src=day.icon, width=64, height=64),
                    ft.Text(day.weather_text, size=13, text_align=ft.TextAlign.CENTER),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=4,
                        controls=[
                            ft.Text(t_min, color=ft.Colors.BLUE_600, weight=ft.FontWeight.BOLD),
                            ft.Text("/"),
                            ft.Text(t_max, color=ft.Colors.RED_600, weight=ft.FontWeight.BOLD),
                        ],
                    ),
                    ft.Text(pop, size=11, color=ft.Colors.GREY_700),
                ],
            ),
        ),
    )


def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.window.width = 1100
    page.window.height = 760
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT  # Macのダークモードでも文字が見えるように
    page.bgcolor = ft.Colors.BLUE_GREY_100

    page.appbar = ft.AppBar(
        leading=ft.Icon(ft.Icons.WB_SUNNY, color=ft.Colors.WHITE),
        title=ft.Text("天気予報", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
        bgcolor=ft.Colors.INDIGO_700,
    )

    # 右側：天気予報の表示エリア
    title_text = ft.Text("左のリストから地域を選択してください", size=20, weight=ft.FontWeight.BOLD)
    forecast_view = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=16)
    content_area = ft.Container(
        expand=True,
        padding=20,
        content=ft.Column([title_text, forecast_view], expand=True, spacing=12),
    )

    def show_message(msg: str, color=ft.Colors.BLACK):
        forecast_view.controls = [ft.Text(msg, color=color)]
        page.update()

    def on_office_click(e):
        office: jma.Office = e.control.data
        title_text.value = f"{office.name}の天気予報"
        forecast_view.controls = [ft.ProgressRing()]
        page.update()

        try:
            area_forecasts = jma.fetch_forecast(office.code)
        except Exception as ex:  # 通信エラーなど
            show_message(f"天気予報を取得できませんでした：{ex}", ft.Colors.RED)
            return

        sections = []
        for af in area_forecasts:
            sections.append(ft.Text(af.area_name, size=16, weight=ft.FontWeight.BOLD))
            sections.append(
                ft.ResponsiveRow(
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        ft.Container(forecast_card(d), col={"xs": 12, "sm": 6, "md": 4, "lg": 3})
                        for d in af.days
                    ],
                )
            )
        forecast_view.controls = sections
        page.update()

    # 左側：地域リスト
    region_list = ft.ListView(expand=True, spacing=0)
    sidebar = ft.Container(
        width=280,
        bgcolor=ft.Colors.BLUE_GREY_700,
        content=ft.Column(
            expand=True,
            controls=[
                ft.Container(
                    padding=12,
                    content=ft.Text("地域を選択", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                ),
                region_list,
            ],
        ),
    )

    page.add(ft.Row([sidebar, content_area], expand=True, spacing=0))

    try:
        regions = jma.fetch_regions()
    except Exception as ex:
        show_message(f"地域リストを取得できませんでした：{ex}", ft.Colors.RED)
        return

    for region in regions:
        region_list.controls.append(
            ft.ExpansionTile(
                title=ft.Text(region.name, color=ft.Colors.WHITE),
                subtitle=ft.Text(region.code, color=ft.Colors.GREY_300, size=12),
                icon_color=ft.Colors.WHITE,
                collapsed_icon_color=ft.Colors.WHITE,
                controls=[
                    ft.ListTile(
                        title=ft.Text(office.name, color=ft.Colors.WHITE),
                        subtitle=ft.Text(office.code, color=ft.Colors.GREY_300, size=12),
                        data=office,
                        on_click=on_office_click,
                    )
                    for office in region.offices
                ],
            )
        )
    page.update()


if __name__ == "__main__":
    # Flet 1.x は ft.run、それより前のバージョンは ft.app
    run = getattr(ft, "run", None) or ft.app
    run(main, assets_dir=str(jma.ASSETS_DIR))
