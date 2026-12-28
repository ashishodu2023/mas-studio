"""List notes stored in the project-local notes folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.notes_store import NotesStore


class ListNotes(CodedTool):
    """List local note files."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """List notes without leaving the local machine.

        :param args: Unused. Listing does not take parameters.
        :param sly_data: Unused private chat data.
        :return: Note file names, one per line.
        """
        del args, sly_data
        return await asyncio.to_thread(NotesStore().list_notes)
