"""
Risk questionnaire -> risk score -> model portfolio.

Advisors measure two different things:
  * risk TOLERANCE: how much the client is willing to take (feelings)
  * risk CAPACITY:  how much the client can afford to take (facts)
The final score uses the LOWER of the two, which is the standard
suitability approach: a nervous client with a long horizon still gets
a portfolio they can stick with, and a bold client close to retirement
does not get more risk than their situation supports.
"""
from __future__ import annotations

TOLERANCE_QUESTIONS = [
    ("If your portfolio fell 20% in a month, you would:",
     ["Sell everything", "Sell some", "Hold", "Buy a little more", "Buy a lot more"]),
    ("Which matters more to you?",
     ["Avoiding losses", "Mostly avoiding losses", "Balance", "Mostly growth", "Maximum growth"]),
    ("How would you describe your investing experience?",
     ["None", "Limited", "Moderate", "Experienced", "Very experienced"]),
    ("Pick the 1-year range you are most comfortable with:",
     ["-2% to +5%", "-7% to +12%", "-12% to +18%", "-20% to +28%", "-30% to +40%"]),
]

CAPACITY_QUESTIONS = [
    ("Years until you need to start withdrawing:",
     ["Under 3", "3-7", "8-12", "13-20", "Over 20"]),
    ("How stable is your household income?",
     ["Very unstable", "Unstable", "Somewhat stable", "Stable", "Very stable"]),
    ("Emergency fund in months of expenses:",
     ["None", "Under 3", "3-6", "6-12", "Over 12"]),
    ("What share of your total net worth is this portfolio?",
     ["Over 90%", "70-90%", "50-70%", "30-50%", "Under 30%"]),
]

# Five model portfolios. Weights sum to 1. The optimizer in optimizer.py
# can also build a custom mix for any risk level.
MODELS = {
    "Conservative":            {"equity": 0.30, "target_vol": 0.06},
    "Moderately Conservative": {"equity": 0.45, "target_vol": 0.08},
    "Moderate":                {"equity": 0.60, "target_vol": 0.10},
    "Growth":                  {"equity": 0.75, "target_vol": 0.125},
    "Aggressive":              {"equity": 0.90, "target_vol": 0.15},
}


def score(answers: list[int], n_questions: int) -> float:
    """Answers are 0-4 per question. Returns a 0-100 score."""
    if len(answers) != n_questions or any(a not in range(5) for a in answers):
        raise ValueError(f"Need {n_questions} answers, each 0-4")
    return 100 * sum(answers) / (4 * n_questions)


def profile_from_score(s: float) -> str:
    if s < 20:
        return "Conservative"
    if s < 40:
        return "Moderately Conservative"
    if s < 60:
        return "Moderate"
    if s < 80:
        return "Growth"
    return "Aggressive"


def assess(tolerance_answers, capacity_answers) -> dict:
    tol = score(tolerance_answers, len(TOLERANCE_QUESTIONS))
    cap = score(capacity_answers, len(CAPACITY_QUESTIONS))
    final = min(tol, cap)
    profile = profile_from_score(final)
    return {
        "tolerance_score": tol,
        "capacity_score": cap,
        "final_score": final,
        "limited_by": "capacity" if cap < tol else ("tolerance" if tol < cap else "both"),
        "profile": profile,
        **MODELS[profile],
    }


def ask_interactively() -> dict:
    """Run the questionnaire in the terminal."""
    def ask(questions):
        answers = []
        for q, opts in questions:
            print("\n" + q)
            for i, o in enumerate(opts, 1):
                print(f"  {i}. {o}")
            while True:
                a = input("Choose 1-5: ").strip()
                if a in {"1", "2", "3", "4", "5"}:
                    answers.append(int(a) - 1)
                    break
        return answers
    print("--- Risk tolerance ---")
    t = ask(TOLERANCE_QUESTIONS)
    print("\n--- Risk capacity ---")
    c = ask(CAPACITY_QUESTIONS)
    return assess(t, c)
