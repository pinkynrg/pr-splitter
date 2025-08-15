from unidiff import PatchSet

from utilities.types import FileDiff


class DiffParser:
    """Static class for parsing git diffs using unidiff library"""

    @staticmethod
    def parse(diff_text: str) -> list[FileDiff]:
        """Parse your git diff using unidiff library"""
        patch = PatchSet(diff_text)

        files = []

        for patched_file in patch:
            file_info: FileDiff = {
                'source_file': DiffParser._fix_path(patched_file.source_file),
                'target_file': DiffParser._fix_path(patched_file.target_file),
                'is_new_file': patched_file.is_added_file,
                'is_deleted_file': patched_file.is_removed_file,
                'is_modified': patched_file.is_modified_file,
                'added_lines': [],
                'removed_lines': []
            }

            for hunk in patched_file:
                for line in hunk:
                    if line.is_added:
                        file_info['added_lines'].append(line.value)
                    elif line.is_removed:
                        file_info['removed_lines'].append(line.value)

            files.append(file_info)

        return files

    @staticmethod
    def _fix_path(path: str) -> str:
        """Clean the file path by normalizing it"""
        return path.replace('//', '/')
