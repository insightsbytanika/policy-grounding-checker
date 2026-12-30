"""Interactive demo for the existing policy checker."""

from dataclasses import asdict
from pathlib import Path

import streamlit as st

from checker import check

ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="Policy Grounding Checker", layout="wide")
st.title("Policy Grounding Checker")
st.write("Compare a support answer against a policy and inspect each claim.")
st.caption("Use sample or non-sensitive text. This demo runs the existing Python checker.")

left, right = st.columns(2)
with left:
    policy = st.text_area(
        "Policy", (ROOT / "examples" / "policy.txt").read_text(encoding="utf-8"),
        height=260,
    )
with right:
    answer = st.text_area(
        "Answer", (ROOT / "examples" / "partial.txt").read_text(encoding="utf-8"),
        height=260,
    )

if st.button("Check answer", type="primary"):
    results = check(policy, answer)
    if not results:
        st.warning("No claims found. Enter an answer to check.")
    else:
        st.subheader("Claim results")
        for result in results:
            st.write(f"{result.verdict} - {result.action}")
            st.json(asdict(result))
