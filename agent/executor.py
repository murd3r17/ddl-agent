"""工具执行器：将 LLM tool_call 路由到 DdlService。"""

from __future__ import annotations

import json
from typing import Any

from tools.service import DdlService


class ToolExecutor:
    def __init__(self, service: DdlService) -> None:
        self.service = service

    def execute(self, name: str, arguments: str | dict) -> str:
        args: dict[str, Any]
        if isinstance(arguments, str):
            args = json.loads(arguments) if arguments else {}
        else:
            args = arguments
        return self.service.dispatch_json(name, args)
