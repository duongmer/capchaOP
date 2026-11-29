import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import os
import json
import cv2

with open('test_dataset/labels/labels.json', 'r', encoding='utf-8') as f:
    labels = json.load(f)

print(f"Total labeled samples in labels.json: {len(labels)}")
print("-" * 75)
for fn in sorted(labels.keys(), key=lambda x: int(x.split('.')[0])):
    item = labels[fn]
    img_path = os.path.join('test_dataset', 'captcha_cropped', fn)
    img = cv2.imread(img_path)
    h, w, c = img.shape if img is not None else (0, 0, 0)
    print(f"{fn:6s} | GT: {item['ground_truth']:8s} | G{item['group_id']} ({item['group_name'][:25]}) | Size: {w}x{h} | Note: {item.get('note', '')}")
