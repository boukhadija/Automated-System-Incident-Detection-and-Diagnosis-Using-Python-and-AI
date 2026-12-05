# Low/Medium/High
"""
classifier.py
Decides how serious an incident is: Low, Medium, or High.
"""


def classify(incident, entry, unknown_error_severity):
    """
    Known problem   -> use the severity written in its rule.
    Unknown problem -> use the log level (ERROR = Medium, CRITICAL = High).
    """
    if incident["rule"] is not None:
        return incident["rule"]["severity"]

    return unknown_error_severity.get(entry["level"], "Low")