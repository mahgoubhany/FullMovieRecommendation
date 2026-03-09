import re
import ast
import joblib
import numpy as np
import pandas as pd

from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split


def extract_year(date_str: str):
    if pd.isna(date_str) or str(date_str).strip() == "":
        return None

    s = str(date_str).strip()

    if "/" in s:
        parts = s.split("/")
        if len(parts) >= 3 and parts[2].isdigit() and len(parts[2]) == 4:
            return int(parts[2])

    if "-" in s and len(s) >= 4 and s[:4].isdigit():
        return int(s[:4])

    match = re.search(r"\b(19|20)\d{2}\b", s)
    if match:
        return int(match.group())

    return None


def parse_genres(genres_str: str):
    if pd.isna(genres_str):
        return []

    s = str(genres_str).strip()
    if not s:
        return []

    if s.startswith("["):
        try:
            data = ast.literal_eval(s)
            if isinstance(data, list):
                return [
                    item["name"]
                    for item in data
                    if isinstance(item, dict) and "name" in item
                ]
        except Exception:
            pass

    parts = re.split(r"[,\-/;|]+", s)
    return [p.strip() for p in parts if p.strip()]


def main():
    print("Loading tmdb_5000_movies.csv...")
    df = pd.read_csv("tmdb_5000_movies.csv")
    print(f"Loaded {len(df)} movies")

    # ---------- Cleaning & preprocessing ----------
    df["year"] = df["release_date"].apply(extract_year)
    df = df.dropna(subset=["year", "popularity"])
    df["year"] = df["year"].astype(int)

    df["genres_list"] = df["genres"].apply(parse_genres)
    df = df[df["genres_list"].apply(len) > 0]

    df = df.sort_values("release_date").reset_index(drop=True)
    print(f"Final dataset size: {len(df)}")

    # ---------- Save processed data ----------
    df[
        ["title", "genres", "overview", "release_date", "popularity", "year"]
    ].to_csv("processed_data.csv", index=False)

    # ---------- Feature engineering ----------
    mlb = MultiLabelBinarizer()
    genre_matrix = mlb.fit_transform(df["genres_list"])

    numeric_features = df[["popularity", "year"]].values
    X = np.hstack([genre_matrix, numeric_features])
    y = np.arange(len(df))
    X_train, _, y_train, _ = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        shuffle=True,
    )
    # model training
    tree = DecisionTreeClassifier(
        max_depth=12,
        min_samples_leaf=50,
        min_samples_split=100,
        random_state=42,
    )
    tree.fit(X_train, y_train)
    #saving model
    payload = {
        "model": tree,
        "mlb": mlb,
        "df": df[
            ["title", "genres", "overview", "release_date", "popularity"]
        ].copy(),
        "feature_columns": mlb.classes_.tolist() + ["popularity", "year"],
    }

    joblib.dump(payload, "model2.pkl")
    print("model2.pkl saved successfully")


if __name__ == "__main__":
    main()