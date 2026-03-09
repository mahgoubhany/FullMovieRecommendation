# app.py
import streamlit as st
import pandas as pd
import joblib
import re
import numpy as np
import ast

# Safe year extractor
def extract_year(date_str):
    if pd.isna(date_str) or str(date_str).strip() == '':
        return None
    s = str(date_str).strip()
    if '/' in s:
        parts = s.split('/')
        if len(parts) >= 3 and parts[2].replace(' ', '').isdigit() and len(parts[2].replace(' ', '')) == 4:
            return int(parts[2].replace(' ', ''))
    elif '-' in s and len(s) >= 4 and s[:4].isdigit():
        return int(s[:4])
    match = re.search(r'\b(19|20)\d{2}\b', s)
    if match:
        return int(match.group())
    return None

# Parse genres for display (comma-separated string)
def parse_genres_to_normal(genres_str):
    if pd.isna(genres_str) or str(genres_str).strip() == '':
        return ''
    s = str(genres_str).strip()
    if s.startswith('[') and '{' in s:
        try:
            genres_list = ast.literal_eval(s)
            if isinstance(genres_list, list):
                names = []
                for item in genres_list:
                    if isinstance(item, dict) and 'name' in item:
                        names.append(str(item['name']).strip())
                return ', '.join([n for n in names if n])
        except (ValueError, SyntaxError, TypeError):
            pass
    return s

# Parse genres for model (list of strings)
def parse_genris_for_model(genres_str):
    if pd.isna(genres_str) or str(genres_str).strip() == '':
        return []
    s = str(genres_str).strip()
    if s.startswith('[') and '{' in s:
        try:
            genres_list = ast.literal_eval(s)
            if isinstance(genres_list, list):
                names = []
                for item in genres_list:
                    if isinstance(item, dict) and 'name' in item:
                        names.append(str(item['name']).strip())
                return [n for n in names if n]
        except (ValueError, SyntaxError, TypeError):
            pass
    return [g.strip() for g in s.split(',') if g.strip()]

# Load model and data
@st.cache_resource
def load_model_and_data():
    data = joblib.load('model2.pkl')
    tree = data['model']
    mlb = data['mlb']
    df = data['df'].copy()
    
    df['genres_display'] = df['genres'].apply(parse_genres_to_normal)
    df['genres_list'] = df['genres'].apply(parse_genris_for_model)
    df['year'] = df['release_date'].apply(extract_year)
    df = df.dropna(subset=['year', 'popularity'])
    df['year'] = df['year'].astype(int)
    df['popularity'] = df['popularity'].astype(float)
    return tree, mlb, df

tree, mlb, df = load_model_and_data()

# Get all genres
all_genres = set()
for genres in df['genres_list']:
    all_genres.update(genres)
all_genres = sorted(all_genres)

# === UI ===
st.title("🎬 Smart Movie Recommender")
st.write("Select genres and year range. **Each click gives a new model-based list!**")

selected_genres = st.multiselect("Select Genres", options=all_genres)

min_year = int(df['year'].min())
max_year = int(df['year'].max())
max_year_slider = max(2025, max_year)

year_range = st.slider(
    "Select Year Range",
    min_value=min_year,
    max_value=max_year_slider,
    value=(max(1990, min_year), min(max_year_slider, max_year))
)

if st.button("Recommend"):
    if not selected_genres:
        st.warning("Please select at least one genre.")
    else:
        # Step 1: Filter candidates by user input
        candidates = df[
            (df['year'] >= year_range[0]) & 
            (df['year'] <= year_range[1]) &
            df['genres_list'].apply(lambda gl: any(g in gl for g in selected_genres))
        ].copy()
        
        if candidates.empty:
            st.warning("No movies match your criteria.")
        else:
            # Step 2: Build query vector
            query_genres = selected_genres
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
            
            # Step 6: POPULARITY-WEIGHTED RANDOM SAMPLING 🔥
            n_recommend = min(10, len(similar_df))
            
            if n_recommend == len(similar_df):
                # If <=10 movies, show all (no sampling)
                recommended = similar_df
            else:
                # Add small epsilon to avoid zero weights
                weights = similar_df['popularity'] + 1e-6
                weights = weights / weights.sum()  # Normalize to probabilities
                
                sampled_indices = np.random.choice(
                    similar_df.index,
                    size=n_recommend,
                    replace=False,
                    p=weights
                )
                recommended = similar_df.loc[sampled_indices]
            
            st.subheader(f"🍿 {len(recommended)} Recommended Movies (Model + Popularity):")
            for _, row in recommended.iterrows():
                st.markdown(f"### {row['title']}")
                genres_display = str(row['genres_display']) if pd.notna(row['genres_display']) else "No genres"
                st.caption(f"📅 {row['release_date']} | 🎭 {genres_display} | ⭐ {row['popularity']:.2f}")
                overview = str(row['overview']) if pd.notna(row['overview']) else "No overview."
                st.write(overview[:350] + "..." if len(overview) > 350 else overview)
                st.divider()
else:
    st.info("👈 Select filters and click **Recommend** for a fresh list!")