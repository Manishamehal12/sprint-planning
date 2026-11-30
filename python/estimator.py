import glob
import math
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


LEVEL = 0.8


def range_width(errors):
    errors = np.sort(np.array(errors, dtype=float))
    if len(errors) == 0:
        return 3.0
    position = min(len(errors), math.ceil((len(errors) + 1) * LEVEL))
    return float(errors[position - 1])


@st.cache_resource
def train_model(project):
    data = load_data()
    part = data[data["project"] == project]
    train = part[part["split_mark"] == "train"]
    calibration = part[part["split_mark"] == "val"]
    vectorizer = TfidfVectorizer(max_features=1000, stop_words="english")
    X = vectorizer.fit_transform(train["text"])
    model = XGBRegressor(objective="reg:absoluteerror", n_estimators=100, max_depth=4,
                         learning_rate=0.1, random_state=42)
    model.fit(X, train["storypoint"])
    median = float(train["storypoint"].median())
    guesses = model.predict(vectorizer.transform(calibration["text"]))
    model_width = range_width(np.abs(calibration["storypoint"].values - guesses))
    median_width = range_width(np.abs(calibration["storypoint"].values - median))
    return vectorizer, model, median, model_width, median_width


def estimate_task(project, title, description):
    vectorizer, model, median, model_width, median_width = train_model(project)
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
    return {
        "ai": points, "ai_low": max(0.5, points - model_width), "ai_high": points + model_width,
        "median": median, "median_low": max(0.5, median - median_width), "median_high": median + median_width,
        "reasons": reasons,
    }