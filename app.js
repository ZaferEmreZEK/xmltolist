document.addEventListener('DOMContentLoaded', () => {
    const treeContainer = document.getElementById('tree-container');

    // Initialize global storage for details if not present
    if (!window.taxonomyDetails) {
        window.taxonomyDetails = {};
    }

    if (window.taxonomyRoot) {
        treeContainer.innerHTML = '';
        renderTree(window.taxonomyRoot, treeContainer, true);
    } else {
        treeContainer.innerHTML = '<div class="loading" style="color: red;">Error: Root data not found. Make sure taxonomy_root.js is loaded.</div>';
    }

    function renderTree(nodes, container, isRoot = false) {
        nodes.forEach(node => {
            const nodeElement = createNodeElement(node, isRoot);
            container.appendChild(nodeElement);
        });
    }

    function createNodeElement(node, isRoot) {
        const nodeWrapper = document.createElement('div');
        nodeWrapper.className = 'tree-node';

        const content = document.createElement('div');
        content.className = 'tree-content';

        // Check if we have children loaded or if it's a root node that needs lazy loading
        // Root nodes in our new structure have 'hasChildren' = true but 'children' undefined initially
        const hasChildren = (node.children && node.children.length > 0) || (isRoot && node.hasChildren);

        // Toggle Icon
        const toggleIcon = document.createElement('span');
        toggleIcon.className = `toggle-icon ${hasChildren ? '' : 'leaf'}`;
        toggleIcon.textContent = '▶'; // Triangle icon
        content.appendChild(toggleIcon);

        // Symbol
        const symbol = document.createElement('span');
        symbol.className = 'symbol';
        symbol.textContent = node.symbol;
        content.appendChild(symbol);

        // Title
        const title = document.createElement('span');
        title.className = 'title';
        title.textContent = node.title || '(No Title)';
        content.appendChild(title);

        nodeWrapper.appendChild(content);

        // Children Container
        if (hasChildren) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'children-container';
            nodeWrapper.appendChild(childrenContainer);

            // Click Event
            content.addEventListener('click', (e) => {
                e.stopPropagation();
                const isVisible = childrenContainer.classList.contains('visible');

                if (isVisible) {
                    childrenContainer.classList.remove('visible');
                    toggleIcon.classList.remove('expanded');
                } else {
                    // Expand
                    toggleIcon.classList.add('expanded');
                    childrenContainer.classList.add('visible');

                    // Lazy Load Logic for Root Nodes
                    if (isRoot && (!node.children || node.children.length === 0)) {
                        // Check if we already loaded the details for this letter
                        const letter = node.symbol; // e.g., "A"

                        if (window.taxonomyDetails[letter]) {
                            // Already loaded, just render if not already rendered
                            if (childrenContainer.children.length === 0) {
                                // The detail object is a list of children for this letter
                                // Actually, the detail object IS the list of children (based on python script)
                                // Wait, python script: window.taxonomyDetails['A'] = [ {symbol: "A", children: [...]} ]
                                // So the root node "A" is actually repeated in the detail file with its children.
                                // We should replace the current node's children with the detailed one's children.

                                const detailedNodes = window.taxonomyDetails[letter];
                                // Find the matching node in detailedNodes (usually the first one)
                                const detailedNode = detailedNodes.find(n => n.symbol === node.symbol);

                                if (detailedNode && detailedNode.children) {
                                    node.children = detailedNode.children; // Cache it
                                    renderTree(node.children, childrenContainer);
                                } else {
                                    childrenContainer.innerHTML = '<div class="tree-node">No children found.</div>';
                                }
                            }
                        } else {
                            // Need to load the script
                            childrenContainer.innerHTML = '<div class="loading">Loading details...</div>';

                            const script = document.createElement('script');
                            script.src = `taxonomy_${letter}.js`;
                            script.onload = () => {
                                childrenContainer.innerHTML = ''; // Clear loading

                                const detailedNodes = window.taxonomyDetails[letter];
                                const detailedNode = detailedNodes.find(n => n.symbol === node.symbol);

                                if (detailedNode && detailedNode.children) {
                                    node.children = detailedNode.children; // Cache it
                                    renderTree(node.children, childrenContainer);
                                } else {
                                    childrenContainer.innerHTML = '<div class="tree-node">No children found.</div>';
                                }
                            };
                            script.onerror = () => {
                                childrenContainer.innerHTML = '<div class="loading" style="color: red;">Error loading details.</div>';
                            };
                            document.body.appendChild(script);
                        }
                    } else if (childrenContainer.children.length === 0 && node.children) {
                        // Standard render if children exist but not rendered yet
                        renderTree(node.children, childrenContainer);
                    }
                }
            });
        }

        return nodeWrapper;
    }
});
