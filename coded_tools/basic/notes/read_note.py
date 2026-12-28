"""Read one note from the project-local notes folder."""

from __future__ import annotations

import asyncio
from typing import Any

from neuro_san.interfaces.coded_tool import CodedTool

from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.request_user import RequestUser


class ReadNote(CodedTool):
    """Read a local note file."""

    async def async_invoke(self, args: dict[str, Any], sly_data: dict[str, Any]) -> Any:
        """Read a note by file name.

        :param args: Must include ``name``. May include the activation capsule.
        :param sly_data: Unused private chat data. Hosted identity comes from request metadata.
        :return: The note text, or an error string.
        """
        name = str(args.get("name", "")).strip()
        try:
            user_folder = RequestUser().folder_name(args, sly_data)
            return await asyncio.to_thread(NotesStore(user_folder=user_folder).read_note, name)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not read note '{name}': {exc}"
