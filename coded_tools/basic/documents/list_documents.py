"""List documents stored in the project-local documents folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.document_library import DocumentLibrary


class ListDocuments(CodedTool):
    """List local document files."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """List documents without leaving the local machine.

        :param args: Unused. Listing does not take parameters.
        :param sly_data: Unused private chat data.
        :return: Document file names, one per line.
        """
        del args, sly_data
        try:
            return await asyncio.to_thread(DocumentLibrary().list_documents)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not list documents: {exc}"
