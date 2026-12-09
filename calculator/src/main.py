"""個別課題1：電卓の改良（Flet）

Flet公式チュートリアルの電卓をもとに、次の機能を追加した。
- 計算中の式を上に表示する（例: 12 + 3 =）
- √（平方根）、x²（2乗）、⌫（1文字消す）ボタン
- 0で割ったときや、負の数の√のときに「エラー」と表示する
- 計算結果の小数の誤差を丸める（0.1 + 0.2 が 0.3 になる）
- 大きな数を3桁ごとにカンマで区切って表示する
- キーボードからも入力できる
"""

from __future__ import annotations

import math

import flet as ft

ERROR = "エラー"


# ---------- 計算のための関数（画面とは関係ない部分） ----------

def format_number(num: float) -> str:
    """計算結果を見やすい文字に変換する"""
    num = round(num, 10)  # 0.30000000000000004 のような誤差を丸める
    if num == int(num):
        return f"{int(num):,}"  # 整数なら .0 を消して、3桁ごとにカンマ
    return f"{num:,.10f}".rstrip("0")


def format_input(raw: str) -> str:
    """入力中の数字（カンマなし）に、整数部分だけカンマを付ける。

    例: "1234.5" → "1,234.5"、"1234." → "1,234."
    """
    if raw in ("", "-"):
        return "0"
    int_part, dot, frac_part = raw.partition(".")
    return f"{int(int_part):,}{dot}{frac_part}"


def to_float(text: str) -> float:
    """表示されている文字（カンマ付き）を数値に戻す"""
    return float(text.replace(",", ""))


def calculate(a: float, b: float, operator: str) -> float | str:
    """2つの数を四則演算する。0で割ったときはエラーを返す"""
    if operator == "+":
        return a + b
    if operator == "-":
        return a - b
    if operator == "×":
        return a * b
    if operator == "÷":
        if b == 0:
            return ERROR
        return a / b
    return b


# ---------- 画面 ----------

def main(page: ft.Page):
    page.title = "電卓"
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 360
    page.window.height = 600
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # 電卓の状態
    state = {
        "operand1": 0.0,      # 1つ目の数
        "operator": None,     # 選ばれた演算子（まだなければ None）
        "new_operand": True,  # 次に数字を押したら新しく入力し直すか
    }

    expression = ft.Text(value="", color=ft.Colors.GREY_400, size=16)
    result = ft.Text(value="0", color=ft.Colors.WHITE, size=40)

    def reset():
        state["operand1"] = 0.0
        state["operator"] = None
        state["new_operand"] = True
        expression.value = ""

    def press(data: str):
        """ボタンやキーが押されたときの処理"""
        # エラー表示中は、どのボタンを押しても一度リセットする
        if result.value == ERROR and data != "AC":
            result.value = "0"
            reset()

        if data in "0123456789":
            if state["new_operand"] or result.value == "0":
                result.value = data
            elif len(result.value.replace(",", "")) < 15:  # 15桁まで
                result.value = format_input(result.value.replace(",", "") + data)
            state["new_operand"] = False

        elif data == ".":
            if state["new_operand"]:
                result.value = "0."
                state["new_operand"] = False
            elif "." not in result.value:
                result.value += "."

        elif data in ("+", "-", "×", "÷"):
            # 「3 + 4 ×」のように続けたときは、先に 3 + 4 を計算しておく
            if not state["new_operand"]:
                answer = calculate(state["operand1"], to_float(result.value), state["operator"])
                result.value = answer if answer == ERROR else format_number(answer)
            if result.value != ERROR:
                state["operand1"] = to_float(result.value)
                expression.value = f"{result.value} {data}"
            state["operator"] = data
            state["new_operand"] = True

        elif data == "=":
            a = state["operand1"]
            b = to_float(result.value)
            answer = calculate(a, b, state["operator"])
            if state["operator"] is None:
                expression.value = f"{format_number(b)} ="
            else:
                expression.value = f"{format_number(a)} {state['operator']} {format_number(b)} ="
            result.value = answer if answer == ERROR else format_number(answer)
            state["operand1"] = 0.0
            state["operator"] = None
            state["new_operand"] = True

        elif data == "AC":
            result.value = "0"
            reset()

        elif data == "⌫":
            if not state["new_operand"]:
                result.value = format_input(result.value.replace(",", "")[:-1])

        elif data == "+/-":
            result.value = format_number(-to_float(result.value))

        elif data == "%":
            result.value = format_number(to_float(result.value) / 100)
            state["new_operand"] = True

        elif data == "√":
            num = to_float(result.value)
            expression.value = f"√({result.value})"
            result.value = ERROR if num < 0 else format_number(math.sqrt(num))
            state["new_operand"] = True

        elif data == "x²":
            num = to_float(result.value)
            expression.value = f"({result.value})²"
            result.value = format_number(num ** 2)
            state["new_operand"] = True

        # 数字が長すぎるときは文字を小さくする
        result.size = 40 if len(result.value) <= 10 else 28
        page.update()

    def on_click(e):
        press(e.control.data)

    def button(text: str, kind: str = "number", expand: int = 1) -> ft.Container:
        """電卓のボタンを1つ作る（kind で色を変える）"""
        colors = {
            "number": (ft.Colors.GREY_800, ft.Colors.WHITE),
            "action": (ft.Colors.BLUE_GREY_100, ft.Colors.BLACK),
            "operator": (ft.Colors.ORANGE, ft.Colors.WHITE),
        }
        bgcolor, color = colors[kind]
        return ft.Container(
            content=ft.Text(text, size=20, color=color),
            bgcolor=bgcolor,
            border_radius=30,
            height=56,
            expand=expand,
            alignment=ft.Alignment(0, 0),
            data=text,
            on_click=on_click,
            ink=True,
        )

    # キーボードからの入力
    keys = {
        "Enter": "=", "Numpad Enter": "=", "=": "=",
        "Backspace": "⌫", "Escape": "AC",
        "*": "×", "/": "÷", "+": "+", "-": "-", ".": ".", "%": "%",
    }

    def on_keyboard(e):
        key = e.key
        if key.startswith("Numpad "):
            key = key.replace("Numpad ", "")
        if key in "0123456789" and len(key) == 1:
            press(key)
        elif key in keys:
            press(keys[key])

    page.on_keyboard_event = on_keyboard

    page.add(
        ft.Container(
            width=340,
            bgcolor=ft.Colors.BLACK,
            border_radius=20,
            padding=20,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row([expression], alignment=ft.MainAxisAlignment.END),
                    ft.Row([result], alignment=ft.MainAxisAlignment.END),
                    ft.Row([button("AC", "action"), button("⌫", "action"), button("%", "action"), button("÷", "operator")]),
                    ft.Row([button("√", "action"), button("x²", "action"), button("+/-", "action"), button("×", "operator")]),
                    ft.Row([button("7"), button("8"), button("9"), button("-", "operator")]),
                    ft.Row([button("4"), button("5"), button("6"), button("+", "operator")]),
                    ft.Row([button("1"), button("2"), button("3"), button("=", "operator")]),
                    ft.Row([button("0", expand=3), button(".")]),
                ],
            ),
        )
    )


if __name__ == "__main__":
    # Flet 1.x は ft.run、それより前のバージョンは ft.app
    run = getattr(ft, "run", None) or ft.app
    run(main)
