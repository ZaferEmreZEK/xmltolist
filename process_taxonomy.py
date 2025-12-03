import os
import xml.etree.ElementTree as ET
import json

BASE_DIR = r"c:/googleAi/xmltolist/CPCSchemeXML202508"
OUTPUT_FILE = r"c:/googleAi/xmltolist/taxonomy_data.js"

def parse_classification_item(element, current_dir):
    item = {}
    
    # Get symbol
    symbol_elem = element.find('classification-symbol')
    if symbol_elem is not None:
        item['symbol'] = symbol_elem.text
    else:
        return None # Skip if no symbol

    # Get title
    title_elem = element.find('class-title')
    if title_elem is not None:
        # Extract text from all title-part/text elements
        title_parts = []
        for part in title_elem.findall('title-part'):
            text_elem = part.find('text')
            if text_elem is not None and text_elem.text:
                title_parts.append(text_elem.text)
        item['title'] = " - ".join(title_parts)
    
    # Check for link-file
    link_file = element.get('link-file')
    children = []
    
    if link_file:
        # Load linked file
        link_path = os.path.join(current_dir, link_file)
        if os.path.exists(link_path):
            try:
                tree = ET.parse(link_path)
                root = tree.getroot()
                # The linked file usually contains classification-items at the top level or nested
                # Based on sample, they seem to be nested under class-scheme or similar, 
                # but let's look for direct children of the root that are classification-items
                # or if the root itself is the container.
                # Actually, looking at cpc-scheme-A01B.xml, the root is <class-scheme> 
                # and it contains <classification-item> elements.
                
                for child_elem in root.findall('classification-item'):
                    child_item = parse_classification_item(child_elem, current_dir)
                    if child_item:
                        children.append(child_item)
            except Exception as e:
                print(f"Error parsing linked file {link_file}: {e}")
    
    # Also check for direct children in the current element
    for child_elem in element.findall('classification-item'):
        child_item = parse_classification_item(child_elem, current_dir)
        if child_item:
            children.append(child_item)

    if children:
        item['children'] = children
        
    return item

def main():
    root_items = []
    
    # Top level files are A.xml, B.xml ... H.xml, Y.xml
    top_level_chars = "ABCDEFGHY"
    
    for char in top_level_chars:
        filename = f"cpc-scheme-{char}.xml"
        file_path = os.path.join(BASE_DIR, filename)
        if not os.path.exists(file_path):
            print(f"Warning: Top level file not found: {file_path}")
            continue
            
        print(f"Processing {filename}...")
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Process this top-level file and its children
            # We assume one main classification item per top-level file usually, or a few.
            # But for the split strategy, we want to capture the full tree for this letter.
            
            letter_children = []
            for item_elem in root.findall('classification-item'):
                item = parse_classification_item(item_elem, BASE_DIR)
                if item:
                    letter_children.append(item)
            
            if letter_children:
                # Create the root entry (lightweight)
                # We assume the first item is the main one for the letter, or we group them.
                # Actually, A.xml contains "A", so letter_children[0] is "A".
                
                for child in letter_children:
                    # Add to root index (shallow copy)
                    root_item = {
                        'symbol': child['symbol'],
                        'title': child.get('title', ''),
                        'hasChildren': True # Assume true for top levels
                    }
                    root_items.append(root_item)
                
                # Save the full detailed tree to a separate file
                output_filename = f"taxonomy_{char}.js"
                output_path = os.path.join(r"c:/googleAi/xmltolist", output_filename)
                
                print(f"Saving {output_filename}...")
                with open(output_path, 'w', encoding='utf-8') as f:
                    # We assign to window.taxonomyDetails['A']
                    # First ensure the object exists
                    f.write(f"if (!window.taxonomyDetails) window.taxonomyDetails = {{}};\n")
                    f.write(f"window.taxonomyDetails['{char}'] = ")
                    json.dump(letter_children, f, indent=2, ensure_ascii=False)
                    f.write(";")

        except Exception as e:
            print(f"Error parsing {filename}: {e}")

    # Save the root index
    root_output_file = r"c:/googleAi/xmltolist/taxonomy_root.js"
    print(f"Saving {root_output_file}...")
    with open(root_output_file, 'w', encoding='utf-8') as f:
        f.write("window.taxonomyRoot = ")
        json.dump(root_items, f, indent=2, ensure_ascii=False)
        f.write(";")
    print("Done.")

if __name__ == "__main__":
    main()
