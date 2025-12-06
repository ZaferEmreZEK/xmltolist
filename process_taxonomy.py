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
        return None, [] # Return tuple

    # Get title
    title_elem = element.find('class-title')
    if title_elem is not None:
        # Helper to recursively extract text
        def get_text_recursive(elem):
            text = ""
            if elem.text:
                text += elem.text
            for child in elem:
                text += get_text_recursive(child)
                if child.tail:
                    text += child.tail
            return text

        # Extract text from all title-part elements
        title_parts = []
        for part in title_elem.findall('title-part'):
            part_text = get_text_recursive(part)
            if part_text:
                title_parts.append(part_text.strip())
        item['title'] = " - ".join(title_parts)
    
    # Check for link-file
    link_file = element.get('link-file')
    children = []
    siblings_to_return = []
    
    # Helper to process candidates
    def process_candidate(candidate, current_item_symbol):
        if not candidate: return
        
        # Check if the candidate is a continuation (same symbol)
        if candidate.get('symbol') == current_item_symbol:
            # Merge title if missing in parent
            if 'title' not in item and 'title' in candidate:
                item['title'] = candidate['title']
            
            # Flatten: Add grandchildren directly to children
            if 'children' in candidate:
                children.extend(candidate['children'])
        
        # Check if it's a valid child (starts with parent symbol)
        # Exception: Top level items might not follow this strict rule if we are at the very root, 
        # but here we are inside the tree.
        elif candidate.get('symbol', '').startswith(current_item_symbol):
            children.append(candidate)
        
        # Otherwise, it's a sibling (Hoist)
        else:
            siblings_to_return.append(candidate)

    if link_file:
        # Load linked file
        link_path = os.path.join(current_dir, link_file)
        if os.path.exists(link_path):
            try:
                tree = ET.parse(link_path)
                root = tree.getroot()
                
                for child_elem in root.findall('classification-item'):
                    child_item, child_siblings = parse_classification_item(child_elem, current_dir)
                    
                    # Process the main child item
                    process_candidate(child_item, item['symbol'])
                    
                    # Process any siblings returned from the child
                    for sib in child_siblings:
                        process_candidate(sib, item['symbol'])
                        
            except Exception as e:
                print(f"Error parsing linked file {link_file}: {e}")
    
    # Also check for direct children in the current element
    for child_elem in element.findall('classification-item'):
        child_item, child_siblings = parse_classification_item(child_elem, current_dir)
        
        # Process the main child item
        process_candidate(child_item, item['symbol'])
        
        # Process any siblings returned from the child
        for sib in child_siblings:
            process_candidate(sib, item['symbol'])

    if children:
        item['children'] = children
        
    return item, siblings_to_return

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
            
            letter_children = []
            for item_elem in root.findall('classification-item'):
                item, siblings = parse_classification_item(item_elem, BASE_DIR)
                
                # For top level, we add everything to the letter_children list
                # We don't hoist out of the letter file itself
                if item:
                    letter_children.append(item)
                if siblings:
                    letter_children.extend(siblings)
            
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
