# app/utils.py

from __future__ import annotations
import subprocess
import sys
import os


def run_task_1():
    """
    Chạy task_1 như một module Python:
    python -m app.task_1
    """
    print("\n====== RUNNING TASK 1 ======\n")
    try:
        subprocess.run([sys.executable, "-m", "app.task_1"], check=True)
    except subprocess.CalledProcessError as e:
        print("Lỗi khi chạy task_1:", e)


def run_task_2():
    """
    Chạy task_2 như một module Python:
    python -m app.task_2
    """
    print("\n====== RUNNING TASK 2 ======\n")
    try:
        subprocess.run([sys.executable, "-m", "app.task_2"], check=True)
    except subprocess.CalledProcessError as e:
        print("Lỗi khi chạy task_2:", e)


def main():
    print("=== BẮT ĐẦU CHẠY TOÀN BỘ HỆ THỐNG NLP ===")

    # chạy task 1
    run_task_1()

    # chạy task 2
    run_task_2()

    print("\n=== HOÀN THÀNH TẤT CẢ NHIỆM VỤ ===")


if __name__ == "__main__":
    main()