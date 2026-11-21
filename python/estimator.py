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


def project_names():
    return sorted(load_data()["project"].unique())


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


def estimate_task(project, title, description):
    vectorizer, model, median = train_model(project)
    X = vectorizer.transform([title + " " + description])
    points = float(model.predict(X)[0])

    explainer = shap.TreeExplainer(model)
    values = explainer.shap_values(X)[0]
    words = vectorizer.get_feature_names_out()
    order = np.argsort(-np.abs(values))[:5]
    reasons = []
    for i in order:
        if values[i] != 0:
            reasons.append((str(words[i]), float(values[i])))
    return points, float(median), reasons