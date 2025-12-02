# Natural Language Processing Assignment

- Full Name: `Hoang Dinh Anh Trung`

## PART I – Grammar, Sentence Generation, and Parsing

### Goal of Part I:

- Define a context-free grammar (CFG) for the food ordering domain
- Generate valid sentences from the grammar
- Build a parser to analyze test sentences
- Output parse trees for later use in semantic processing (Part II)

### Project Structure

```
python/hcmut/iaslab/nlp/
│
├── app/
│   ├── task_1.py      # Grammar → Parser (Part I)
│   ├── task_2.py      # Semantic → QA (Part II)
│
├── model/
│   ├── menu_db.py     # Mock database for food & drinks
│   ├── semantic.py    # Parse tree → semantic → logical form
│   ├── executor.py    # Run logical form → produce answers
│
├── data/
│   ├── grammar.txt    # Context-Free Grammar
│   ├── sentences.txt  # Input sentences for parsing (Part I)
│
└── output/
    ├── samples.txt        # Generated sentences from grammar (Part I)
    ├── parse-results.txt  # Parse trees from task_1
    ├── qhnn.txt           # Natural language → semantic frame
    ├── qhvp.txt           # Semantic frame → DB mapping
    ├── ll.txt             # Logical form
    └── answer.txt         # Final natural language answers (Part II)
```

## 1. PART I – WRITING CFG GRAMMAR

### 1.1 Grammar Overview

The core grammar defines 6 types of user intents:

```
S -> OrderSentence
   | AskMenuSentence
   | AddSentence
   | CancelSentence
   | DeliverySentence
   | StatusSentence
```

Grammar includes:

- **Order processing:** đặt, gọi
- **Menu queries:** có X không, menu có X không
- **Add item:** thêm X
- **Cancel item/order:** hủy/bỏ
- **Delivery time:** giao, ship
- **Status checking:** xem đơn hàng

**Lexical categories:**

- Food: phở bò, bún chả, cơm tấm, …
- Drink: coca, trà sữa, …
- TimePhrase: hôm nay, trưa mai, tối mai, …
- Unit: phần, tô, ly

The grammar file is stored at: `data/grammar.txt`

## 2. PART I – Sentence Generation

### Using: `nltk.parse.generate.generate`

**Function:** `generate_sentences(grammar, num_sentences=10000)`

- Randomly generates valid sentences from the CFG
- Writes results to: `output/samples.txt`
- **Purpose:** Quickly validate grammar correctness and coverage

## 3. PART I – Parsing Sentences

### 3.1 parse(grammar, sentence)

- Tokenizes using `sentence.split()`
- Parses using `nltk.ChartParser`
- Returns the parse tree if valid
- Otherwise returns None

### 3.2 parse_sentences(grammar, file_path)

- Reads domain-specific test sentences from: `data/sentences.txt`
- Parses each sentence
- Saves parse trees to: `output/parse-results.txt`

**Format example:**

```
======================================================================
The sentence: tôi muốn đặt 2 phần phở bò hôm nay
Parsed rule:
(S
  (OrderSentence
    (Subject (Pronoun tôi))
    (OptWant muốn)
    (VerbOrder đặt)
    (QuantityOpt (Quantity (Number 2) (Unit phần)))
    (Item (Food phở bò))
    (TimeOpt (TimePhrase hôm nay))
    (PlaceOpt )))
======================================================================
```

## PART II – Semantic Parsing, DB Mapping, Logical Forms & Q&A

Part II uses the parse trees from Part I to build a full NLU pipeline:

**Sentence → Semantic Frame → DB Mapping → Logical Form → Answer**

## 4. PART II – Step-by-step Architecture

### 4.1 Step 1 — Reading Sentences

From: `data/sentences.txt`

Used in both task_1 (parse) and task_2 (semantic processing).

### 4.2 Step 2 — Semantic Frame Construction

**File:** `model/semantic.py`

Semantic representation includes:
- intent
- item
- quantity
- unit
- subject
- time_phrase
- time_hour
- place

**Two inputs are possible:**

A. From parse-tree (preferred)
- Grammar-consistent sentences return a structured semantic frame by walking the tree.

B. Hybrid fallback
- If sentence cannot be parsed by grammar, rule-based string matching is used.
- This ensures robustness and real-world flexibility.

### 4.3 Step 3 — Mapping Semantic Frame to Database

**Mock database in:** `model/menu_db.py`

Includes:
- Item list
- Unit default
- Price
- Category (Food / Drink)

Mapping includes:
- Check item existence
- Retrieve item_id
- Retrieve price & category
- Prepare info for logical form

### 4.4 Step 4 — Logical Form Construction

A logical form bridges semantic meaning to system operations.

**Examples:**

```
GET_MENU_LIST()
CHECK_EXIST(item_id)
GET_PRICE(item_id)
ADD_TO_ORDER(item_id, quantity)
REMOVE_FROM_ORDER(item_id, quantity)
CLEAR_ORDER()
SET_DELIVERY_TIME(time_phrase)
```

Saved to: `output/ll.txt`

### 4.5 Step 5 — Executing Logical Forms

**File:** `model/executor.py`

Implements actual system behavior:
- Query menu
- Add item to order
- Cancel item / entire order
- Schedule delivery time
- Check order status
- Lookup item price

Final answer is generated in natural language and saved to: `output/answer.txt`

## 5. PART II — Example Outputs

For an input sequence:

```
tôi muốn đặt 2 phần phở bò hôm nay
menu có trà sữa không
thêm 1 ly coca
tôi hủy 1 phần phở bò
tôi xem đơn hàng
giao lúc 18 giờ
```

### Pipeline results are:

**1. Semantic Frame → output/qhnn.txt**

```
INTENT(ORDER)
ITEM("phở bò")
QUANTITY(2, "phần")
TIME_PHRASE("hôm nay")
```

**2. DB Mapping → output/qhvp.txt**

```
ITEM_DB(1, "phở bò", 50000, "food")
EXISTS_IN_MENU(True)
```

**3. Logical Form → output/ll.txt**

```
ADD_TO_ORDER(item_id=1, quantity=2)
CHECK_EXIST(item_id=7)
ADD_TO_ORDER(item_id=12, quantity=1)
REMOVE_FROM_ORDER(item_id=1, quantity=1)
GET_ORDER_STATUS()
SET_DELIVERY_TIME_HOUR(hour=18)
```

**4. Final Answer → output/answer.txt**

```
Đã thêm 2 phần phở bò vào đơn hàng của bạn.
Có, quán hiện có món trà sữa.
Đã thêm 1 ly coca vào đơn hàng của bạn.
Đã hủy 1 phần phở bò khỏi đơn hàng của bạn.
Bạn đã đặt: 1 phần phở bò, 1 ly coca.
Thời gian giao hàng của bạn đã được đặt vào lúc 18 giờ.
```

## 6. TECHNOLOGIES & WHY THEY WERE USED

| Component | Technology | Reason |
|-----------|-----------|--------|
| CFG | NLTK CFG | Standard NLP grammar toolkit |
| Parser | NLTK ChartParser | Handles ambiguous grammars & backtracking |
| Semantic Parser | Custom (tree walker) | High interpretability |
| DB Mapping | Python dict | Simple mock data for closed domain |
| Logical Form | Custom | Faithful to System semantics |
| Execution | Custom | Direct mapping from logical intent to answer |

## 7. CONCLUSION

This project demonstrates:

- Grammar engineering
- Parsing with NLTK
- Semantic frame extraction
- Database mapping
- Logical form representation
- Natural-language question answering

By combining structured grammatical parsing with hybrid fallback mechanisms, the system remains:

- Robust
- Understandable
- Extendable
- Applicable to real-world conversational domains

This completes the requirements for both Part I and Part II of the NLP assignment.