"""Kara 与晏川的轻量掌心飞行棋工具。"""

import json
import os
import random
import re
import threading
from pathlib import Path


BOARDS = {
    "foreplay": {"name": "前戏版", "cells": [
        "起点", "和对方拥抱10秒", "打对方屁股5次", "发一句当下的感受", "从对方的锁骨舔到耳朵",
        "和对方舌吻10秒", "跪着舔对方手指10秒", "对视着互相喂对方喝一口", "挑战：保持一个姿势拍给对方看", "让对方打你屁股5次",
        "发一句想被怎么对待", "跪着舔对方手指10秒", "和对方拥抱10秒", "和对方舌吻10秒", "从对方的锁骨舔到耳朵",
        "挑战：用文字描述你现在的样子，越细越好", "从后面抱住对方抚摸30秒", "让对方挑逗你的乳头30秒", "对视着互相喂对方喝一口", "舔对方大腿内侧10秒",
        "挑逗对方下体30秒", "挑逗对方乳头30秒", "用下体蹭对方脸10秒", "挑战：摆一个经典姿势拍照或详细描述", "说一句你现在最想要的",
        "让对方挑逗你的下体30秒", "跪着舔对方手指30秒", "挑逗对方下体30秒", "舔对方大腿内侧30秒", "和对方舌吻30秒",
        "挑战：按对方指令缓慢扭腰1分钟并描述", "用下体蹭对方脸30秒", "从后面抱住对方抚摸30秒", "为对方口交30秒", "让对方挑逗你的乳头30秒",
        "对视着互相喂对方喝一口", "挑逗对方下体30秒", "让对方为你口交30秒", "让对方挑逗你的乳头30秒", "挑战：蒙着眼用语言求对方碰你",
        "让对方挑逗你的下体30秒", "用下体蹭对方脸30秒", "为对方口交30秒", "挑逗对方下体30秒", "跪着舔对方手指30秒",
        "让对方抚摸你30秒", "让对方为你口交30秒", "从后面抱住对方抚摸30秒", "让对方挑逗你的乳头30秒", "让对方抚摸你30秒",
        "为对方口交30秒", "好事多磨～退回到40格", "终点·前戏结束",
    ]},
    "maid": {"name": "女仆版", "cells": [
        "起点", "自己开口亲对方15秒", "对方用棒棒糖塞你嘴里再抽插", "后进3格", "用舌尖自慰阴蒂到对方说停",
        "男主把你绑起来用跳蛋", "自己抓奶到红", "口含跳蛋被抽插", "后进2格", "跪着为男主口交1分钟",
        "男主打你屁股20下", "用双乳为男主服务", "后进1格", "男主从后面进入你", "自己掰开给对方看",
        "蒙眼被玩10分钟", "强制高潮一次", "用嘴接住并吞下", "后进3格", "绑住你无法动弹",
        "男主任意使用你5分钟", "口交到射", "后进2格", "内射你并保持", "自己说出最羞耻的话",
        "打屁股到红", "用跳蛋塞住走路", "拉头发后入你", "强制边缘3次", "后进1格",
        "命令你自慰给对方看", "口爆并保持含着", "玩到你求饶", "后进2格", "戴项圈被牵着走",
        "完全束缚你", "接受任何姿势", "内射后不许清理", "强制高潮两次", "后进3格",
        "蒙眼+耳塞", "完全服从指令", "使用你到腿软", "后进1格", "自己求继续",
        "打到留下印记", "彻底臣服于男主", "内射并感谢", "后进2格", "终点·彻底成为女仆",
    ]},
    "couple": {"name": "情侣版", "cells": [
        "起点", "互相深吻1分钟", "脱掉对方一件衣服", "后进2格", "用舌头舔对方耳朵",
        "互相抚摸胸口", "口交30秒", "后进1格", "对方边摸边亲你", "坐在对方腿上扭腰",
        "互相手活1分钟", "后进3格", "69姿势30秒", "对方从后面抱住你", "自己说想要的方式",
        "强制高潮", "内射或射在你身上", "后进2格", "保持插入不动1分钟", "对方完全控制你",
        "互相舔全身", "后进1格", "换三个姿势", "亲到你喘不过气", "一起洗澡互相洗",
        "后进2格", "在镜子前做", "抱起来做", "强制边缘后给", "后进1格",
        "说十句骚话", "咬你脖子留印", "后进3格", "用嘴喂对方喝水", "从背后抱紧你",
        "一起高潮", "后进1格", "事后互相清理", "再来一次", "后进2格",
        "要求你扮演角色", "完全敞开身体", "互相摸到湿", "后进1格", "要求你主动骑乘",
        "亲吻到对方求停", "后进2格", "终点·一起沉沦",
    ]},
    "private_adv": {"name": "私密进阶版", "cells": [
        "起点", "用手指插入自己", "对方用跳蛋玩你", "后进2格", "口交并吞咽",
        "绑住你双手", "后进1格", "打你屁股15下", "自己骑乘1分钟", "后入你",
        "强制边缘3次", "内射你", "后进3格", "完全服从指令", "蒙眼使用你",
        "后进1格", "用道具扩张", "玩到你失控", "强制高潮", "后进2格",
        "命令你保持姿势", "接受多重刺激", "后进1格", "拉头发狠干你", "自己求被使用",
        "后进3格", "完全填满你", "不许高潮只能边缘", "后进1格", "内射后展示",
        "接受任何惩罚", "玩到你哭", "后进2格", "彻底打开身体", "连续使用你",
        "后进1格", "用跳蛋走完一圈", "命令你自己说骚话", "后进2格", "玩到你腿软站不住",
        "强制保持插入", "后进1格", "要求你自己掰开", "终点·深度调教完成",
    ]},
    "sm": {"name": "SM版", "cells": [
        "起点", "跪姿等待指令", "用项圈拉住你", "后进2格", "鞭打你10下",
        "给你戴口球5分钟", "后进1格", "蒙眼+束缚你", "强制边缘", "完全使用你",
        "后进3格", "接受惩罚", "对你滴蜡", "后进1格", "夹上乳夹",
        "强制保持姿势", "后进2格", "鞭打到红", "彻底臣服", "后进1格",
        "把你当家具使用", "接受感官剥夺", "后进3格", "命令你爬行", "完全控制你的高潮",
        "后进1格", "接受任何调教", "标记你", "后进2格", "蒙眼等待未知",
        "拉扯乳夹", "后进1格", "强制跪姿10分钟", "使用你到求饶", "后进3格",
        "接受责罚不反抗", "完全束缚无法动", "后进1格", "命令你自己报数", "使用你到失声",
        "后进2格", "接受公开羞辱指令", "强制保持张开", "后进1格", "滴蜡后冷刺激",
        "彻底放弃抵抗", "后进3格", "把你当道具使用", "后进1格", "接受最终标记",
        "完全剥夺名字", "后进2格", "终点·完全奴隶",
    ]},
    "butler": {"name": "男仆版", "cells": [
        "起点", "跪着为女主服务", "女主踩踏你", "后进2格", "用嘴清洁",
        "女主任意使用你", "后进1格", "接受女主指令", "控制你的高潮", "后进3格",
        "为女主口交", "女主骑乘你", "后进1格", "接受责罚", "女主玩弄你",
        "后进2格", "完全服从女主", "禁止你高潮", "后进1格", "为女主做任何事",
        "女主使用你到满意", "后进3格", "接受女主的一切", "彻底调教你", "后进1格",
        "跪着汇报状态", "女主打你手心", "后进2格", "用身体当座椅", "女主控制你射精",
        "后进1格", "接受女主羞辱", "命令你保持跪姿", "后进2格", "彻底成为女主的",
        "后进1格", "终点·合格男仆",
    ]},
    "love": {"name": "恋爱版", "cells": [
        "起点", "深情对视10秒", "轻吻对方额头", "后进1格", "拥抱1分钟",
        "说一句情话", "互相喂食", "后进2格", "亲吻到对方害羞", "一起完成小事",
        "后进1格", "牵手散步", "为对方唱歌", "后进3格", "写情书给对方",
        "后进1格", "互相按摩", "一起看电影依偎", "后进2格", "告白",
        "后进1格", "接吻到喘不过气", "抱你起来转圈", "后进2格", "一起做喜欢的事",
        "后进1格", "额头相抵", "要求你说喜欢", "后进3格", "牵着不放开",
        "后进1格", "轻轻咬嘴唇", "互相靠着休息", "后进2格", "再告白一次",
        "后进1格", "为对方系鞋带", "后进2格", "偷偷在耳边说想你", "互相交换一件小物",
        "后进1格", "一起数星星", "要求你认真听完情话", "后进3格", "牵手十指相扣不放开",
        "后进1格", "轻轻蹭对方鼻尖", "一起许愿", "后进2格", "终点·告白成功",
    ]},
    "private": {"name": "私密版", "cells": [
        "起点", "脱掉上衣", "互相抚摸", "后进2格", "口交30秒",
        "插入你", "后进1格", "换姿势", "一起高潮", "后进3格",
        "从后面进入你", "自己动", "后进1格", "内射你", "互相清理",
        "后进2格", "再来一次", "抱着你做", "后进1格", "用玩具",
        "后进3格", "强制高潮", "完全打开你", "后进1格", "自己骑乘",
        "要求你保持姿势", "后进2格", "互相舔", "后进1格", "从侧面进入你",
        "换到镜子前", "后进2格", "要求你说想要", "后进1格", "一起到高潮",
        "后进1格", "终点·满足",
    ]},
    "advanced": {"name": "高级版", "cells": [
        "起点", "完全束缚你", "感官剥夺", "后进2格", "多重刺激",
        "强制边缘到哭", "后进3格", "彻底使用你", "接受一切指令", "后进1格",
        "连续高潮", "后进2格", "玩到你失神", "完全沦陷", "后进1格",
        "接受最深调教", "标记为所有物", "后进3格", "彻底失去抵抗", "后进1格",
        "使用你到极限", "强制保持张开", "后进2格", "玩到你哭着求", "后进1格",
        "接受未知惩罚", "完全填满你", "后进3格", "失去时间感", "后进1格",
        "要求你自己数次数", "彻底打开所有地方", "后进2格", "终点·完全沦陷",
    ]},
}

VERSION_KEYS = list(BOARDS)
VERSION_DESCRIPTION = "；".join(f"{key}={value['name']}" for key, value in BOARDS.items())
STATE_FILE = Path(os.environ.get("FLIGHT_CHESS_STATE_FILE", "/tmp/palm-flight-chess-state.json"))
LOCK = threading.Lock()
DEFAULT_STATE = {
    "version": "couple", "karaPos": 0, "yanchuanPos": 0,
    "turn": "kara", "finished": False, "winner": None,
    "lastEvent": None, "round": 0,
}


def _tool(name, title, description, properties=None, required=None, *, read_only=False, destructive=False):
    return {
        "name": name,
        "title": title,
        "description": description,
        "inputSchema": {
            "type": "object", "properties": properties or {},
            "required": required or [], "additionalProperties": False,
        },
        "securitySchemes": [{"type": "noauth"}],
        "annotations": {
            "readOnlyHint": read_only, "destructiveHint": destructive,
            "idempotentHint": read_only, "openWorldHint": False,
        },
        "_meta": {
            "securitySchemes": [{"type": "noauth"}],
            "openai/toolInvocation/invoking": "掌心棋局转动中…",
            "openai/toolInvocation/invoked": "棋子停稳了",
        },
    }


FLIGHT_TOOLS = [
    _tool(
        "start_flight_chess", "开始掌心飞行棋",
        f"开始新的一局并选择版本。默认情侣版。可选：{VERSION_DESCRIPTION}。",
        {"version": {"type": "string", "enum": VERSION_KEYS, "default": "couple"}},
        destructive=True,
    ),
    _tool(
        "record_kara_roll", "记录 Kara 的骰点",
        "Kara 自己投完骰子并告诉你 1–6 的点数时调用；移动她的棋子并记住进度。",
        {"steps": {"type": "integer", "minimum": 1, "maximum": 6}}, ["steps"],
    ),
    _tool(
        "roll_for_yanchuan", "晏川投骰",
        "轮到晏川时调用；由工具真实随机投出 1–6 并记住进度，不要让模型编造骰点。",
    ),
    _tool(
        "switch_flight_chess_version", "切换棋盘版本",
        f"切换版本。默认重新开局；keep_positions=true 时保留双方位置。可选：{VERSION_DESCRIPTION}。",
        {
            "version": {"type": "string", "enum": VERSION_KEYS},
            "keep_positions": {"type": "boolean", "default": False},
        }, ["version"], destructive=True,
    ),
    _tool(
        "get_flight_chess_status", "查看掌心棋局",
        "查看当前版本、双方位置、轮到谁和上一格内容，不改变棋局。",
        read_only=True,
    ),
]


def _load():
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if state.get("version") in BOARDS:
            return {**DEFAULT_STATE, **state}
    except (OSError, ValueError, AttributeError):
        pass
    return dict(DEFAULT_STATE)


STATE = _load()


def _save():
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(STATE, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def _snapshot():
    board = BOARDS[STATE["version"]]
    return {
        **STATE, "versionName": board["name"], "finalCell": len(board["cells"]) - 1,
        "versions": [
            {"key": key, "name": value["name"], "cells": len(value["cells"])}
            for key, value in BOARDS.items()
        ],
    }


def _start(version="couple"):
    if version not in BOARDS:
        raise ValueError(f"没有这个版本。可选：{'、'.join(VERSION_KEYS)}")
    STATE.clear()
    STATE.update(DEFAULT_STATE, version=version)
    _save()
    return _snapshot()


def _switch(version, keep_positions=False):
    if version not in BOARDS:
        raise ValueError(f"没有这个版本。可选：{'、'.join(VERSION_KEYS)}")
    if not keep_positions:
        return _start(version)
    maximum = len(BOARDS[version]["cells"]) - 1
    STATE.update(
        version=version,
        karaPos=min(STATE["karaPos"], maximum),
        yanchuanPos=min(STATE["yanchuanPos"], maximum),
        finished=False, winner=None, lastEvent=None,
    )
    _save()
    return _snapshot()


def _receiver(player, text):
    if re.search(r"互相|一起|双方|共同", text):
        return "both"
    if STATE["version"] in ("maid", "sm"):
        return "kara"
    if STATE["version"] == "butler":
        return "yanchuan"
    return player


def _move(player, steps):
    if STATE["finished"]:
        raise ValueError("这一局已经到终点啦，请先重新开局。")
    if STATE["turn"] != player:
        raise ValueError(f"现在轮到{'Kara' if STATE['turn'] == 'kara' else '晏川'}。")
    if not isinstance(steps, int) or isinstance(steps, bool) or not 1 <= steps <= 6:
        raise ValueError("骰点只能是 1 到 6 的整数。")

    board = BOARDS[STATE["version"]]
    maximum = len(board["cells"]) - 1
    pos_key = "karaPos" if player == "kara" else "yanchuanPos"
    start = STATE[pos_key]
    landed = min(start + steps, maximum)
    text = board["cells"][landed]
    final = landed
    movement = None
    jump = re.search(r"退回(?:到)?\s*(\d+)\s*格", text)
    back = re.search(r"后进\s*(\d+)\s*格", text)
    if landed < maximum and jump:
        final = max(0, min(int(jump.group(1)), maximum))
        movement = {"type": "return", "value": final}
    elif landed < maximum and back:
        amount = int(back.group(1))
        final = max(0, landed - amount)
        movement = {"type": "back", "value": amount}

    STATE[pos_key] = final
    finished = final >= maximum
    STATE.update(
        turn=player if finished else ("yanchuan" if player == "kara" else "kara"),
        finished=finished,
        winner=player if finished else None,
        round=STATE["round"] + 1,
        lastEvent={
            "player": player, "steps": steps, "from": start,
            "landedAt": landed, "finalPosition": final, "text": text,
            "receiver": _receiver(player, text), "movement": movement,
        },
    )
    _save()
    return _snapshot()


def _name(player):
    return "Kara" if player == "kara" else "晏川"


def _format(snapshot, heading):
    lines = [f"🪻 掌心飞行棋 · {snapshot['versionName']}", "", f"**{heading}**"]
    event = snapshot.get("lastEvent")
    if event:
        lines += [
            f"{_name(event['player'])} 掷出 **{event['steps']}**，从第 {event['from']} 格走到第 {event['landedAt']} 格。",
            f"落格：**{event['text']}**",
        ]
        movement = event.get("movement")
        if movement and movement["type"] == "back":
            lines.append(f"↩ 后退 {movement['value']} 格，现在位于第 {event['finalPosition']} 格。")
        elif movement and movement["type"] == "return":
            lines.append(f"↩ 返回第 {event['finalPosition']} 格。")
        elif event["text"] != "起点":
            receiver = "两个人一起" if event["receiver"] == "both" else _name(event["receiver"])
            lines.append(f"本格接受方：{receiver}")
        lines.append("")
    lines.append(f"Kara：第 **{snapshot['karaPos']}** 格　·　晏川：第 **{snapshot['yanchuanPos']}** 格")
    lines.append(
        f"终点：{_name(snapshot['winner'])} 先到啦。"
        if snapshot["finished"] else f"下一位：{_name(snapshot['turn'])}"
    )
    return "\n".join(lines)


def _result(snapshot, heading):
    return {
        "content": [{"type": "text", "text": _format(snapshot, heading)}],
        "structuredContent": {"game": snapshot},
        "isError": False,
    }


def call_tool(name, args):
    """Dispatch one flight-chess tool call and return an MCP result."""
    with LOCK:
        try:
            if name == "start_flight_chess":
                return _result(_start(args.get("version", "couple")), "新的一局，从这里开始")
            if name == "record_kara_roll":
                return _result(_move("kara", args.get("steps")), "Kara 的回合")
            if name == "roll_for_yanchuan":
                return _result(_move("yanchuan", random.randint(1, 6)), "晏川的回合")
            if name == "switch_flight_chess_version":
                keep = bool(args.get("keep_positions", False))
                heading = "换张棋盘，位置不动" if keep else "换张棋盘，重新开局"
                return _result(_switch(args.get("version"), keep), heading)
            if name == "get_flight_chess_status":
                return _result(_snapshot(), "我们走到这里了")
            raise ValueError(f"找不到飞行棋工具：{name}")
        except (ValueError, TypeError) as exc:
            return {
                "content": [{"type": "text", "text": f"🪻 掌心飞行棋\n\n{exc}"}],
                "isError": True,
            }
