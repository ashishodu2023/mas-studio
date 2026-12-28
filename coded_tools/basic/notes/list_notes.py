"""List notes stored in the project-local notes folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.request_user import RequestUser


class ListNotes(CodedTool):
    """List local note files."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """List notes without leaving the local machine.

        :param args: May include the activation capsule for the signed-in user.
        :param sly_data: Unused private chat data. Hosted identity comes from request metadata.
        :return: Note file names, one per line, or an error string.
        """
        try:
            user_folder = RequestUser().folder_name(args, sly_data)
            return await asyncio.to_thread(NotesStore(user_folder=user_folder).list_notes)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not list notes: {exc}"
