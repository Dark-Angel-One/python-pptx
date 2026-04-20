import sys
import json
import os
import argparse
import easyocr
import cv2
import pandas as pd
import numpy as np

# Create dataset directory for future fine-tuning
DATASET_DIR = "dataset"
os.makedirs(DATASET_DIR, exist_ok=True)

def extract_structured_data(image_path):
    print("Loading OCR models (this may take a moment)...")
    reader = easyocr.Reader(['ru', 'en'])
    print("Models loaded successfully.")

    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Could not read the image.")

    # We resize the image to improve OCR accuracy
    img_resized = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

    results = reader.readtext(img_resized)

    data = []
    for (bbox, text, prob) in results:
        x_min = min(p[0] for p in bbox)
        y_min = min(p[1] for p in bbox)
        x_max = max(p[0] for p in bbox)
        y_max = max(p[1] for p in bbox)
        center_x = (x_min + x_max) / 2
        center_y = (y_min + y_max) / 2
        data.append({
            'text': text.strip(),
            'center_x': center_x,
            'center_y': center_y,
            'left': x_min,
            'right': x_max,
            'top': y_min,
            'bottom': y_max,
            'prob': prob
        })

    df = pd.DataFrame(data)
    if len(df) == 0:
        return []

    df = df[df['prob'] > 0.1]

    # Group into rows based on y-coordinate
    df = df.sort_values(['center_y', 'center_x'])
    rows = []
    current_row = []
    current_y = None
    y_threshold = 20 # Threshold for row grouping

    for _, row in df.iterrows():
        y = row['center_y']
        if current_y is None or abs(y - current_y) <= y_threshold:
            current_row.append(row)
            if current_y is None:
                current_y = y
            else:
                current_y = sum(r['center_y'] for r in current_row) / len(current_row)
        else:
            rows.append(current_row)
            current_row = [row]
            current_y = y
    if current_row:
        rows.append(current_row)

    structured_data = []

    # To maintain tabular structure, we align words to dynamically found column centers
    all_centers = []
    for r in rows:
        for word in r:
            all_centers.append(word['center_x'])

    all_centers = sorted(all_centers)
    clusters = []
    if all_centers:
        current_cluster = [all_centers[0]]
        for x in all_centers[1:]:
            if x - current_cluster[-1] < 60: # 60 pixels threshold works decently
                current_cluster.append(x)
            else:
                clusters.append(sum(current_cluster)/len(current_cluster))
                current_cluster = [x]
        clusters.append(sum(current_cluster)/len(current_cluster))

    for r in rows:
        # Sort the words inside the row by X
        r = sorted(r, key=lambda x: x['left'])

        col_texts = ["" for _ in range(len(clusters))]
        for word in r:
            distances = [abs(word['center_x'] - c) for c in clusters]
            min_idx = distances.index(min(distances))

            if col_texts[min_idx]:
                col_texts[min_idx] += " " + word['text']
            else:
                col_texts[min_idx] = word['text']

        structured_data.append(col_texts)

    # Clean empty columns to match original table shape better
    if structured_data:
        cols_to_keep = []
        for c in range(len(clusters)):
            if any(row[c].strip() for row in structured_data):
                cols_to_keep.append(c)

        cleaned_data = []
        for row in structured_data:
            cleaned_data.append([row[c] for c in cols_to_keep])
        return cleaned_data

    return structured_data

def format_data_for_cli(data):
    if not data:
        return "Не удалось распознать таблицу"

    # Calculate max width for each column
    max_cols = max(len(row) for row in data)
    col_widths = [0] * max_cols
    for row in data:
        for i, col in enumerate(row):
            if i < max_cols:
                col_widths[i] = max(col_widths[i], len(str(col)))

    lines = []
    for row in data:
        formatted_row = []
        for i, col in enumerate(row):
            formatted_row.append(str(col).ljust(col_widths[i]))
        lines.append(" | ".join(formatted_row))

    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description="Local OCR Bot for extracting tabular data from images.")
    parser.add_argument("image_path", help="Path to the image file to process")
    parser.add_argument("-o", "--output", help="Path to save the output file (default: output.txt or output.json depending on format)", default=None)
    parser.add_argument("-f", "--format", choices=["json", "text", "csv"], default="text", help="Output format (default: text)")

    args = parser.parse_args()

    if not os.path.exists(args.image_path):
        print(f"Error: Image file not found at {args.image_path}")
        sys.exit(1)

    print(f"Processing image: {args.image_path}")
    try:
        data = extract_structured_data(args.image_path)

        # Save JSON output to dataset for future fine-tuning comparisons (like original bot)
        basename = os.path.basename(args.image_path)
        json_dataset_path = os.path.join(DATASET_DIR, f"data_{basename}.json")
        with open(json_dataset_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        output_path = args.output
        if not output_path:
            if args.format == "json":
                output_path = "output.json"
            elif args.format == "csv":
                output_path = "output.csv"
            else:
                output_path = "output.txt"

        if args.format == "json":
            print(json.dumps(data, ensure_ascii=False, indent=2))
            with open(output_path, "w", encoding="utf-8") as f:
                 json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"\nSaved JSON output to {output_path}")
        elif args.format == "csv":
            import csv
            with open(output_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerows(data)
            print(f"\nSaved CSV output to {output_path}")
        else:
            formatted_text = format_data_for_cli(data)
            print("\n--- Extracted Data ---\n")
            print(formatted_text)
            print("\n----------------------\n")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(formatted_text)
            print(f"Saved Text output to {output_path}")

    except Exception as e:
        print(f"Error during OCR processing: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
