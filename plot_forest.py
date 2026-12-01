import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.decomposition import PCA

# ─────────────────────────────────────────────────────────────────────────────
# 1. LOAD MODEL AND DATA
# ─────────────────────────────────────────────────────────────────────────────
print("Loading model and data...")
bundle = joblib.load('model.joblib')
model = bundle['model']
feats = bundle['features']

# Load your recorded dataset
df = pd.read_csv('data/real_runs.csv')

# Filter out start-up transients (first 8 seconds) and missing values
df = df[df['t'] > 8.0]
df = df.dropna(subset=feats)

# ─────────────────────────────────────────────────────────────────────────────
# 2. APPLY PCA (Principal Component Analysis)
# ─────────────────────────────────────────────────────────────────────────────
print("Calculating PCA...")
pca = PCA(n_components=2)
X = df[feats].values
X_pca = pca.fit_transform(X)

# Add the 2D coordinates back to the dataframe
df['PC1'] = X_pca[:, 0]
df['PC2'] = X_pca[:, 1]

# Map numeric levels to readable labels
level_names = {0: "Healthy (Level 0)", 1: "Mild Fault (Level 1)", 2: "Severe Fault (Level 2)"}
df['Condition'] = df['level'].map(level_names)

# ─────────────────────────────────────────────────────────────────────────────
# 3. CREATE THE VISUALIZATION
# ─────────────────────────────────────────────────────────────────────────────
print("Generating graph...")

fig = px.scatter(
    df, x='PC1', y='PC2', 
    color='Condition',
    color_discrete_map={
        "Healthy (Level 0)": "#22C55E",     # Green
        "Mild Fault (Level 1)": "#F59E0B",  # Orange
        "Severe Fault (Level 2)": "#EF4444" # Red
    },
    title="Isolation Forest Feature Space (PCA Reduced)",
    labels={
        "PC1": "PC1 (Primary Fault Severity Direction)",
        "PC2": "PC2 (Secondary Electrical/Mechanical Variance)",
        "Condition": "Motor State"
    },
    opacity=0.5, # Make dots slightly transparent so overlapping areas are visible
    hover_data=feats # This adds all sensor readings to the tooltip!
)

# Style the graph for a dark theme (matching your dashboard)
fig.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(16,16,16,1)",
    font=dict(color="white", family="JetBrains Mono, monospace"),
    legend=dict(
        title="Motor Condition", 
        bgcolor="rgba(0,0,0,0)",
        font=dict(color="white")
    ),
    xaxis=dict(
        gridcolor="#252525", zeroline=False,
        title_font=dict(size=14)
    ),
    yaxis=dict(
        gridcolor="#252525", zeroline=False,
        title_font=dict(size=14)
    ),
    height=700
)

# Add the "Live" data point as a large star (Optional)
# You can update these values with the latest reading from your Serial Monitor
live_data = {
    "current_mean": -0.014, "current_std": 0.3269, "current_hf": 0.4550, 
    "vib_rms": 0.0315, "temp_c": 25.73, "volt": 12.29
}
live_x = np.array([[float(live_data.get(k, 0.0)) for k in feats]])
live_pca = pca.transform(live_x)

fig.add_scatter(
    x=[live_pca[0, 0]], y=[live_pca[0, 1]],
    mode='markers',
    marker=dict(symbol='star', size=20, color='#3D6FFF', line=dict(color='white', width=2)),
    name='Live Reading (Idle)',
    hovertext="Current Live Motor State"
)

# ─────────────────────────────────────────────────────────────────────────────
# 4. OUTPUT
# ─────────────────────────────────────────────────────────────────────────────
# Save the graph as an HTML file so you can open it in your browser
fig.write_html("isolation_forest_graph.html")
print("✅ Graph saved as 'isolation_forest_graph.html'")

# Show the graph in your default web browser
fig.show()

# Print a summary to the terminal
print("\n--- PCA Variance Explained ---")
print(f"PC1 explains {pca.explained_variance_ratio_[0]*100:.1f}% of the data variance.")
print(f"PC2 explains {pca.explained_variance_ratio_[1]*100:.1f}% of the data variance.")
print(f"Total: {sum(pca.explained_variance_ratio_)*100:.1f}% of the 6D data is visible in this 2D plot.")