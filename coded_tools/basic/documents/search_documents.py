"""Search documents stored in the project-local documents folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.document_library import DocumentLibrary


class SearchDocuments(CodedTool):
    """Search local document files."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """Search local documents for a query string.

        :param args: Must include ``query``.
        :param sly_data: Unused private chat data.
        :return: Matching lines, or an error string.
        """
        del sly_data
        query = str(args.get("query", "")).strip()
        try:
            return await asyncio.to_thread(DocumentLibrary().search_documents, query)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not search documents: {exc}"
