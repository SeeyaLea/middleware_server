# -*- coding:utf-8 -*-
"""
author: WuZhengJin
date: 2025/12/09
生成图形验证码
"""

import base64
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# 小写字母，去除可能会造成干扰的i，l，o，z

_letter_cases = "abcdefghjkmnpqrstuvwxy"
# 大写字母
_upper_cases = _letter_cases.upper()
# 数字
_numbers = "".join(map(str, range(3, 10)))
init_chars = "".join((_letter_cases, _upper_cases, _numbers))


def create_validate_code(
    size=(91, 47),
    chars=init_chars,
    img_type="GIF",
    mode="RGB",
    bg_color=(255, 255, 255),  # 白色背景
    font_size=22,
    font_type="static/fonts/DejaVuSans-ExtraLight.ttf",
    length=4,
    draw_lines=True,
    n_line=(2, 4),
    draw_points=True,
    point_chance=2,
):
    """
    @todo: 生成验证码图片
    @param size: 图片的大小，格式（宽，高），默认为(91, 47)
    @param chars: 允许的字符集合，格式字符串
    @param img_type: 图片保存的格式，默认为GIF，可选的为GIF，JPEG，TIFF，PNG
    @param mode: 图片模式，默认为RGB
    @param bg_color: 背景颜色，默认为白色
    @param font_size: 验证码字体大小
    @param font_type: 验证码字体，默认为 ae_AlArabiya.ttf
    @param length: 验证码字符个数
    @param draw_lines: 是否划干扰线
    @param n_lines: 干扰线的条数范围，格式元组，默认为(1, 2)，只有draw_lines为True时有效
    @param draw_points: 是否画干扰点
    @param point_chance: 干扰点出现的概率，大小范围[0, 100]
    @return: [0]: PIL Image实例
    @return: [1]: 验证码图片中的字符串
    """
    # 宽和高
    width, height = size
    # 创建图形
    img = Image.new(mode, size, bg_color)
    # 创建画笔
    draw = ImageDraw.Draw(img)

    def get_chars():
        """生成指定长度的字符串，返回列表格式"""
        return random.sample(chars, length)

    def create_line():
        """绘制干扰线条"""
        # 干扰线条数
        line_num = random.randint(*n_line)
        for i in range(line_num):
            # 起始点
            begin = (random.randint(0, size[0]), random.randint(0, size[1]))
            # 结束点
            end = (random.randint(0, size[0]), random.randint(0, size[1]))
            # 干扰线使用随机颜色
            line_color = (
                random.randint(0, 255),
                random.randint(0, 255),
                random.randint(0, 255),
            )
            draw.line([begin, end], fill=line_color)

    def create_points():
        """绘制干扰点"""
        # 大小限制在[0, 100]
        chance = min(100, max(0, int(point_chance)))
        for w in range(width):
            for h in range(height):
                tmp = random.randint(0, 100)
                if tmp > 100 - chance:
                    # 干扰点使用随机颜色
                    point_color = (
                        random.randint(0, 255),
                        random.randint(0, 255),
                        random.randint(0, 255),
                    )
                    draw.point((w, h), fill=point_color)

    def create_strs():
        """绘制验证码字符"""
        c_chars = get_chars()
        # 每个字符前后以空格隔开
        strs = " %s " % " ".join(c_chars)
        font = ImageFont.truetype(font_type, font_size)
        bbox = font.getbbox(strs)  # 返回 (x_min, y_min, x_max, y_max)
        font_width = bbox[2] - bbox[0]  # 计算宽度
        font_height = bbox[3] - bbox[1]  # 计算高度

        # 为每个字符设置随机颜色
        x_pos = (width - font_width) / 3 + 10
        for char in c_chars:
            # 随机生成颜色
            char_color = (
                random.randint(0, 200),
                random.randint(0, 200),
                random.randint(0, 200),
            )
            # 绘制单个字符
            draw.text(
                (x_pos, (height - font_height) / 3), char, font=font, fill=char_color
            )
            # 移动x位置到下一个字符
            char_bbox = font.getbbox(char)
            char_width = char_bbox[2] - char_bbox[0]
            x_pos += char_width + 3  # 3是字符间距

        return "".join(c_chars)

    if draw_lines:
        create_line()
    if draw_points:
        create_points()
    strs = create_strs()
    # 图形扭曲参数
    params = [
        1 - float(random.randint(1, 2)) / 100,
        0,
        0,
        0,
        1 - float(random.randint(1, 10)) / 100,
        float(random.randint(1, 2)) / 500,
        0.001,
        float(random.randint(1, 2)) / 500,
    ]
    # 创建扭曲
    # img = img.transform(size, Transform.PERSPECTIVE, params)
    # 滤镜，边界加强（阈值更大）
    img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
    from io import BytesIO

    buffered = BytesIO()
    img.save(buffered, format="png")
    img_str = base64.b64encode(buffered.getvalue())

    return img_str, strs
