import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import re

# ---- USER OPTION ----
sendsOnly = True  # Set to False to include all attempts

# Load CSV
df = pd.read_csv("ticks.csv")

# Convert Date column to datetime
df["Date"] = pd.to_datetime(df["Date"])

# ---- STEP 0: Optional filtering ----
totalAttempts = df["Pitches"].sum()
totalSends = len(df[df["Lead Style"] != "Fell/Hung"]) # uses len over sum() as it is assumed a redpoint with multiple attempts is only one send

sendRate = totalSends / totalAttempts
if sendsOnly:
    df = df[df["Lead Style"] != "Fell/Hung"]

# ---- STEP 1: Normalize ratings ----
def normalize_rating(rating):
    if not isinstance(rating, str):
        return None

    rating = rating.strip()

    match = re.match(r"(5\.\d+)([abcd+-]?)", rating)
    if not match:
        return None

    base = match.group(1)
    suffix = match.group(2)

    if suffix in ["a", "-"]:
        suffix_norm = "-"
    elif suffix in ["c", "d", "+"]:
        suffix_norm = "+"
    else:
        suffix_norm = ""

    return f"{base}{suffix_norm}"

df["Rating_Normalized"] = df["Rating"].apply(normalize_rating)
df = df.dropna(subset=["Rating_Normalized"])

# ---- STEP 2: 6-month bins ----
def half_year_bin(date):
    year = date.year
    return f"{year}-H1" if date.month <= 6 else f"{year}-H2"

df["HalfYear"] = df["Date"].apply(half_year_bin)

# ---- STEP 3: Pivot table ----
pivot = pd.pivot_table(
    df,
    index="Rating_Normalized",
    columns="HalfYear",
    aggfunc="size",
    fill_value=0
)

# ---- STEP 4: Sort ratings ----
def rating_sort_key(r):
    match = re.match(r"(5\.(\d+))([+-]?)", r)
    if not match:
        return (0, 0)

    number = int(match.group(2))
    suffix = match.group(3)

    suffix_order = {"-": 0, "": 1, "+": 2}
    return (number, suffix_order.get(suffix, 1))

pivot = pivot.sort_index(key=lambda x: [rating_sort_key(r) for r in x])


# Add Total Column
# ---- STEP 3b: Add a total column ----
pivot["Total"] = pivot.sum(axis=1)

# ---- STEP 5: Plot heatmap with emphasized low values ----
plt.figure(figsize=(12, 8))

# Use same normalization for color
norm = mcolors.PowerNorm(gamma=0.5, vmin=0, vmax=pivot.values.max())

plt.imshow(pivot.values, aspect='auto', norm=norm)

# Axis labels
plt.xlabel("Time (Half-Year)")
plt.ylabel("Difficulty")

# Ticks: include the new "Total" column
plt.xticks(range(len(pivot.columns)), pivot.columns, rotation=45)
plt.yticks(range(len(pivot.index)), pivot.index)

# Colorbar
plt.colorbar(label="Number of Climbs")

# Annotate each cell
for i in range(pivot.shape[0]):
    for j in range(pivot.shape[1]):
        value = pivot.values[i, j]
        if value > 0:
            color = "white" if value < pivot.values.max() * 0.5 else "black"
            plt.text(j, i, str(value), ha='center', va='center', fontsize=8, color=color)

title_suffix = "(Sends Only)" if sendsOnly else "(All Attempts)"
plt.title(f"Climbing Difficulty Over Time {title_suffix} | Send Rate: {sendRate*100:.1f}% | Pitches Climbed: {totalAttempts}")

plt.tight_layout()
plt.show()