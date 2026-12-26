from __future__ import annotations

import pytest

from aiodocker.multiplexed import multiplexed_result_list
from aiodocker.multiplexed import multiplexed_result_stream


class _Content:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks
        self._data = b"".join(chunks)
        self._position = 0
        self._chunk_index = 0

    async def readline(self) -> bytes:
        if self._position >= len(self._data):
            return b""

        newline = self._data.find(b"\n", self._position)
        end = len(self._data) if newline == -1 else newline + 1
        line = self._data[self._position : end]
        self._position = end
        return line

    async def iter_chunked(self, chunk_size: int):
        while self._chunk_index < len(self._chunks):
            chunk = self._chunks[self._chunk_index]
            self._chunk_index += 1
            yield chunk


class _Response:
    def __init__(self, chunks: list[bytes]) -> None:
        self.content = _Content(chunks)

    async def release(self) -> None:
        pass


@pytest.mark.asyncio
async def test_tty_logs_are_split_into_lines() -> None:
    chunks = [b"first ", b"line\r\nsecond line\r\n"]

    assert await multiplexed_result_list(_Response(chunks), is_tty=True) == [
        "first line\r\n",
        "second line\r\n",
    ]

    stream = multiplexed_result_stream(_Response(chunks), is_tty=True)
    assert [item async for item in stream] == ["first line\r\n", "second line\r\n"]
