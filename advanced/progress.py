"""第 9 课：先校验学习进度，经人工确认，再写入本机数据库。"""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from study_tools import NOTES


LAST_LESSON = 14


class Progress(BaseModel):
    completed_lesson: int = Field(ge=1, le=LAST_LESSON)
    next_note: Literal["N01", "N02", "N03"]


def load_progress(path):
    if not path.exists():
        return None
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("SELECT lesson, note FROM progress WHERE slot = 1").fetchone()
    return Progress(completed_lesson=row[0], next_note=row[1]) if row else None


def save_if_confirmed(path, progress, confirm=input):
    question = f"将保存：已完成第 {progress.completed_lesson} 课，下一题 {progress.next_note}。输入“确认”保存："
    if confirm(question).strip() != "确认":
        return False
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS progress (slot INTEGER PRIMARY KEY, lesson INTEGER, note TEXT)")
        db.execute("INSERT OR REPLACE INTO progress VALUES (1, ?, ?)",
                   (progress.completed_lesson, progress.next_note))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path(".study-progress.sqlite3"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show")
    save = commands.add_parser("save")
    save.add_argument("lesson", type=int)
    save.add_argument("note", choices=list(NOTES))
    args = parser.parse_args()
    try:
        if args.command == "show":
            record = load_progress(args.db)
            if record:
                print(f"已完成第 {record.completed_lesson} 课，下一题 {record.next_note}。")
            else:
                print("尚无已保存进度。")
            return
        record = Progress(completed_lesson=args.lesson, next_note=args.note)
        print("已保存。" if save_if_confirmed(args.db, record) else "已取消。")
    except ValidationError:
        parser.exit(2, f"课号须为 1 到 {LAST_LESSON}，下一题须为 N01、N02 或 N03。\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(1, "已取消。\n")
    except sqlite3.Error as error:
        parser.exit(1, f"无法读取或保存本机进度：{error}\n")


if __name__ == "__main__":
    main()
