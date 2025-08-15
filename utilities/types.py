from typing import TypedDict


class FileDiff(TypedDict):
    source_file: str
    target_file: str
    is_new_file: bool
    is_deleted_file: bool
    is_modified: bool
    added_lines: list[str]
    removed_lines: list[str]
