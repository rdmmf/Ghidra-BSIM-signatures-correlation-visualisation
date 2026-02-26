import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
import math
import os
import numpy as np
import matplotlib.pyplot as plt
from mpl_chord_diagram import chord_diagram
import time 

start = time.time()

# --- 1. Configuration ---
TARGET_DIR = "./sigs"  
MIN_UNIQUE_HASHES = 30             
SIMILARITY_THRESHOLD = 0.9         

# --- 2. LSH Core Logic ---
def parse_lsh_xml(file_path):
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        functions = {}
        origin = os.path.basename(file_path)
        
        for fdesc in root.findall(".//fdesc"):
            lsh = fdesc.find("lshcosine")
            if lsh is not None:
                # Get unique hashes and total count
                vector = {int(h.text, 16): int(h.get("tf", 1)) for h in lsh.findall("hash")}
                
                if len(vector) >= MIN_UNIQUE_HASHES:
                    v_length_sq = sum(tf**2 for tf in vector.values())
                    name = fdesc.get("name")
                    addr = fdesc.get("addr", "0x0")
                    functions[f"{origin}::{name}@{addr}"] = {
                        "vector": vector,
                        "length": math.sqrt(v_length_sq),
                        "origin": origin,
                        "func_name": name,
                        "feature_count": len(vector) # The "entropy" of the function
                    }
        return functions
    except Exception as e:
        print(f"Skipping {file_path}: {e}")
        return {}

def ghidra_style_compare(f1, f2):
    v1, v2 = f1["vector"], f2["vector"]
    common_hashes = set(v1.keys()) & set(v2.keys())
    if not common_hashes: return 0.0
    dot_product = sum(min(v1[h], v2[h])**2 for h in common_hashes)
    return dot_product / (f1["length"] * f2["length"])

# --- 3. Processing & Aggregation ---
all_funcs = {}
files = [f for f in os.listdir(TARGET_DIR) if f.startswith("sigs_")]

# For testing, you can limit the size of the file list
# files = files[:10]

for fname in files:
    all_funcs.update(parse_lsh_xml(os.path.join(TARGET_DIR, fname)))

binaries = sorted(list(set(f["origin"] for f in all_funcs.values())))
n = len(binaries)
bin_to_idx = {name: i for i, name in enumerate(binaries)}
matrix = np.zeros((n, n))
high_corr_matches = []

keys = list(all_funcs.keys())
for i in range(len(keys)):
    if i % 50 == 0: print(f"progress {i} / {len(keys)}")
    for j in range(i + 1, len(keys)):
        f1, f2 = all_funcs[keys[i]], all_funcs[keys[j]]
        
        if f1["origin"] != f2["origin"]:
            score = ghidra_style_compare(f1, f2)
            if score >= SIMILARITY_THRESHOLD:
                idx1, idx2 = bin_to_idx[f1["origin"]], bin_to_idx[f2["origin"]]
                matrix[idx1][idx2] += score
                matrix[idx2][idx1] += score
                
                high_corr_matches.append({
                    "score": score,
                    "bin_a": f1["origin"],
                    "func_a": f1["func_name"],
                    "feat_a": f1["feature_count"],
                    "bin_b": f2["origin"],
                    "func_b": f2["func_name"],
                    "feat_b": f2["feature_count"]
                })



# --- 5. Summary Table Output ---
print("\n" + "="*140)
print(f"{'DETAILED CROSS-BINARY CORRELATION TABLE':^140}")
print("="*140)
header = f"{'Score':<8} | {'Binary A':<25} | {'Func A (Feat)':<25} | {'Binary B':<25} | {'Func B (Feat)'}"
print(header)
print("-" * 140)


table_size = 150
high_corr_matches.sort(key=lambda x: x['score'], reverse=True)
for m in high_corr_matches[:table_size]: # Showing top 30 hits
    func_a_str = f"{m['func_a']} ({m['feat_a']})"
    func_b_str = f"{m['func_b']} ({m['feat_b']})"
    print(f"{m['score']:<8.4f} | {m['bin_a'][:25]:<25} | {func_a_str[:25]:<25} | {m['bin_b'][:25]:<25} | {func_b_str}")


# --- 4. Visualization ---
fig, ax = plt.subplots(figsize=(12, 12))
chord_diagram(matrix, names=binaries, ax=ax, use_gradient=True, sort="size", rotate_names=True)
plt.show()

end = time.time()
print(f"\nTook {end-start:.2f} seconds")