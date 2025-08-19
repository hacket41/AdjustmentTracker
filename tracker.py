import curses
import difflib
import hashlib
import json
import os
from datetime import datetime

from docx import Document

REPO_DIR = ".docxgit"
COMMITS_FILE = os.path.join(REPO_DIR, "commits.json")


# ------------------ Models ------------------
class Commit:
    def __init__(self, cid, message, timestamp, parent, content, diff):
        self.cid = cid
        self.message = message
        self.timestamp = timestamp
        self.parent = parent
        self.content = content
        self.diff = diff

    def to_dict(self):
        return {
            "message": self.message,
            "timestamp": self.timestamp,
            "parent": self.parent,
            "content": self.content,
            "diff": self.diff,
        }

    @staticmethod
    def from_dict(cid, data):
        return Commit(
            cid,
            data["message"],
            data["timestamp"],
            data["parent"],
            data["content"],
            data["diff"],
        )


# ------------------ Repository ------------------
class Repository:
    def __init__(self):
        self.commits = self._load_commits()

    def _hash(self, text):
        return hashlib.sha1(text.encode()).hexdigest()[:8]

    def _load_commits(self):
        if not os.path.exists(COMMITS_FILE):
            return {}
        with open(COMMITS_FILE, "r") as f:
            data = json.load(f)
            return {cid: Commit.from_dict(cid, c) for cid, c in data.items()}

    def _save_commits(self):
        with open(COMMITS_FILE, "w") as f:
            json.dump(
                {cid: c.to_dict() for cid, c in self.commits.items()}, f, indent=4
            )

    def init_repo(self):
        if not os.path.exists(REPO_DIR):
            os.makedirs(REPO_DIR)
            self._save_commits()
            return "Initialized empty DocxGit repository"
        return "Repository already exists"

    def _read_docx(self, path):
        doc = Document(path)
        return "\n".join([p.text for p in doc.paragraphs])

    def _write_docx(self, path, text):
        doc = Document()
        for line in text.split("\n"):
            doc.add_paragraph(line)
        doc.save(path)

    def commit(self, file_path, message):
        if not os.path.exists(file_path):
            return "File not found!"

        content = self._read_docx(file_path)
        parent = None
        diff = content.splitlines()

        if self.commits:
            last_commit = list(self.commits.keys())[-1]
            parent = last_commit
            old_content = self.commits[last_commit].content
            diff = list(
                difflib.unified_diff(
                    old_content.splitlines(), content.splitlines(), lineterm=""
                )
            )

        cid = self._hash(content + message + str(datetime.now()))
        new_commit = Commit(cid, message, str(datetime.now()), parent, content, diff)
        self.commits[cid] = new_commit
        self._save_commits()
        return f"[{cid}] {message}"

    def ascii_log(self):
        if not self.commits:
            return "No commits yet."

        order = []
        latest = list(self.commits.keys())[-1]
        while latest:
            order.append(latest)
            latest = self.commits[latest].parent

        out = []
        for i, cid in enumerate(order):
            c = self.commits[cid]
            out.append(f"* {cid} ({c.message})")
            if i < len(order) - 1:
                out.append("  |")
        return "\n".join(out)

    def checkout(self, commit_id, file_path):
        if commit_id not in self.commits:
            return "Commit not found"
        self._write_docx(file_path, self.commits[commit_id].content)
        return f"Restored {file_path} to commit {commit_id}"


# ------------------ App (UI Layer) ------------------
class DocxGitApp:
    def __init__(self):
        self.repo = Repository()
        self.options = [
            "Init Repo",
            "Commit File",
            "View Log",
            "Checkout Version",
            "Exit",
        ]

    def run(self, stdscr):
        curses.curs_set(0)
        option = 0

        while True:
            stdscr.clear()
            stdscr.addstr(0, 2, "📄 DocxGit - Mini Git for DOCX", curses.A_BOLD)
            stdscr.addstr(2, 2, "Use ↑/↓ to navigate, Enter to select")

            for i, text in enumerate(self.options):
                if i == option:
                    stdscr.addstr(4 + i, 4, f"> {text}", curses.A_REVERSE)
                else:
                    stdscr.addstr(4 + i, 4, f"  {text}")

            k = stdscr.getch()

            if k == curses.KEY_UP:
                option = (option - 1) % len(self.options)
            elif k == curses.KEY_DOWN:
                option = (option + 1) % len(self.options)
            elif k == curses.KEY_ENTER or k in [10, 13]:
                stdscr.clear()
                choice = self.options[option]
                if choice == "Init Repo":
                    msg = self.repo.init_repo()
                    stdscr.addstr(2, 2, msg)
                elif choice == "Commit File":
                    curses.echo()
                    stdscr.addstr(2, 2, "Enter file path: ")
                    fpath = stdscr.getstr(2, 20, 60).decode()
                    stdscr.addstr(3, 2, "Enter commit message: ")
                    msg = stdscr.getstr(3, 25, 60).decode()
                    curses.noecho()
                    out = self.repo.commit(fpath, msg)
                    stdscr.addstr(5, 2, out)
                elif choice == "View Log":
                    log_text = self.repo.ascii_log()
                    stdscr.addstr(2, 2, log_text)
                elif choice == "Checkout Version":
                    curses.echo()
                    stdscr.addstr(2, 2, "Enter commit ID: ")
                    cid = stdscr.getstr(2, 20, 20).decode()
                    stdscr.addstr(3, 2, "Enter file path to restore: ")
                    fpath = stdscr.getstr(3, 30, 60).decode()
                    curses.noecho()
                    out = self.repo.checkout(cid, fpath)
                    stdscr.addstr(5, 2, out)
                elif choice == "Exit":
                    break

                stdscr.addstr(10, 2, "Press any key to return to menu...")
                stdscr.getch()

            stdscr.refresh()


# ------------------ Main ------------------
if __name__ == "__main__":
    curses.wrapper(DocxGitApp().run)
