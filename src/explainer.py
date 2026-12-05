# AI call + rule-based fallback
"""
explainer.py
Explains an incident in plain English and suggests what to do.

Right now: the backup plan (explanations written in config.json).
Later (Day 11-12): ask an AI first, and use this backup if the AI fails.
"""


def rule_based_explanation(incident):
    """Returns (explanation, suggested action)."""
    rule = incident["rule"]

    if rule is not None:
        return rule["explanation"], rule["action"]

    return (
        "The app reported an error that is not in the known list.",
        "Read the error message and check the part of the app it mentions.",
    )