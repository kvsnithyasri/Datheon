import os
import random

MAX_MISTAKES = 6
DEFAULT_WORDS = [
    "computer", "software", "network", "internet", "database", "security",
    "technology", "education", "university", "research", "development",
    "management", "community", "information", "business", "service",
    "support", "system", "project", "student", "library", "science",
    "history", "language", "quality", "culture", "energy", "family",
    "health", "music", "travel", "weather", "garden", "school", "hospital",
    "kitchen", "mountain", "journey", "adventure", "creative", "freedom",
    "challenge", "gallery", "picture", "wireless", "keyboard", "monitor",
    "browser", "download", "password", "algorithm", "developer", "engineer",
    "hardware", "platform", "function", "variable", "compiler", "terminal",
    "package", "pattern", "process", "python", "memory", "graphics",
    "protocol", "festival", "planet", "rainbow", "thunder", "chocolate",
    "butterfly", "elephant", "dragon", "castle", "island", "ocean", "river",
    "forest", "silver", "golden", "bridge", "pocket", "guitar", "camera",
    "battery", "diamond", "internship", "programming", "javascript",
]

STAGES = [
    # 0 mistakes
    """
      +---+
      |   |
          |
          |
          |
          |
    =========
    """,
    # 1
    """
      +---+
      |   |
      O   |
          |
          |
          |
    =========
    """,
    # 2
    """
      +---+
      |   |
      O   |
      |   |
          |
          |
    =========
    """,
    # 3
    """
      +---+
      |   |
      O   |
     /|   |
          |
          |
    =========
    """,
    # 4
    """
      +---+
      |   |
      O   |
     /|\\  |
          |
          |
    =========
    """,
    # 5
    """
      +---+
      |   |
      O   |
     /|\\  |
     /    |
          |
    =========
    """,
    # 6 (dead)
    """
      +---+
      |   |
      O   |
     /|\\  |
     / \\  |
          |
    =========
    """,
]


def load_words(path="words.txt", min_len=5):
    """Load words from a file (one per line). Falls back to DEFAULT_WORDS."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            words = [w.strip().lower() for w in f
                     if w.strip().isalpha() and len(w.strip()) >= min_len]
        if words:
            return words
    return DEFAULT_WORDS


def masked_word(secret, correct):
    return " ".join(ch.upper() if ch in correct else "_" for ch in secret)


def get_guess(guessed):
    """Ask until the user enters a single, new letter.
    Invalid or repeated input is rejected WITHOUT costing an attempt."""
    while True:
        guess = input("Guess a letter: ").strip().lower()
        if len(guess) != 1 or not guess.isalpha():
            print("Please enter a single letter (A-Z).")
        elif guess in guessed:
            print(f"You already guessed '{guess.upper()}'. Try another letter.")
        else:
            return guess


def play_round(words):
    secret = random.choice(words)
    correct = set()   # correctly guessed letters
    wrong = set()     # incorrectly guessed letters

    while True:
        mistakes = len(wrong)
        print(STAGES[mistakes])
        print("Word:", masked_word(secret, correct))
        print("Wrong letters:", " ".join(sorted(l.upper() for l in wrong)) or "-")
        print(f"Attempts left: {MAX_MISTAKES - mistakes}\n")

        if set(secret) <= correct:
            print(f"You won! The word was '{secret.upper()}'.")
            return
        if mistakes >= MAX_MISTAKES:
            print(f"Game over! The word was '{secret.upper()}'.")
            return

        guess = get_guess(correct | wrong)
        if guess in secret:
            correct.add(guess)
            print(f"Good guess! '{guess.upper()}' is in the word.")
        else:
            wrong.add(guess)
            print(f"Sorry, '{guess.upper()}' is not in the word.")


def main():
    words = load_words()
    print("=== HANGMAN ===")
    print(f"Guess the word letter by letter. You can make {MAX_MISTAKES} mistakes.")
    while True:
        play_round(words)
        again = input("\nPlay again? (y/n): ").strip().lower()
        if again != "y":
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()
