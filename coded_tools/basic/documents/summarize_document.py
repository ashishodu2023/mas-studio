"""Summarize one document from the project-local documents folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.document_library import DocumentLibrary


class SummarizeDocument(CodedTool):
    """Summarize a local document with extractive sentences."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """Summarize one local document.

        :param args: Must include ``name``. Optional ``max_sentences``.
        :param sly_data: Unused private chat data.
        :return: An extractive summary, or an error string.
        """
        del sly_data
        name = str(args.get("name", "")).strip()
        raw_limit = args.get("max_sentences", 3)
        try:
            limit = int(raw_limit)
            return await asyncio.to_thread(DocumentLibrary().summarize_document, name, limit)
        except (TypeError, ValueError) as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not summarize document '{name}': {exc}"
