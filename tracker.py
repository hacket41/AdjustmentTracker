import os
import shutil
import time

"""
Commit history: LinkedList
Undo/Redo": Stack
Commit-Lookup: Hashing
"""


class MiniGit:
    def __init__(self, storage_dir="storage"):
        self.storage_dir = storage_dir
        self.commits = []
        self.undo_stack = []
        self.redo_stack = []
        os.makedirs(storage_dir, exist_ok=True)

    def init(self, filename):
        """Starting of file tracking"""

        if not os.path.exists(filename):
            print("File not found")
            return
        self.filename = filename
        print(f"Tracking started for {filename}")

    def commit(self, message):
        """Save snapshot of file"""
        if not hasattr(self, "filename"):
            print("No file is present in the working directory")
            return

        commit_id = str(int(time.time()))
        commit_path = os.path.join(self.storage_dir, commit_id + ".txt")
        shutil.copy2(self.filename, commit_path)

        self.commits.append((commit_id, message, commit_path))
        self.undo_stack.append(commit_id)
        self.redo_stack.clear()  # new commit disable redo
        print(f"Committed: {message}")

    def log(self):
        """Show commit history"""
        for cid, msg, _ in reversed(self.commits):
            print(f"[{cid}] {msg}")

    def undo(self):
        if not self.undo_stack:
            print("Nothing to undo")
            return
        commit_id = self.undo_stack.pop()
        self.redo_stack.append(commit_id)
        print(f"Redo -> {commit_id}")


# USAGE MAIN COMPILATION:

if __name__ == "__main__":
    git = MiniGit()
    git.init("tracked_files/notes.txt")
    git.commit("Initial commit")
    git.log()
