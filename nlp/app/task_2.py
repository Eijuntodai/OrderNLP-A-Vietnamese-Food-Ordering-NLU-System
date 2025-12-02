# app/task_2.py

from __future__ import annotations
from typing import List

from model.semantic import (
    SemanticFrame,
    DbMapping,
    LogicalForm,
    read_parse_trees,
    build_semantic_frames_hybrid,
    map_frames_to_db,
    build_logical_forms,
)
from model.executor import execute_logical_forms

OUTPUT_QHNN = "output/partII_qhnn.txt"
OUTPUT_QHVP = "output/partII_qhvp.txt"
OUTPUT_LL = "output/partII_ll.txt"
OUTPUT_ANSWER = "output/partII_answer.txt"
INPUT_SENTENCES = "data/sentences.txt"


def read_sentences(path: str = INPUT_SENTENCES) -> List[str]:
    sentences: List[str] = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    sentences.append(line)
    except FileNotFoundError:
        # fallback test
        sentences = [
            "Có những món nào trong menu?",
            "Phở bò giá bao nhiêu?",
            "Đặt 2 phần phở bò trưa nay.",
            "Thêm 1 ly trà sữa vào đơn.",
            "Có món gà rán không?",
            "Tôi đã đặt những món gì?",
        ]
    return sentences


def write_qhnn(frames: List[SemanticFrame], path: str = OUTPUT_QHNN) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for i, fr in enumerate(frames, start=1):
            f.write(f"# SENTENCE {i}: {fr.sentence}\n")
            f.write(f"INTENT({fr.intent})\n")
            if fr.subject:
                f.write(f'SUBJECT("{fr.subject}")\n')
            if fr.item:
                f.write(f'ITEM("{fr.item}")\n')
            if fr.quantity is not None:
                unit = fr.unit or ""
                f.write(f'QUANTITY({fr.quantity}, "{unit}")\n')
            if fr.time_phrase:
                f.write(f'TIME_PHRASE("{fr.time_phrase}")\n')
            if fr.time_hour is not None:
                f.write(f"TIME_HOUR({fr.time_hour})\n")
            if fr.place:
                f.write(f'PLACE("{fr.place}")\n')
            f.write("\n")


def write_qhvp(mappings: List[DbMapping], path: str = OUTPUT_QHVP) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for i, m in enumerate(mappings, start=1):
            fr = m.frame
            f.write(f"# SENTENCE {i}: {fr.sentence}\n")
            f.write(f"INTENT({fr.intent})\n")
            if m.item_id is not None:
                f.write(
                    f'ITEM_DB({m.item_id}, "{fr.item}", {m.item_price}, "{m.item_category}")\n'
                )
            if m.exists_in_menu is not None:
                f.write(f"EXISTS_IN_MENU({str(m.exists_in_menu)})\n")
            f.write("\n")


def write_ll(logical_forms: List[LogicalForm], path: str = OUTPUT_LL) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for i, lf in enumerate(logical_forms, start=1):
            f.write(f"# SENTENCE {i}: {lf.frame.sentence}\n")
            f.write(f"INTENT({lf.frame.intent})\n")
            args_str = ", ".join(f"{k}={v!r}" for k, v in lf.args.items())
            f.write(f"LOGICAL_FORM: {lf.procedure}({args_str})\n\n")


def write_answers(sentences: List[str], answers: List[str], path: str = OUTPUT_ANSWER) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for i, (s, ans) in enumerate(zip(sentences, answers), start=1):
            f.write(f"# SENTENCE {i}: {s}\n")
            f.write(ans.strip() + "\n\n")


def main():
    sentences = read_sentences()

    # đọc cây từ output của task_1
    parse_trees = read_parse_trees("output/partI_parse-results.txt")

    # build semantic bằng hybrid: ưu tiên dùng cây, fail thì dùng string
    frames = build_semantic_frames_hybrid(sentences, parse_trees)
    write_qhnn(frames)

    mappings = map_frames_to_db(frames)
    write_qhvp(mappings)

    logical_forms = build_logical_forms(mappings)
    write_ll(logical_forms)

    answers = execute_logical_forms(logical_forms)
    write_answers(sentences, answers)

if __name__ == "__main__":
    main()
