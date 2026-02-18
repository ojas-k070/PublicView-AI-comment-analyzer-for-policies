import re
import pandas as pd
from collections import Counter

def normalize_words(text):
    """Lowercase and extract word tokens."""
    return re.findall(r"\b\w+\b", text.lower())

def analyze_policy_stance(text):
    """Determines if the user is in favor or against the policy."""
    # Custom keywords for stance detection
    favor_words = ['good', 'great', 'support', 'excellent', 'helpful', 'needed', 'agree', 'best', 'positive', 'wow']
    against_words = ['bad', 'poor', 'useless', 'waste', 'disagree', 'against', 'fail', 'worst', 'problem', 'compromised']
    
    tokens = normalize_words(text)
    favor_score = sum(1 for word in tokens if word in favor_words)
    against_score = sum(1 for word in tokens if word in against_words)
    
    if favor_score > against_score:
        return "In Favor: The citizen supports this initiative and views it positively."
    elif against_score > favor_score:
        return "Against: The citizen expresses concerns regarding the quality or implementation."
    else:
        return "Neutral: The feedback is informative but doesn't take a strong stance."

def detect_scam_counts(sentences, scam_keywords):
    """Analyzes comments for scams and policy stance."""
    # Convert keywords to a set for faster lookup
    scam_set = {w.lower() for w in scam_keywords}
    rows = []
    
    for s in sentences:
        tokens = normalize_words(s)
        # Count only words that appear in our scam list
        counts = Counter(tok for tok in tokens if tok in scam_set)
        
        # This generates your 1-2 line review for the admin dashboard
        policy_review = analyze_policy_stance(s)
        
        row = {
            "Sentence": s, 
            "Review": policy_review,
            "Total": sum(counts.values())
        }
        rows.append(row)

    # Convert to DataFrame
    df_per_sentence = pd.DataFrame(rows)
    
    # Ensure the columns exist even if no sentences are provided
    cols = ["Sentence", "Review", "Total"]
    if not df_per_sentence.empty:
        df_per_sentence = df_per_sentence[cols]
    else:
        df_per_sentence = pd.DataFrame(columns=cols)
    
    return df_per_sentence, None