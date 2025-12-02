import os
import nltk
from nltk import CFG
from nltk.parse.generate import generate

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Đảm bảo thư mục output tồn tại
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Đọc grammar
def read_grammar(input_grammar_file, output_grammar_file):
    with open(input_grammar_file, "r", encoding="utf-8") as f:
        grammar_text = f.read()

    with open(output_grammar_file, "w", encoding="utf-8") as f:
        f.write(grammar_text)

    with open(output_grammar_file, "r", encoding="utf-8") as f:
        grammar_text = f.read()

    return CFG.fromstring(grammar_text)


# Sinh câu từ grammar và ghi vào output/samples.txt
def generate_sentences(grammar, num_sentences=10000):
    sentences = []
    for sentence in generate(grammar, n=num_sentences):
        sentence_str = " ".join(sentence)
        sentences.append(sentence_str)

    output_path = os.path.join(OUTPUT_DIR, "partI_samples.txt")

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(sentences))
        print(f"Done! Generated {len(sentences)} sentences in {output_path}!")
    except Exception as e:
        print(f"Error! Cannot write to file {output_path}! Exception: {e}")


def parse(grammar, sentence):
    tokens_list = sentence.strip().split()
    if not tokens_list:
        return None

    parser = nltk.ChartParser(grammar)

    for tree in parser.parse(tokens_list):
        return tree

    return None

# Đọc các câu từ data/sentences.txt, parse, và ghi kết quả vào output/parse-results.txt
def parse_sentences(grammar, file_path=None):
    if file_path is None:
        file_path = os.path.join(DATA_DIR, "sentences.txt")

    with open(file_path, "r", encoding="utf-8") as f:
        sentences = f.readlines()

    output_path = os.path.join(OUTPUT_DIR, "partI_parse-results.txt")

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue

                tree = parse(grammar, sentence)

                f.write("======================================================================\n")
                f.write("The sentence: " + sentence + "\n")
                f.write("Parsed rule:\n")

                if tree is not None:
                    f.write(str(tree) + "\n")
                else:
                    # không hợp lệ, xuất ra ()
                    f.write("()\n")

        print(f"Done! Parsed sentences in {output_path}!")
    except Exception as e:
        print(f"Error! Cannot write to file {output_path}! Exception: {e}")


# Hàm main: chạy đủ 3 bước Phần I
if __name__ == "__main__":
    # 1. Đọc grammar từ data/grammar.txt và ghi ra output/grammar.txt
    input_grammar_path = os.path.join(DATA_DIR, "grammar.txt")
    output_grammar_path = os.path.join(OUTPUT_DIR, "partI_grammar.txt")

    grammar = read_grammar(input_grammar_path, output_grammar_path)

    # 2. Sinh câu và lưu output/samples.txt
    generate_sentences(grammar, num_sentences=10000)

    # 3. Parse các câu trong data/sentences.txt và lưu output/parse-results.txt
    parse_sentences(grammar)
