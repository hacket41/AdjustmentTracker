import difflib
import hashlib
import json
import os
from datetime import datetime

from docx import Document

REPO_DIR = ".docxgit"
COMMITS_FILE = os.path.join(REPO_DIR, "commits.json")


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
            "context": self.content,
            "diff": self.diff,
        }

    @staticmethod
    def from_dict(cid, data):
        return Commit(
            cid,
            data["message"],
            data["timestamp"],
            data["parent"],
            data["context"],
            data["diff"],
        )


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

    def _read_docx(self, path, text):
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
