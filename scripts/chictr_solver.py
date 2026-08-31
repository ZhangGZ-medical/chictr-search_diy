#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ChiCTR acw_sc__v2 挑战求解器（备用通道）
=========================================
用途：当 WebFetch 不可用或需要直连 ChiCTR API 时，
先获取挑战页提取 arg1，求解 acw_sc__v2 cookie，再带 cookie 请求。

注意（2026-08 实测）：
- 求解算法有效，可让本机直连通过 WAF（首页 200）
- 但 searchproj.html / showproj.html / hvshowproject.html 对本机 IP 仍返回 405（路径级拦截）
- 优先使用 WebFetch 通道（见 SKILL.md）

用法：
    python chictr_solver.py https://www.chictr.org.cn/searchproj.html
    环境变量 CHICTR_DEBUG=1 可打印详细信息
"""

import re
import sys
import time

import requests

SIGN = "3000176000856006061501533003690027800375"  # acw_sc__v2 固定密钥
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def hex_xor(s1: str, s2: str) -> str:
    """逐字节十六进制异或"""
    ret = ""
    for i in range(0, min(len(s1), len(s2)), 2):
        a1 = int(s1[i:i + 2], 16)
        a2 = int(s2[i:i + 2], 16)
        ret += "{:02x}".format(a1 ^ a2)
    return ret


def unsbox(s: str) -> str:
    """S-box 位置重排"""
    ls = [0xF, 0x23, 0x1D, 0x18, 0x21, 0x10, 0x1, 0x26, 0xA, 0x9, 0x13,
          0x1F, 0x28, 0x1B, 0x16, 0x17, 0x19, 0xD, 0x6, 0xB, 0x27, 0x12,
          0x14, 0x8, 0xE, 0x15, 0x20, 0x1A, 0x2, 0x1E, 0x7, 0x4, 0x11,
          0x5, 0x3, 0x1C, 0x22, 0x25, 0xC, 0x24]
    arr = [""] * len(ls)
    for i, t in enumerate(s):
        for j, value in enumerate(ls):
            if value == i + 1:
                arr[j] = t
    return "".join(arr)


def solve_acw_cookie(html: str) -> str | None:
    """从挑战页 HTML 提取 arg1 并计算 acw_sc__v2"""
    m = re.search(r"var arg1='([0-9A-Fa-f]+)'", html)
    if not m:
        return None
    arg1 = m.group(1)
    return hex_xor(unsbox(arg1), SIGN)


def get_with_solver(url: str, timeout: int = 20, max_retry: int = 3):
    """带 acw_sc__v2 求解的 GET（自动处理挑战）"""
    session = requests.Session()
    session.headers["User-Agent"] = UA
    session.headers["Accept-Language"] = "zh-CN,zh;q=0.9"

    for attempt in range(max_retry):
        resp = session.get(url, timeout=timeout)
        if "acw_sc__v2" not in resp.text[:2000]:
            return resp  # 未触发挑战

        cookie = solve_acw_cookie(resp.text)
        if not cookie:
            print(f"[warn] 无法从挑战页提取 arg1 (attempt {attempt + 1})",
                  file=sys.stderr)
            return resp

        session.cookies.set("acw_sc__v2", cookie, domain="chictr.org.cn")
        if os_environ_debug():
            print(f"[debug] acw_sc__v2={cookie}", file=sys.stderr)
        time.sleep(1)
    return session.get(url, timeout=timeout)


def os_environ_debug() -> bool:
    import os
    return os.environ.get("CHICTR_DEBUG") == "1"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python chictr_solver.py <url>")
        sys.exit(1)
    resp = get_with_solver(sys.argv[1])
    print(f"HTTP {resp.status_code} len={len(resp.text)}")
    print(resp.text[:500])
