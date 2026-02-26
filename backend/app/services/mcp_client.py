from __future__ import annotations

import asyncio
import json
import logging
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


_DIRECT_TOOL_BRIDGE_SCRIPT = r"""
import asyncio
import json
import sys

from src.mcp_server.tools.get_document_summary import GetDocumentSummaryTool
from src.mcp_server.tools.list_collections import ListCollectionsTool
from src.mcp_server.tools.query_knowledge_hub import QueryKnowledgeHubTool


async def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    tool_name = payload.get("tool_name")
    arguments = payload.get("arguments") or {}

    if tool_name == "query_knowledge_hub":
        tool = QueryKnowledgeHubTool()
        response = await tool.execute(
            query=str(arguments.get("query", "")),
            top_k=int(arguments.get("top_k", 5)),
            collection=arguments.get("collection"),
        )
        output = {
            "content": [{"type": "text", "text": response.content}],
            "structuredContent": {
                "citations": [c.to_dict() for c in response.citations],
                "metadata": response.metadata,
                "isEmpty": response.is_empty,
            },
            "isError": response.is_empty and "error" in response.metadata,
        }
    elif tool_name == "list_collections":
        tool = ListCollectionsTool()
        response = await tool.execute(
            include_stats=bool(arguments.get("include_stats", True)),
        )
        output = response.model_dump(by_alias=True, exclude_none=True)
    elif tool_name == "get_document_summary":
        tool = GetDocumentSummaryTool()
        response = await tool.execute(
            doc_id=str(arguments.get("doc_id", "")),
            collection=arguments.get("collection"),
        )
        output = response.model_dump(by_alias=True, exclude_none=True)
    else:
        output = {
            "content": [{"type": "text", "text": f"Unsupported tool: {tool_name}"}],
            "isError": True,
        }

    print(json.dumps(output, ensure_ascii=True))


asyncio.run(main())
"""


class MCPKnowledgeClient:
    """MCP client over stdio(JSON-RPC line protocol).

    This implementation uses an isolated subprocess per call for simplicity and
    reliability in MVP stage. It talks to MODULAR-RAG-MCP-SERVER over stdio.
    """

    def __init__(self) -> None:
        self.mode = os.getenv("MCP_SERVER_MODE", "stdio")
        self.timeout_seconds = float(os.getenv("MCP_TIMEOUT_SECONDS", "20"))
        self.default_collection = os.getenv("MCP_DEFAULT_COLLECTION", "medical_guidelines_zh")

        default_server_path = (
            Path(__file__).resolve().parents[4]
            / "MODULAR-RAG-MCP-SERVER"
            / "src"
            / "mcp_server"
            / "server.py"
        ).resolve()

        self.server_path = Path(
            os.getenv("MCP_SERVER_PATH", str(default_server_path))
        ).resolve()

        default_workdir = self.server_path.parents[2] if self.server_path.exists() else Path.cwd()
        self.server_workdir = Path(
            os.getenv("MCP_SERVER_WORKDIR", str(default_workdir))
        ).resolve()

        env_python_bin = os.getenv("MCP_PYTHON_BIN")
        mcp_venv_python = self.server_workdir / ".venv" / "Scripts" / "python.exe"
        candidates: list[str] = []
        if env_python_bin:
            candidates.append(env_python_bin)
        if mcp_venv_python.exists():
            candidates.append(str(mcp_venv_python))
        candidates.append(sys.executable)

        self.python_bin = sys.executable
        for candidate in candidates:
            if self._is_usable_python(candidate):
                self.python_bin = candidate
                break
        else:
            logger.warning(
                "No usable MCP python interpreter found from candidates=%s, fallback=%s",
                candidates,
                sys.executable,
            )

    @staticmethod
    def _is_usable_python(python_bin: str) -> bool:
        try:
            probe = subprocess.run(
                [python_bin, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except Exception:
            return False
        return probe.returncode == 0

    async def query_knowledge_hub(
        self,
        query: str,
        top_k: int = 5,
        collection: str | None = None,
    ) -> list[dict[str, str]]:
        arguments: dict[str, Any] = {"query": query, "top_k": top_k}
        effective_collection = collection or self.default_collection
        if effective_collection:
            arguments["collection"] = effective_collection

        attempt_args: list[dict[str, Any]] = [arguments]
        retry_query = self._prepare_retry_query(query)
        retry_top_k = max(top_k + 2, 8)
        if retry_query:
            retry_arguments: dict[str, Any] = {"query": retry_query, "top_k": retry_top_k}
            if effective_collection:
                retry_arguments["collection"] = effective_collection
            attempt_args.append(retry_arguments)

        for current_arguments in attempt_args:
            try:
                result = await self._invoke_tool("query_knowledge_hub", current_arguments)
            except Exception as exc:
                logger.warning("MCP query_knowledge_hub failed, fallback to empty. error=%s", exc)
                continue

            refs = self._extract_references_from_structured_content(result)
            if refs:
                return refs

            raw_text = self._extract_text_content(result)
            markdown_refs = self._extract_references_from_markdown(raw_text)
            if markdown_refs:
                return markdown_refs

            if raw_text:
                snippet = " ".join(raw_text.split())[:220]
                return [
                    {
                        "title": "MCP retrieval result",
                        "source": "mcp://query_knowledge_hub",
                        "snippet": snippet,
                    }
                ]

        return []

    @staticmethod
    def _prepare_retry_query(query: str) -> str | None:
        compact = " ".join(query.split())
        if not compact:
            return None
        punctuation = "，。！？；：、,.!?;:"
        cleaned = compact.translate(str.maketrans("", "", punctuation)).strip()
        if cleaned and cleaned != compact:
            return cleaned
        return None

    async def list_collections(self, include_stats: bool = True) -> str:
        result = await self._invoke_tool(
            "list_collections",
            {"include_stats": include_stats},
        )
        return self._extract_text_content(result)

    async def get_document_summary(self, doc_id: str, collection: str | None = None) -> str:
        arguments: dict[str, Any] = {"doc_id": doc_id}
        if collection:
            arguments["collection"] = collection

        result = await self._invoke_tool("get_document_summary", arguments)
        return self._extract_text_content(result)

    async def _invoke_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self.mode == "direct":
            return await asyncio.to_thread(self._invoke_tool_direct, tool_name, arguments)

        if self.mode != "stdio":
            raise RuntimeError(f"Unsupported MCP_SERVER_MODE: {self.mode}")

        try:
            return await asyncio.to_thread(self._invoke_tool_sync, tool_name, arguments)
        except Exception as stdio_exc:
            logger.warning(
                "MCP stdio call failed, trying direct tool fallback. tool=%s error=%s",
                tool_name,
                stdio_exc,
            )
            try:
                return await asyncio.to_thread(self._invoke_tool_direct, tool_name, arguments)
            except Exception as direct_exc:
                raise RuntimeError(
                    f"MCP tool call failed via stdio and direct fallback. "
                    f"stdio={stdio_exc}; direct={direct_exc}"
                ) from direct_exc

    def _invoke_tool_sync(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self.server_path.exists():
            raise FileNotFoundError(f"MCP server path does not exist: {self.server_path}")

        proc = subprocess.Popen(
            [self.python_bin, str(self.server_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(self.server_workdir),
        )

        request_batches = [
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "clientInfo": {"name": "medical-rag-agent", "version": "0.1.0"},
                        "capabilities": {},
                    },
                }
            ],
            [
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": arguments},
                },
            ],
        ]

        stderr_lines: list[str] = []
        try:
            lines, stderr_lines = self._send_and_receive(
                proc,
                request_batches=request_batches,
                expected_responses=2,
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

        tool_resp = self._find_response(lines, 2)
        if tool_resp is None:
            stderr_output = "\n".join(stderr_lines).strip()
            stderr_hint = f", stderr={stderr_output[:500]}" if stderr_output else ""
            raise RuntimeError(
                f"No tools/call response found. stdout_lines={lines}{stderr_hint}"
            )

        if "error" in tool_resp:
            raise RuntimeError(f"MCP error: {tool_resp['error']}")

        result = tool_resp.get("result")
        if not isinstance(result, dict):
            raise RuntimeError("Invalid MCP tools/call result payload")

        if result.get("isError"):
            raise RuntimeError(f"Tool execution failed: {result}")

        return result

    def _invoke_tool_direct(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        payload = {"tool_name": tool_name, "arguments": arguments}
        proc_env = os.environ.copy()
        proc_env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [self.python_bin, "-c", _DIRECT_TOOL_BRIDGE_SCRIPT],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(self.server_workdir),
            env=proc_env,
            timeout=self.timeout_seconds,
            check=False,
        )

        if proc.returncode != 0:
            stderr_output = (proc.stderr or "").strip()
            stdout_output = (proc.stdout or "").strip()
            hint = ""
            if "No module named 'mcp'" in stderr_output:
                hint = (
                    " Hint: install MCP repo dependencies in the selected interpreter "
                    "(e.g. run `pip install -e .` in MODULAR-RAG-MCP-SERVER)."
                )
            raise RuntimeError(
                f"Direct MCP bridge failed (exit={proc.returncode}). "
                f"stderr={stderr_output[:500]} stdout={stdout_output[:500]}{hint}"
            )

        parsed: dict[str, Any] | None = None
        for line in reversed((proc.stdout or "").splitlines()):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                parsed = data
                break

        if parsed is None:
            raise RuntimeError(
                f"Direct MCP bridge returned non-JSON stdout: {(proc.stdout or '').strip()[:500]}"
            )

        if parsed.get("isError"):
            raise RuntimeError(f"Direct MCP bridge tool execution failed: {parsed}")

        return parsed

    def _send_and_receive(
        self,
        proc: subprocess.Popen[str],
        request_batches: list[list[dict[str, Any]]],
        expected_responses: int,
    ) -> tuple[list[str], list[str]]:
        if proc.stdin is None or proc.stdout is None or proc.stderr is None:
            raise RuntimeError("MCP subprocess pipes not initialized")

        stream_queue: queue.Queue[tuple[str, str | None]] = queue.Queue()

        def _stdout_reader() -> None:
            for raw in proc.stdout:
                stripped = raw.strip()
                if stripped:
                    stream_queue.put(("stdout", stripped))
            stream_queue.put(("stdout", None))

        def _stderr_reader() -> None:
            for raw in proc.stderr:
                stripped = raw.strip()
                if stripped:
                    stream_queue.put(("stderr", stripped))
            stream_queue.put(("stderr", None))

        stdout_thread = threading.Thread(target=_stdout_reader, daemon=True)
        stderr_thread = threading.Thread(target=_stderr_reader, daemon=True)
        stdout_thread.start()
        stderr_thread.start()

        lines: list[str] = []
        stderr_lines: list[str] = []
        response_count = 0
        deadline = time.monotonic() + self.timeout_seconds
        stdout_closed = False
        stderr_closed = False

        def _drain_until(target_responses: int) -> None:
            nonlocal response_count, stdout_closed, stderr_closed
            while time.monotonic() < deadline:
                if response_count >= target_responses:
                    return
                if stdout_closed and stderr_closed:
                    return

                remaining = max(0.0, deadline - time.monotonic())
                wait_timeout = min(0.1, remaining)
                try:
                    stream, item = stream_queue.get(timeout=wait_timeout)
                except queue.Empty:
                    continue

                if item is None:
                    if stream == "stdout":
                        stdout_closed = True
                    else:
                        stderr_closed = True
                    continue

                if stream == "stderr":
                    # Keep a bounded amount of stderr for diagnostics.
                    if len(stderr_lines) < 200:
                        stderr_lines.append(item)
                    continue

                lines.append(item)

                try:
                    data = json.loads(item)
                except json.JSONDecodeError:
                    continue

                if "id" in data and ("result" in data or "error" in data):
                    response_count += 1

        for batch in request_batches:
            for req in batch:
                proc.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
                proc.stdin.flush()

            expected_from_batch = sum(1 for req in batch if "id" in req)
            if expected_from_batch > 0:
                _drain_until(min(expected_responses, response_count + expected_from_batch))

        _drain_until(expected_responses)

        # Best-effort drain of queued stderr items before returning.
        while True:
            try:
                stream, item = stream_queue.get_nowait()
            except queue.Empty:
                break
            if stream == "stderr" and item and len(stderr_lines) < 200:
                stderr_lines.append(item)

        return lines, stderr_lines

    @staticmethod
    def _find_response(lines: list[str], request_id: int) -> dict[str, Any] | None:
        for line in lines:
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue

            if data.get("id") == request_id:
                return data
        return None

    @staticmethod
    def _normalize_reference_source(item: dict[str, Any]) -> str:
        """Best-effort source extraction for different MCP citation shapes."""
        direct_source = item.get("source")
        if isinstance(direct_source, str) and direct_source.strip():
            return direct_source.strip()

        metadata = item.get("metadata")
        if isinstance(metadata, dict):
            for key in ("source_path", "source", "source_ref", "doc_id", "chunk_id"):
                value = metadata.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return ""

    @staticmethod
    def _extract_text_content(tool_result: dict[str, Any]) -> str:
        blocks = tool_result.get("content", [])
        texts: list[str] = []

        if not isinstance(blocks, list):
            return ""

        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text", "")
                if isinstance(text, str):
                    texts.append(text)

        return "\n".join(texts).strip()

    @staticmethod
    def _extract_references_from_structured_content(
        tool_result: dict[str, Any],
    ) -> list[dict[str, str]]:
        refs: list[dict[str, str]] = []
        structured = tool_result.get("structuredContent")
        if not isinstance(structured, dict):
            return refs

        citations = structured.get("citations", [])
        if not isinstance(citations, list):
            return refs

        for item in citations:
            if not isinstance(item, dict):
                continue
            source = MCPKnowledgeClient._normalize_reference_source(item)
            if not source:
                continue

            metadata = item.get("metadata", {})
            title = None
            item_title = item.get("title")
            if isinstance(item_title, str) and item_title.strip():
                title = item_title.strip()
            if isinstance(metadata, dict):
                metadata_title = metadata.get("title")
                if isinstance(metadata_title, str) and metadata_title.strip():
                    title = metadata_title.strip()
            if not title:
                title = "Retrieved evidence"

            snippet = item.get("text_snippet", "")
            if not isinstance(snippet, str):
                snippet = ""

            refs.append(
                {
                    "title": title,
                    "source": source.strip(),
                    "snippet": snippet.strip(),
                }
            )

        unique: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in refs:
            src = item["source"]
            if src in seen:
                continue
            seen.add(src)
            unique.append(item)

        return unique

    @staticmethod
    def _extract_references_from_markdown(markdown_text: str) -> list[dict[str, str]]:
        # Parse lines like: - [1] `source/path.pdf` (p.2)
        refs: list[dict[str, str]] = []
        if not markdown_text:
            return refs

        for line in markdown_text.splitlines():
            line = line.strip()
            if not line.startswith("-"):
                continue
            if "`" not in line:
                continue

            start = line.find("`")
            end = line.find("`", start + 1)
            if start == -1 or end == -1:
                continue

            source = line[start + 1 : end].strip()
            if not source:
                continue

            refs.append(
                {
                    "title": "Retrieved evidence",
                    "source": source,
                    "snippet": "",
                }
            )

        # Keep unique order
        unique: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in refs:
            src = item["source"]
            if src in seen:
                continue
            seen.add(src)
            unique.append(item)

        return unique
