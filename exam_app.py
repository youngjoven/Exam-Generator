import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import re
import sys
import os


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class Question:
    def __init__(self, number, topic, content, choices, correct_answer, is_multiple=False):
        self.number = number
        self.topic = topic
        self.content = content
        self.choices = choices
        self.correct_answer = correct_answer
        self.is_multiple = is_multiple


class ExamParser:
    @staticmethod
    def parse_exam_file(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()

        questions = []
        # Split by Question # pattern
        question_blocks = re.split(r'Question #(\d+)', content)

        # Skip first element (header before first question)
        for i in range(1, len(question_blocks), 2):
            if i + 1 >= len(question_blocks):
                break

            question_num = question_blocks[i]
            question_text = question_blocks[i + 1]

            # Extract topic
            topic_match = re.search(r'Topic \d+', question_text)
            topic = topic_match.group(0) if topic_match else "Topic 1"

            # Check if multiple answers
            is_multiple = bool(re.search(r'\(Choose (two|three|four)\.\)', question_text))

            # Extract question content (before first choice)
            lines = question_text.split('\n')
            content_lines = []
            choices = {}
            correct_answer = []

            in_choices = False
            current_choice = None
            choice_text = []

            for line in lines:
                # Check for correct answer line
                if re.match(r'Correct Answer:', line):
                    answer_match = re.search(r'Correct Answer:\s*([A-Z]+)', line)
                    if answer_match:
                        answer_str = answer_match.group(1)
                        correct_answer = list(answer_str)
                    break

                # Check if line starts with a choice (A. B. C. D. E. etc.)
                choice_match = re.match(r'^([A-Z])\.\s*(.*)', line)
                if choice_match:
                    # Save previous choice if exists
                    if current_choice:
                        choices[current_choice] = ' '.join(choice_text).strip()

                    current_choice = choice_match.group(1)
                    choice_text = [choice_match.group(2)]
                    in_choices = True
                elif in_choices and current_choice:
                    # Continue current choice text
                    if line.strip() and not line.strip().startswith('Most Voted'):
                        choice_text.append(line.strip())
                elif not in_choices:
                    # Still in question content
                    if line.strip() and not line.strip().startswith('Topic'):
                        content_lines.append(line.strip())

            # Save last choice
            if current_choice:
                choices[current_choice] = ' '.join(choice_text).strip()

            # Clean up content
            question_content = ' '.join(content_lines).strip()

            if question_content and choices and correct_answer:
                questions.append(Question(
                    number=question_num,
                    topic=topic,
                    content=question_content,
                    choices=choices,
                    correct_answer=correct_answer,
                    is_multiple=is_multiple
                ))

        return questions


class ExamApp:
    def __init__(self, root, questions):
        self.root = root
        self.root.title("AWS Exam Practice - 529 Questions")
        self.root.geometry("900x700")

        self.questions = questions
        self.current_question_index = 0
        self.selected_answers = []
        self.answered = False

        self.setup_ui()
        self.load_question()

    def setup_ui(self):
        # Top frame - Progress and Navigation
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)

        self.progress_label = ttk.Label(top_frame, text="", font=('Arial', 17, 'bold'))
        self.progress_label.pack(side=tk.LEFT)

        # Jump to question section
        jump_frame = ttk.Frame(top_frame)
        jump_frame.pack(side=tk.RIGHT)

        ttk.Label(jump_frame, text="문제 번호:", font=('Arial', 15)).pack(side=tk.LEFT, padx=5)

        self.question_number_var = tk.StringVar()
        self.question_number_entry = ttk.Entry(jump_frame, textvariable=self.question_number_var, width=10, font=('Arial', 15))
        self.question_number_entry.pack(side=tk.LEFT, padx=5)

        ttk.Button(jump_frame, text="이동", command=self.jump_to_question).pack(side=tk.LEFT, padx=5)

        # Question frame
        question_frame = ttk.Frame(self.root, padding="10")
        question_frame.pack(fill=tk.BOTH, expand=True)

        # Question text (scrollable)
        ttk.Label(question_frame, text="Question:", font=('Arial', 16, 'bold')).pack(anchor=tk.W)

        self.question_text = scrolledtext.ScrolledText(
            question_frame,
            wrap=tk.WORD,
            width=80,
            height=10,
            font=('Arial', 15)
        )
        self.question_text.pack(fill=tk.BOTH, expand=True, pady=5)
        self.question_text.config(state=tk.DISABLED)

        # Choices frame
        choices_frame = ttk.LabelFrame(self.root, text="Choices (선택지)", padding="10")
        choices_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.choice_frames = []
        self.choice_buttons = []
        self.choice_labels = []

        for i in range(6):  # Maximum 6 choices (A-F)
            frame = ttk.Frame(choices_frame)
            frame.pack(fill=tk.X, pady=3, anchor=tk.W)

            btn = ttk.Button(frame, text="", width=3, command=lambda idx=i: self.toggle_choice(idx))
            btn.pack(side=tk.LEFT, padx=5, anchor=tk.W)

            label = tk.Label(frame, text="", anchor=tk.W, justify=tk.LEFT, wraplength=700, font=('Arial', 15))
            label.pack(side=tk.LEFT, fill=tk.X, expand=True, anchor=tk.W)

            self.choice_frames.append(frame)
            self.choice_buttons.append(btn)
            self.choice_labels.append(label)

        # Bottom frame - Control buttons
        bottom_frame = ttk.Frame(self.root, padding="10")
        bottom_frame.pack(fill=tk.X)

        self.check_button = ttk.Button(
            bottom_frame,
            text="정답 확인",
            command=self.check_answer,
            style='Check.TButton'
        )
        self.check_button.pack(side=tk.LEFT, padx=5)

        self.next_button = ttk.Button(
            bottom_frame,
            text="다음 문제",
            command=self.next_question
        )
        self.next_button.pack(side=tk.LEFT, padx=5)

        self.prev_button = ttk.Button(
            bottom_frame,
            text="이전 문제",
            command=self.prev_question
        )
        self.prev_button.pack(side=tk.LEFT, padx=5)

        # Result label
        self.result_label = ttk.Label(bottom_frame, text="", font=('Arial', 16, 'bold'))
        self.result_label.pack(side=tk.LEFT, padx=20)

    def load_question(self):
        if not self.questions:
            return

        question = self.questions[self.current_question_index]

        # Update progress
        self.progress_label.config(
            text=f"Question {question.number} / 529 - {question.topic}"
        )

        # Update question text
        self.question_text.config(state=tk.NORMAL)
        self.question_text.delete(1.0, tk.END)
        self.question_text.insert(1.0, question.content)
        self.question_text.config(state=tk.DISABLED)

        # Update choices
        for i, (key, frame, btn, label) in enumerate(zip(['A', 'B', 'C', 'D', 'E', 'F'],
                                                          self.choice_frames,
                                                          self.choice_buttons,
                                                          self.choice_labels)):
            if key in question.choices:
                btn.config(text=key, state=tk.NORMAL)
                label.config(text=question.choices[key])
                frame.pack(fill=tk.X, pady=3, anchor=tk.W)
            else:
                frame.pack_forget()

        # Reset state
        self.selected_answers = []
        self.answered = False
        self.result_label.config(text="")
        self.check_button.config(state=tk.NORMAL)
        self.reset_choice_colors()

    def toggle_choice(self, idx):
        if self.answered:
            return

        question = self.questions[self.current_question_index]
        choices_list = list(question.choices.keys())

        if idx >= len(choices_list):
            return

        choice = choices_list[idx]

        if question.is_multiple:
            # Multiple choice - toggle
            if choice in self.selected_answers:
                self.selected_answers.remove(choice)
                self.choice_buttons[idx].config(text=choice)
            else:
                self.selected_answers.append(choice)
                self.choice_buttons[idx].config(text=f"{choice} ✓")
        else:
            # Single choice - replace
            self.selected_answers = [choice]
            # Reset all buttons
            for i, c in enumerate(choices_list):
                self.choice_buttons[i].config(text=c)
            # Mark selected
            self.choice_buttons[idx].config(text=f"{choice} ✓")

    def check_answer(self):
        if not self.selected_answers:
            messagebox.showwarning("경고", "답을 선택해주세요!")
            return

        question = self.questions[self.current_question_index]
        correct = set(question.correct_answer)
        selected = set(self.selected_answers)

        self.answered = True
        self.check_button.config(state=tk.DISABLED)

        # Color code the choices
        choices_list = list(question.choices.keys())
        for i, choice in enumerate(choices_list):
            if choice in correct:
                # Correct answer - green
                self.choice_labels[i].config(bg='lightgreen')
            if choice in selected and choice not in correct:
                # Wrong selection - red
                self.choice_labels[i].config(bg='lightcoral')

        # Show result
        if correct == selected:
            self.result_label.config(text="정답입니다! ✓", foreground='green')
        else:
            correct_str = ', '.join(sorted(correct))
            self.result_label.config(
                text=f"오답입니다. 정답: {correct_str}",
                foreground='red'
            )

    def reset_choice_colors(self):
        for label in self.choice_labels:
            label.config(bg=self.root.cget('bg'))

    def next_question(self):
        if self.current_question_index < len(self.questions) - 1:
            self.current_question_index += 1
            self.load_question()
        else:
            messagebox.showinfo("완료", "마지막 문제입니다!")

    def prev_question(self):
        if self.current_question_index > 0:
            self.current_question_index -= 1
            self.load_question()
        else:
            messagebox.showinfo("알림", "첫 번째 문제입니다!")

    def jump_to_question(self):
        try:
            question_num = int(self.question_number_var.get())

            # Find question by number
            found_index = None
            for i, q in enumerate(self.questions):
                if int(q.number) == question_num:
                    found_index = i
                    break

            if found_index is not None:
                self.current_question_index = found_index
                self.load_question()
                self.question_number_var.set("")  # Clear the entry
            else:
                messagebox.showwarning("경고", f"문제 번호 {question_num}을(를) 찾을 수 없습니다.")
        except ValueError:
            messagebox.showwarning("경고", "올바른 문제 번호를 입력해주세요 (1-529).")


def main():
    # Parse exam file
    print("문제 파일을 로딩 중...")
    exam_file = resource_path('aws exam.txt')
    questions = ExamParser.parse_exam_file(exam_file)
    print(f"총 {len(questions)}개의 문제를 로드했습니다.")

    # Create GUI
    root = tk.Tk()
    app = ExamApp(root, questions)
    root.mainloop()


if __name__ == "__main__":
    main()
