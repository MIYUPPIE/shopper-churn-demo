import altair as alt
import pandas as pd
import streamlit as st

from scoring import MODEL, STORES, score

ABOUT = MODEL["about"]
LOW, AVERAGE = ABOUT["lowest_score"], ABOUT["churners"] / ABOUT["respondents"]
VALUE = {2: "2 Disagree", 3: "3 Neutral", 4: "4 Agree", 5: "5 Strongly agree"}
PRICING = {2: "2 Dissatisfied", 3: "3 Neutral", 4: "4 Satisfied", 5: "5 Very satisfied"}
CHOICES = list(range(LOW, 6))

st.set_page_config(page_title="Shopping behaviour and churn", layout="centered")
st.title("Predict shopping behaviour, then churn")
st.write("Research demonstration for Tesco and SuperValu customers in Dublin. Choose a customer's answers to see how they are likely to shop, and how likely they are to say they will shop less.")

store = st.radio("Main store", STORES, horizontal=True)
value = st.radio("The product price at my main store matches the value I receive", CHOICES, index=CHOICES.index(4), format_func=VALUE.get, horizontal=True)
pricing = st.radio("Satisfaction with pricing compared with other retailers", CHOICES, index=CHOICES.index(4), format_func=PRICING.get, horizontal=True)
result = score(store, value, pricing)

if not result["supported"]:
    st.warning(f"Fewer than {ABOUT['min_support']} people in the survey gave this combination of answers. Treat this result as a rough guess.")

st.header("Stage 1: likely shopping behaviour")
for column, (key, title) in zip(st.columns(3), [("recency", "Last visit"), ("frequency", "How often"), ("monetary", "Usual spend")]):
    b = result["behaviour"][key]
    column.markdown(f"**{title}**")
    column.markdown(f"{b['likely']}")
    column.caption(f"{b['chance']:.0%} chance. Average level {b['expected']:.2f} on a scale of 1 to {b['top']}.")
st.caption("For last visit, a higher level means a longer gap since the customer shopped.")

st.header("Stage 2: likelihood of churn")
st.metric("Chance of saying they will shop less in the next 1 to 3 months", f"{result['churn']:.0%}")
st.write(f"The survey average is {AVERAGE:.0%}.")

st.subheader("If pricing satisfaction changed")
rows = pd.DataFrame([{"Pricing satisfaction": PRICING[p], "Churn": score(store, value, p)["churn"], "Shown": "Selected" if p == pricing else "Other"} for p in CHOICES])
base = alt.Chart(rows).encode(x=alt.X("Pricing satisfaction:N", sort=None, axis=alt.Axis(labelAngle=0, title=None)),
                              y=alt.Y("Churn:Q", axis=alt.Axis(format="%", title="Churn probability", tickCount=5), scale=alt.Scale(domain=[0, 1])),
                              tooltip=["Pricing satisfaction", alt.Tooltip("Churn:Q", format=".0%")])
bars = base.mark_bar(size=48).encode(color=alt.Color("Shown:N", scale=alt.Scale(domain=["Selected", "Other"], range=["#1f5fa8", "#b9c4d0"]), legend=None))
st.altair_chart((bars + base.mark_text(dy=-9, color="#191919", fontSize=13).encode(text=alt.Text("Churn:Q", format=".0%"))).properties(height=260), width="stretch")
st.caption("The darker bar is the selected answer. Store and value for money stay the same. This shows an association in the survey, not proof that improving pricing would reduce churn.")

with st.expander("How reliable is this?"):
    st.markdown(f"""
- **Do not use it for decisions about real customers.** It is a demonstration for a dissertation.
- It was built from one survey of {ABOUT['respondents']} people, of whom {ABOUT['churners']} said they were likely to shop less.
- On people it had not seen, it scored a ROC-AUC of about 0.69, where 0.50 is guessing. More than half of the people it flags would be false alarms.
- Churn here means a stated intention to shop less, not proof that someone left.
- Scores below {LOW} are not offered, because nobody in the survey gave them.
- Your choices are not saved.
""")
