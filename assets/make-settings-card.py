# -*- coding: utf-8 -*-
"""Render a faithful illustration of the ai-fiction-writer plugin settings card.

Mirrors the layout/strings/styles from client.js (afw-card and children) using
DSH light-theme tokens. Output: assets/03-settings-card.png (2x scale).
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 900  # 2x of ~640px CSS card
BG = (255, 255, 255)
PAGE_BG = (245, 246, 248)
INK = (31, 35, 40)
SECONDARY = (107, 114, 128)
BORDER = (226, 229, 234)
BORDER_L2 = (209, 213, 219)
BRAND = (79, 110, 247)
ADV_BG = (250, 250, 251)

FONT_MEDIUM = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_LIGHT = "/System/Library/Fonts/STHeiti Light.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


DUMMY = ImageDraw.Draw(Image.new("RGB", (10, 10)))


CLOSING_PUNCT = "，。！？；：、”』」）》"


def wrap(text, fnt, max_width):
    lines, cur = [], ""
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            if DUMMY.textlength(cur + ch, font=fnt) <= max_width:
                cur += ch
            else:
                if ch in CLOSING_PUNCT:
                    lines.append(cur + ch)
                    cur = ""
                else:
                    if cur:
                        lines.append(cur)
                    cur = ch
        if cur:
            lines.append(cur)
    return lines


img = Image.new("RGB", (W, H), PAGE_BG)
d = ImageDraw.Draw(img)

# card
pad = 48
card_x0, card_y0 = pad, 40
card_w = W - 2 * pad
# panel background (rounded)
d.rounded_rectangle([card_x0, card_y0, card_x0 + card_w, H - 40], radius=24, fill=BG, outline=BORDER, width=2)

inner_x = card_x0 + 36
inner_w = card_w - 72
y = card_y0 + 32

f_title = font(FONT_MEDIUM, 30)
f_desc = font(FONT_LIGHT, 25)
f_label = font(FONT_MEDIUM, 27)
f_hint = font(FONT_LIGHT, 22)
f_foot = font(FONT_LIGHT, 22)

# head
d.text((inner_x, y), "角色合演（实验）", font=f_title, fill=INK)
y += 44
for line in wrap("写正文前，让在场关键角色各自由子智能体先演一遍，再由导演统稿。关闭时，不进入角色合演流程，不会创建角色子智能体。", f_desc, inner_w):
    d.text((inner_x, y), line, font=f_desc, fill=SECONDARY)
    y += 36
y += 18

# row helper


def switch(draw, x, y, on):
    w, h = 44, 26
    bg = BRAND if on else BORDER_L2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=bg)
    knob_x = x + (w - 20 - 4) if on else x + 4
    draw.ellipse([knob_x, y + 3, knob_x + 20, y + 23], fill=BG)


def row(draw, y, label, hint, control):
    d.text((inner_x, y), label, font=f_label, fill=INK)
    if hint:
        d.text((inner_x, y + 36), hint, font=f_hint, fill=SECONDARY)
    control(draw, inner_x + inner_w, y)
    return y + (100 if hint else 64)


# master row (on)
def ctrl_master(draw, right_x, yy):
    switch(draw, right_x - 44, yy + 2, True)


y = row(d, y, "启用角色合演", "总开关。开启后，新书和未单独设置的书默认使用；可在书里关闭。", ctrl_master)
y += 6

# advanced box
adv_top = y
adv_h = 340
d.rounded_rectangle([inner_x, adv_top, inner_x + inner_w, adv_top + adv_h], radius=14, fill=ADV_BG, outline=BORDER, width=2)
ay = adv_top + 22
ai = inner_x + 22

def ctrl_ask(draw, right_x, yy):
    switch(draw, right_x - 44, yy + 2, False)

# ask
d.text((ai, ay), "每章开始前先询问", font=f_label, fill=INK)
d.text((ai, ay + 36), "开启后，每章第一次使用角色合演前先问你一次。", font=f_hint, fill=SECONDARY)
switch(d, inner_x + inner_w - 22 - 44, ay + 2, False)
ay += 100

# max actors input
d.text((ai, ay), "每场最多角色数", font=f_label, fill=INK)
d.text((ai, ay + 36), "可自行填写；每多一个角色就多一个子智能体调用。", font=f_hint, fill=SECONDARY)
# input box
inp_w, inp_h = 84, 40
ix = inner_x + inner_w - 22 - inp_w
d.rounded_rectangle([ix, ay, ix + inp_w, ay + inp_h], radius=10, fill=BG, outline=BORDER, width=2)
num = "4"
nw = DUMMY.textlength(num, font=font(FONT_MEDIUM, 26))
d.text((ix + (inp_w - nw) / 2, ay + 5), num, font=font(FONT_MEDIUM, 26), fill=INK)
ay += 104

# key scenes
d.text((ai, ay), "只在关键场景使用", font=f_label, fill=INK)
d.text((ai, ay + 36), "群像、冲突、对话；关闭后各章场景都可使用。", font=f_hint, fill=SECONDARY)
switch(d, inner_x + inner_w - 22 - 44, ay + 2, True)
ay += 92

y = adv_top + adv_h + 20

# foot hint
for line in wrap("在 .novel/config.yaml 里设 character_ensemble: false，可单独关闭这本书。", f_foot, inner_w):
    d.text((inner_x, y), line, font=f_foot, fill=SECONDARY)
    y += 32

# caption at bottom
f_cap = font(FONT_LIGHT, 20)
cap = "示意图 · 与插件页「角色合演（实验）」设置卡一致"
cw = DUMMY.textlength(cap, font=f_cap)
d.text(((W - cw) / 2, H - 84), cap, font=f_cap, fill=(150, 156, 166))

img.save("/Users/linlanxi/Documents/deepseek-harness/default-workspace/ai-fiction-writer/assets/03-settings-card.png")
print("saved settings card")
