import subprocess


class GitHelper:

    @staticmethod
    def branch_exists(branch_name: str) -> bool:
        try:
            subprocess.run(
                ["git", "rev-parse", "--verify", branch_name],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            return True
        except subprocess.CalledProcessError:
            return False

    @staticmethod
    def diff(a: str, b: str) -> str:
        diff = subprocess.run(
            ["git", "diff", "--no-index", f"{a}", f"{b}"],
            capture_output=True,
            text=True
          ).stdout
        return diff
