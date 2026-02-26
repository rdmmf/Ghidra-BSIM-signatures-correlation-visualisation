import xml.etree.ElementTree as ET
from collections import Counter
import math, os
MIN_FEATURES = 30
def parse_lsh_xml(file):
    root = ET.parse(os.path.join(target_dir, file))
    functions = {}
    
    for fdesc in root.findall(".//fdesc"):
        name = fdesc.get("name")
        hashes = Counter()
        for h in fdesc.findall(".//hash"):
            h_val = h.text
            tf = int(h.get("tf", 1)) # Default tf is 1 if not present
            hashes[h_val] += tf

        if len(hashes) >= MIN_FEATURES:
            #functions[f"{origin}::{name}@{addr}"] = hashes
            functions[name] = hashes
    return functions

def cosine_similarity(v1, v2):
    # Intersection of keys
    common = set(v1.keys()) & set(v2.keys())
    numerator = sum(v1[x] * v2[x] for x in common)
    
    sum1 = sum(v**2 for v in v1.values())
    sum2 = sum(v**2 for v in v2.values())
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    
    return numerator / denominator if denominator else 0.0

target_dir = "./sigs" # Change this to your folder path
all_functions = {}

#files = [f for f in os.listdir(target_dir) if os.path.isfile(os.path.join(target_dir, f))]

files = ["sigs_cf7ecde5dde926e0245f6ffdca9ddd47","sigs_62425251d256c09cdd3c3121701a5c73"] 

for filenameA in files: 
    funcs_fileA = parse_lsh_xml(filenameA)
    for filenameB in files: 
        if filenameB == filenameA: continue 

        funcs_fileB = parse_lsh_xml(filenameB)

        for name1, vec1 in funcs_fileA.items():
            for name2, vec2 in funcs_fileB.items():
                score = cosine_similarity(vec1, vec2)
                
                if score > 0.8:  # High threshold for cross-file matching
                    print(f"{score:<12.4f} | {filenameA}.{name1:<25} ({len(vec1)}) VS ({str(len(vec2))+")":<10} {filenameB}.{name2:<25}" )