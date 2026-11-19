import glob
import os

import numpy as np
import pandas as pd
import shap
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from xgboost import XGBRegressor

DATA_FOLDER = os.path.join(os.path.dirname(__file__), "..", "data")


@st.cache_data
def load_data():
    parts = []
    for f in glob.glob(os.path.join(DATA_FOLDER, "*.csv")):
        part = pd.read_csv(f)
        part["project"] = os.path.basename(f).replace(".csv", "")
        parts.append(part)
    data = pd.concat(parts, ignore_index=True)
    data["text"] = data["title"].fillna("") + " " + data["description"].fillna("")
    return data


@st.cache_resource
def train_model(project):
    data = load_data()
    train = data[(data["project"] == project) & (data["split_mark"] == "train")]
    vectorizer = TfidfVectorizer(max_features=1000, stop_words="english")
    X = vectorizer.fit_transform(train["text"])
    model = XGBRegressor(objective="reg:absoluteerror", n_estimators=100, max_depth=4,
                         learning_rate=0.1, random_state=42)
    model.fit(X, train["storypoint"])
    return vectorizer, model, train["storypoint"].median()


st.title("Agile effort estimation demo")
st.caption("Preliminary prototype. On held-out data this model was not more accurate than "
           "the project median (test MAE 3.179 against 2.994), so treat estimates as advice "
           "for human review.")

data = load_data()
project = st.selectbox("Project", sorted(data["project"].unique()))
title = st.text_input("Task title")
description = st.text_area("Task description")

if st.button("Estimate effort"):
    if title.strip() == "" and description.strip() == "":
        st.warning("Please type a title or a description first.")
    else:
        vectorizer, model, median = train_model(project)
        X = vectorizer.transform([title + " " + description])
        estimate = float(model.predict(X)[0])

        st.subheader("Result")
        st.write("Model estimate: " + str(round(estimate, 1)) + " story points")
        st.write("Typical task in this project (median): " + str(median) + " story points")

        explainer = shap.TreeExplainer(model)
        values = explainer.shap_values(X)[0]
        words = vectorizer.get_feature_names_out()
        order = np.argsort(-np.abs(values))[:5]
        st.subheader("Words that moved the estimate most")
        shown = False
        for i in order:
            if values[i] != 0:
                direction = "up" if values[i] > 0 else "down"
                st.write(words[i] + ": " + direction + " " + str(round(abs(float(values[i])), 2)))
                shown = True
        if not shown:
            st.write("None of the words in this text are used by the model, so the estimate "
                     "is just the project average.")