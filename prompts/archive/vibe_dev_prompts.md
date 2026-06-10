# Vibe Coding 开发过程 Prompt 归档

实验二要求提交全部 prompts，本文档归档 Cursor 开发阶段使用的主要提示。

## 项目启动

```
在 lab2 下做作业 DDL 聚合 Agent：用户手动录入作业，本地 JSON 存储，
APScheduler 按时提醒，DeepSeek function calling + MCP，大学生场景。
```

## 架构改造

```
按计划改造：统一 DdlService、重启恢复提醒、CLI 多轮记忆、
MCP 双模式（function + mcp client）、delete_assignment、
export_weekly_briefing、win10toast、pytest、文档同步。
```

## System Prompt 打磨

```
你是 DDL Agent... 禁止编造作业、必须先调工具、
模糊日期转 ISO 并复述、支持多轮「刚才那条」、
启动恢复提醒、delete 前先 list。
```

## 问题排查

```
PowerShell activate ExecutionPolicy 报错 → 改用 .venv\Scripts\python.exe
Windows GBK emoji 报错 → PYTHONIOENCODING=utf-8，提醒文案用 [REMINDER]
```

## 报告撰写

```
写实验报告.md：姓名吴佳锴 学号2023212275，架构图 mermaid，
8 个工具，function calling + MCP 双模式，AI 反思含日期幻觉与重启恢复。
```
