import os
import glob
import pandas as pd

# === CONFIGURATION ===
input_dir = "docked_outputs"
output_dir = "best_models"

# === FUNCTION TO PARSE A SINGLE PDB FILE FOR MIN AFFINITY ===
def get_min_affinity(pdb_path):
    min_affinity = None
    with open(pdb_path, "r") as f:
        for line in f:
            if line.startswith("REMARK minimizedAffinity"):
                try:
                    current_affinity = float(line.strip().split()[-1])
                    if min_affinity is None or current_affinity < min_affinity:
                        min_affinity = current_affinity
                except (ValueError, IndexError):
                    continue
    return min_affinity

# === FUNCTION TO EXTRACT THE BEST MODEL BLOCK ===
def extract_best_model(pdb_path, best_affinity):
    model_content = []
    in_best_model = False
    with open(pdb_path, "r") as f:
        for line in f:
            if line.startswith("MODEL"):
                # Reset for the new model
                current_model_lines = [line]
                is_best = False

            elif line.startswith("REMARK minimizedAffinity"):
                try:
                    current_affinity = float(line.strip().split()[-1])
                    if current_affinity == best_affinity:
                        is_best = True
                except (ValueError, IndexError):
                    pass
                current_model_lines.append(line)

            elif line.startswith("ENDMDL"):
                current_model_lines.append(line)
                if is_best:
                    model_content = current_model_lines
                    break # Found the best model, no need to search further
            else:
                current_model_lines.append(line)
    return "".join(model_content)

# === MAIN LOGIC ===
# 1. Find the affinity of all files
results = []
file_pattern = os.path.join(input_dir, "snapshot_*_docked.pdb")
for pdb_path in sorted(glob.glob(file_pattern)):
    min_affinity = get_min_affinity(pdb_path)
    if min_affinity is not None:
        results.append({
            "path": pdb_path,
            "minimizedAffinity": min_affinity
        })

if not results:
    print("No docked poses found or parsed.")
else:
    # 2. Get the top 10 files
    df = pd.DataFrame(results)
    df_sorted = df.sort_values(by="minimizedAffinity", ascending=True).head(10)

    # 3. Create output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print(f"Extracting best models from the top 10 files into '{output_dir}' directory...")

    # 4. Extract and save the best model from each of the top 10 files
    for index, row in df_sorted.iterrows():
        pdb_path = row["path"]
        best_affinity = row["minimizedAffinity"]
        
        # Extract the model content
        best_model_str = extract_best_model(pdb_path, best_affinity)
        
        # Write to a new file
        base_name = os.path.basename(pdb_path)
        new_filename = base_name.replace(".pdb", "_best_binding.pdb")
        output_path = os.path.join(output_dir, new_filename)
        
        with open(output_path, "w") as f:
            f.write(best_model_str)
        print(f"  - Saved: {new_filename} (Affinity: {best_affinity:.3f})")

    print("\nExtraction complete.")
