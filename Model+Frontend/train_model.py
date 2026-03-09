import re
import ast

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.tree import DecisionTreeClassifier


def extract_year(date_str: str):
    """
    Extract a 4-digit year from various date formats.
    Mirrors the logic you used in the example script.
    """
    if pd.isna(date_str) or str(date_str).strip() == "":
        return None

    s = str(date_str).strip()

    # Common formats: DD/MM/YYYY or MM/DD/YYYY etc.
    if "/" in s:
        parts = s.split("/")
        if len(parts) >= 3 and parts[2].isdigit() and len(parts[2]) == 4:
            return int(parts[2])

    # Format: YYYY-MM-DD
    if "-" in s and len(s) >= 4 and s[:4].isdigit():
        return int(s[:4])

    # Fallback: any 19xx or 20xx in the string
    match = re.search(r"\b(19|20)\d{2}\b", s)
    if match:
        return int(match.group())

    return None


def parse_genres(genres_str: str):
    """
    Convert TMDB 'genres' JSON-like string into a list of genre names.
    Handles both raw JSON-like strings and already processed plain strings.
    """
    if pd.isna(genres_str):
        return []

    s = str(genres_str).strip()
    if not s:
        return []

    # If it looks like a list/dict string, try literal_eval
    if s.startswith("[") and ("{" in s or "]" in s):
        try:
            data = ast.literal_eval(s)
            if isinstance(data, list):
                names = []
                for item in data:
                    if isinstance(item, dict) and "name" in item:
                        names.append(str(item["name"]).strip())
                return [g for g in names if g]
        except (ValueError, SyntaxError, TypeError):
            # fall back to simple split below
            pass

    # Fallback: split on common separators if it's already a simple string
    parts = re.split(r"[,\-/;|]+", s)
    return [p.strip() for p in parts if p.strip()]


def main():
    print("Loading tmdb_5000_movies.csv...")
    df = pd.read_csv("tmdb_5000_movies.csv")
    print(f"Loaded {len(df)} movies.")

    # --- Year extraction from release_date ---
    df["year"] = df["release_date"].apply(extract_year)
    df = df.dropna(subset=["year", "popularity"])
    df["year"] = df["year"].astype(int)

    # --- Genre processing ---
    df["genres"] = df["genres"].fillna("")
    df["genres_list"] = df["genres"].astype(str).apply(parse_genres)
    df = df[df["genres_list"].apply(len) > 0]

    # --- Keep only the columns we care about and sort by release_date ---
    df = df[
        [
            "title",
            "genres",
            "genres_list",
            "overview",
            "release_date",
            "popularity",
            "year",
        ]
    ].copy()
    df = df.sort_values("release_date").reset_index(drop=True)

    print(f"Final dataset size after cleaning: {len(df)} movies.")

    # --- Save processed dataframe to CSV ---
    processed_df = df[["title", "genres", "overview", "release_date", "popularity", "year"]].copy()
    processed_df.to_csv("processed_data.csv", index=False)
    print("✅ Saved processed data to processed_data.csv")

    # --- Encode genres (multi-label) and add numeric features ---
    mlb = MultiLabelBinarizer()
    genre_matrix = mlb.fit_transform(df["genres_list"])

    # Features: [genre one-hot ..., popularity, year]
    numeric_features = df[["popularity", "year"]].values
    X = np.hstack([genre_matrix, numeric_features])

    # Target: simple index into df (for later lookup of movie info)
    y = np.arange(len(df))

    print(f"Feature matrix shape: {X.shape}")

    # --- Train Decision Tree (same algorithm & hyperparameters) ---
    print("Training Decision Tree (memory-efficient settings)...")
    tree = DecisionTreeClassifier(
        max_depth=12,
        min_samples_leaf=50,
        min_samples_split=100,
        random_state=42,
    )
    tree.fit(X, y)

    # --- Save model and metadata ---
    payload = {
        "model": tree,
        "mlb": mlb,
        # keep key columns for later recommendation / filtering by release_date
        "df": df[["title", "genres", "overview", "release_date", "popularity"]].copy(),
    }
    joblib.dump(payload, "model2.pkl")

    print("SUCCESS: model2.pkl has been created using genres, popularity, and release_date.")


if __name__ == "__main__":
    main()


