# Find lines of code in any repositories 

import os

# Allowed file extensions in a React project
ALLOWED_EXTENSIONS = {'.js', '.jsx', '.html', '.css', '.py'}

# Folder names to exclude
EXCLUDED_DIRS = {'node_modules', '.git', '.vscode', '.idea', 'public'}

def count_lines_in_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return sum(1 for _ in f)
    except Exception as e:
        print(f"Failed to read {filepath}: {e}")
        return 0

def count_total_lines(root_dir):
    total_lines = 0
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Exclude unwanted directories
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]

        for filename in filenames:
            ext = os.path.splitext(filename)[1]
            if ext in ALLOWED_EXTENSIONS:
                filepath = os.path.join(dirpath, filename)
                lines = count_lines_in_file(filepath)
                total_lines += lines
    return total_lines

if __name__ == "__main__":
    directory = "/home/localadmin/Documents/AI Agentic Backend/mcp-server-fastapi-service" 
    total = count_total_lines(directory)
    print(f"Total lines of code in '{directory}' (only JS/React files): {total}")
