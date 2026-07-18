from __future__ import annotations

import asyncio
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


SCENARIO_META = [
    ("smurfing", "结构化拆分网络", "Smurfing Ring", "14 个账户在 11 周内将小额现金汇聚至主账户", "Fourteen accounts aggregate small cash deposits into one master account over eleven weeks"),
    ("funnel", "漏斗账户与快进快出", "Funnel + Pass-through", "多地入金后 20 分钟内从单一账户转出", "Multi-location deposits exit a single account within twenty minutes"),
    ("circular", "环形交易", "Circular Transactions", "空壳公司之间循环转账伪装营业收入", "Shell companies circulate funds to disguise business revenue"),
    ("dormant_crossborder", "休眠账户激活与跨境转移", "Dormant Account + Cross-border", "休眠 18 个月的账户突然收款并跨境转出", "An account dormant for eighteen months receives funds and rapidly transfers them abroad"),
    ("tbml", "贸易洗钱", "Trade-Based Money Laundering", "发票价格与同类商品基准严重偏离", "Invoice prices materially diverge from comparable-goods benchmarks"),
    ("false_positive", "正常客户误报自动清除", "Benign False Positive", "AI 识别季节性经营模式并自动清除误报", "AI recognizes a seasonal business pattern and clears the false positive"),
]

AGENT_ACTIONS = [
    ("A0", "接收交易并创建案件", "Received transaction and opened case"),
    ("A1", "完成 ISO 20022 报文标准化", "Normalized the ISO 20022 payment message"),
    ("A2", "构建客户 360° 画像并更新 pKYC", "Built the customer 360° profile and updated pKYC"),
    ("A3", "完成制裁、PEP 与负面新闻筛查", "Completed sanctions, PEP and adverse-media screening"),
    ("A4", "命中速度、频次与地域组合规则", "Matched combined velocity, frequency and geography rules"),
    ("A5", "聚合交易图谱并识别控制关系", "Aggregated the transaction graph and identified control relationships"),
    ("A6", "计算异常风险分与特征贡献", "Calculated anomaly risk and feature contributions"),
    ("A7", "完成实体消歧与证据包", "Completed entity resolution and evidence package"),
    ("A8", "生成中英双语 SAR 草稿", "Generated bilingual SAR draft"),
    ("A9", "逐项核验事实与监管格式", "Validated every fact and regulatory format"),
    ("A10", "打包进入人工复核队列", "Packaged the case for human review"),
    ("HUMAN", "银行合规官完成四眼原则终裁", "Bank compliance officers completed four-eyes final review"),
]

OFFSETS = [0, 2, 5, 8, 11, 15, 19, 23, 27, 30, 33, 35]


def _events(scenario_id: str) -> list[dict]:
    meta = next(item for item in SCENARIO_META if item[0] == scenario_id)
    benign = scenario_id == "false_positive"
    risk_path = [12, 18, 23, 21, 46, 68, 84, 88, 91, 94, 95, 95]
    if benign:
        risk_path = [14, 19, 26, 22, 37, 41, 28, 21, 16, 12, 9, 8]
    states = ["NEW", "NEW", "ENRICHED", "ENRICHED", "SCORED", "SCORED", "SCORED", "INVESTIGATED", "DRAFTED", "QA_PASSED", "HUMAN_REVIEW", "CLOSED" if benign else "FILED"]
    events = []
    for idx, ((agent, action_zh, action_en), offset) in enumerate(zip(AGENT_ACTIONS, OFFSETS)):
        graph = []
        if idx >= 5:
            graph = [{"id": f"N-{node:02d}", "type": "account" if node < 15 else "device", "lit": True} for node in range(1, min(18, 2 + (idx - 4) * 3))]
        narration_zh = action_zh
        narration_en = action_en
        if idx == 5 and scenario_id == "smurfing":
            narration_zh = "图网络 Agent 发现 14 个账户共享 2 个设备指纹，聚合为同一控制人。"
            narration_en = "Graph Agent detected 14 accounts sharing two device fingerprints and consolidated them to one controller."
        elif idx == 11:
            narration_zh = "合规官确认归档，AI 未替代最终监管责任。" if benign else "两名合规官完成复核并批准生成最终 SAR。"
            narration_en = "Compliance officers confirmed closure; AI did not replace final accountability." if benign else "Two compliance officers completed review and approved the final SAR."
        events.append({
            "event_id": f"{scenario_id}-{idx:02d}", "offset_seconds": offset, "stage": idx,
            "agent_id": agent, "action": {"zh-CN": action_zh, "en-US": action_en},
            "input_summary": {"zh-CN": meta[3] if idx == 0 else f"阶段 {idx} 的结构化证据", "en-US": meta[4] if idx == 0 else f"Structured evidence for stage {idx}"},
            "output_summary": {"zh-CN": f"风险分更新为 {risk_path[idx]}，状态 {states[idx]}", "en-US": f"Risk updated to {risk_path[idx]}, status {states[idx]}"},
            "narration": {"zh-CN": narration_zh, "en-US": narration_en},
            "risk_score": risk_path[idx], "case_status": states[idx], "graph_nodes": graph,
            "confidence": round(0.81 + min(idx, 10) * 0.015, 3),
            "escalation": {"triggered": idx == 7 and scenario_id in ("tbml", "dormant_crossborder"), "path": ["A7", "deepseek-v3", "human"] if idx == 7 else []},
        })
    return events


SCRIPTS = {meta[0]: _events(meta[0]) for meta in SCENARIO_META}


class DemoEngine:
    def __init__(self) -> None:
        self.sessions: dict[str, dict[str, Any]] = {}
        self.subscribers: set[WebSocket] = set()
        self.tasks: dict[str, asyncio.Task] = {}

    def scenarios(self) -> list[dict]:
        result = []
        for scenario_id, zh, en, desc_zh, desc_en in SCENARIO_META:
            result.append({"id": scenario_id, "name": {"zh-CN": zh, "en-US": en}, "description": {"zh-CN": desc_zh, "en-US": desc_en}, "duration_seconds": 35, "event_count": len(SCRIPTS[scenario_id]), "default": scenario_id == "smurfing"})
        return result

    async def broadcast(self, message: dict) -> None:
        dead = []
        for ws in list(self.subscribers):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.subscribers.discard(ws)

    async def start(self, scenario: str, speed: int, loop: bool) -> dict:
        if scenario not in SCRIPTS:
            raise ValueError("scenario_not_found")
        if speed not in (1, 2, 3, 5, 10):
            raise ValueError("invalid_speed")
        session_id = f"DEMO-{uuid.uuid4().hex[:8].upper()}"
        session = {"session_id": session_id, "scenario": scenario, "speed": speed, "loop": loop, "state": "playing", "index": -1, "started_at": datetime.now(timezone.utc).isoformat(), "current_event": None}
        self.sessions[session_id] = session
        task = asyncio.create_task(self._run(session_id))
        self.tasks[session_id] = task
        await self.broadcast({"type": "demo_started", "session": deepcopy(session)})
        return deepcopy(session)

    async def _interruptible_wait(self, session: dict, seconds: float) -> bool:
        remaining = seconds
        while remaining > 0:
            if session["state"] == "stopped":
                return False
            if session["state"] == "paused":
                await asyncio.sleep(0.05)
                continue
            tick = min(0.05, remaining)
            await asyncio.sleep(tick)
            remaining -= tick * session["speed"]
        return True

    async def _emit_index(self, session: dict, index: int) -> None:
        event = deepcopy(SCRIPTS[session["scenario"]][index])
        session["index"] = index
        session["current_event"] = event
        await self.broadcast({"type": "demo_event", "session_id": session["session_id"], "scenario": session["scenario"], "speed": session["speed"], "index": index, "event": event})

    async def _run(self, session_id: str) -> None:
        session = self.sessions[session_id]
        events = SCRIPTS[session["scenario"]]
        while session["state"] != "stopped":
            next_index = session["index"] + 1
            if next_index >= len(events):
                if session["loop"]:
                    session["index"] = -1
                    session["current_event"] = None
                    await self.broadcast({"type": "demo_loop", "session_id": session_id})
                    continue
                session["state"] = "completed"
                await self.broadcast({"type": "demo_completed", "session": deepcopy(session)})
                return
            previous_offset = events[session["index"]]["offset_seconds"] if session["index"] >= 0 else 0
            delay = max(0, events[next_index]["offset_seconds"] - previous_offset)
            if not await self._interruptible_wait(session, delay):
                return
            if session["state"] == "playing":
                await self._emit_index(session, next_index)

    async def control(self, action: str, session_id: str | None = None, stage: int | None = None) -> dict:
        if not session_id:
            active = [s for s in self.sessions.values() if s["state"] in ("playing", "paused")]
            if not active:
                raise LookupError("demo_session_not_found")
            session = active[-1]
        else:
            session = self.sessions.get(session_id)
            if not session:
                raise LookupError("demo_session_not_found")
        if action == "pause":
            session["state"] = "paused"
        elif action == "resume":
            session["state"] = "playing"
        elif action == "stop":
            session["state"] = "stopped"
        elif action == "step":
            session["state"] = "paused"
            next_index = min(session["index"] + 1, len(SCRIPTS[session["scenario"]]) - 1)
            await self._emit_index(session, next_index)
        elif action == "jump":
            if stage is None or stage < 0 or stage >= len(SCRIPTS[session["scenario"]]):
                raise ValueError("invalid_stage")
            session["state"] = "paused"
            await self._emit_index(session, stage)
        else:
            raise ValueError("invalid_action")
        await self.broadcast({"type": "demo_control", "action": action, "session": deepcopy(session)})
        return deepcopy(session)

    def snapshot(self, session_id: str | None = None) -> dict:
        if session_id and session_id in self.sessions:
            return deepcopy(self.sessions[session_id])
        if not self.sessions:
            return {"state": "idle"}
        return deepcopy(list(self.sessions.values())[-1])


engine = DemoEngine()
