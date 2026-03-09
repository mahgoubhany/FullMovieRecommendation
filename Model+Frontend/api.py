# api.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import joblib
import pandas as pd
import numpy as np
import re
import ast

# -------------------------------
# Helper Functions
# -------------------------------

def parse_genres(genres_str):
    if pd.isna(genres_str):
        return []
    s = str(genres_str).strip()
    if not s:
        return []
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
            pass
    parts = re.split(r"[,\-/;|]+", s)
    return [p.strip() for p in parts if p.strip()]

def extract_year(date_str):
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

# -------------------------------
# Load Model
# -------------------------------

try:
    model_data = joblib.load('model2.pkl')
    tree = model_data['model']
    mlb = model_data['mlb']
    df_raw = model_data['df']
except Exception as e:
    raise RuntimeError(f"Failed to load model2.pkl: {e}")

# Preprocess DataFrame
df = df_raw.copy()
df['year'] = df['release_date'].apply(extract_year)
df = df.dropna(subset=['year', 'popularity'])
df['year'] = df['year'].astype(int)
df['popularity'] = df['popularity'].astype(float)
df['genres_list'] = df['genres'].apply(parse_genres)

# Use 'id' column if exists, otherwise use index as movie_id
if 'id' in df.columns:
    df['movie_id'] = df['id'].astype(int)
else:
    df['movie_id'] = df.index.astype(int)

# -------------------------------
# FastAPI Setup
# -------------------------------

app = FastAPI(
    title="Movie Recommender API",
    description="Returns movie recommendations based on genres and year range."
)

class RecommendationRequest(BaseModel):
    genres: List[str]
    year_min: int
    year_max: int
    page: int = 0          # 0-indexed page number
    page_size: int = 10    # Items per page (1-50)

class MovieResponse(BaseModel):
    movie_id: int
    title: str
    genres: List[str]
    overview: str
    release_date: str
    popularity: float

class RecommendationResponse(BaseModel):
    recommendations: List[MovieResponse]
    total_count: int

# -------------------------------
# API Endpoint
# -------------------------------

@app.post("/recommend", response_model=RecommendationResponse)
def recommend_movies(request: RecommendationRequest):
    # Validate input
    if not request.genres:
        raise HTTPException(status_code=400, detail="At least one genre is required.")
    if request.year_min > request.year_max:
        raise HTTPException(status_code=400, detail="year_min must be <= year_max.")
    if request.page < 0:
        raise HTTPException(status_code=400, detail="page must be >= 0")
    if request.page_size < 1 or request.page_size > 50:
        raise HTTPException(status_code=400, detail="page_size must be between 1 and 50")

    # Step 1: Filter candidates by user input
    candidates = df[
        (df['year'] >= request.year_min) &
        (df['year'] <= request.year_max) &
        df['genres_list'].apply(lambda gl: any(g in gl for g in request.genres))
    ].copy()

    if candidates.empty:
        return RecommendationResponse(recommendations=[], total_count=0)

    # Step 2: Build query vector
    query_genres = request.genres
    query_year = int(candidates['year'].median())
    query_popularity = float(candidates['popularity'].median())

    query_genre_encoded = mlb.transform([query_genres])
    query_features = np.hstack([query_genre_encoded, [[query_popularity, query_year]]])

    # Step 3: Find leaf ID
    query_leaf = tree.apply(query_features)[0]

    # Step 4: Get all movies in same leaf
    full_genre_encoded = mlb.transform(df['genres_list'])
    full_features = np.hstack([full_genre_encoded, df[['popularity', 'year']].values])
    all_leaves = tree.apply(full_features)
    leaf_indices = np.where(all_leaves == query_leaf)[0]

    # Step 5: Intersect with user filters
    candidate_set = set(candidates.index)
    similar_indices = [idx for idx in leaf_indices if idx in candidate_set]

    if not similar_indices:
        similar_df = candidates
    else:
        similar_df = df.loc[similar_indices]

    # Step 6: Sort by popularity
    similar_df = similar_df.sort_values('popularity', ascending=False)

    # Step 7: Apply pagination
    start = request.page * request.page_size
    end = start + request.page_size
    if start >= len(similar_df):
        paginated_df = pd.DataFrame()
    else:
        paginated_df = similar_df.iloc[start:end]

    # Step 8: Build response
    recommendations = []
    for _, row in paginated_df.iterrows():
        recommendations.append(
            MovieResponse(
                movie_id=int(row['movie_id']),
                title=str(row['title']),
                genres=row['genres_list'],
                overview=str(row['overview']) if pd.notna(row['overview']) else "",
                release_date=str(row['release_date']),
                popularity=float(row['popularity'])
            )
        )

    return RecommendationResponse(
        recommendations=recommendations,
        total_count=len(recommendations)
    )

# @app.get("/health")
# def health_check():
#     return {"status": "OK", "model_loaded": True}